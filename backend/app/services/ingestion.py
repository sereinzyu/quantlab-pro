"""数据同步服务：provider → 校验 → 增量 upsert → 同步日志；失败重试。

Phase 2 新增 bootstrap_active_provider()：启动时把当前数据源的完整研究标的池写入
DuckDB，使市场总览、个股行情、K线、指标、回测、情绪、绩效、CSV/HTML 报告由同一份
数据驱动；写入前执行公网隔离校验，保证未授权数据不会进入公网演示数据库。
"""
from __future__ import annotations
import logging
from datetime import datetime

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.providers.registry import get_provider, public_deploy_violation
from app.providers.validation import exchange_of, is_trading_day
from app.repositories import market_repo
from app.database.connection import get_conn

log = logging.getLogger("quantlab.ingestion")


class SyncError(RuntimeError):
    pass


def _attempted(task: str, fn):
    """把失败与重试次数真实写入 sync_log，不伪造成功。"""
    started = datetime.now()
    try:
        rows = fn()
        market_repo.log_sync(task, "success", rows, 1, None, started)
        return {"task": task, "status": "success", "rows": rows}
    except Exception as e:  # noqa: BLE001
        market_repo.log_sync(task, "failed", 0, 1, f"{type(e).__name__}: {e}", started)
        raise SyncError(str(e)) from e


def _universe() -> dict[str, str]:
    return {c: n for c, n in get_provider().universe().items() if len(c) == 6}


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, max=3),
       retry=retry_if_exception_type(SyncError), reraise=True)
def sync_quotes() -> dict:
    provider = get_provider()
    codes = list(_universe())
    def run():
        env = provider.fetch_quotes(codes)
        if not env.ok:
            raise SyncError(env.reason or "数据源不可用")
        idx = set(provider.index_codes())
        for q in env.data:
            market_repo.upsert_stock_basic(q.code, q.name, q.exchange, q.code in idx, env.source)
        return market_repo.upsert_quotes(env.data, env.status.value, env.source)
    return _attempted("quotes", run)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, max=3),
       retry=retry_if_exception_type(SyncError), reraise=True)
def sync_daily_bars(code: str, start: str, end: str, adjust: str = "qfq") -> dict:
    provider = get_provider()
    def run():
        env = provider.fetch_daily_bars(code, start, end, adjust)
        if not env.ok:
            raise SyncError(env.reason or "数据源不可用")
        return market_repo.upsert_bars(env.data, env.source)
    return _attempted(f"daily_bars:{code}", run)


def sync_universe(start: str, end: str) -> list[dict]:
    """收盘后同步研究标的池；失败不影响其他标的。"""
    results = []
    for c in _universe():
        try:
            results.append(sync_daily_bars(c, start, end))
        except SyncError as e:
            results.append({"task": f"daily_bars:{c}", "status": "failed", "reason": str(e)})
    return results


def bootstrap_active_provider() -> dict:
    """启动期数据引导：把当前数据源的标的池完整写入本地数据库。

    仅在标的缺少日K时补齐，重复启动幂等；公网演示环境先做隔离校验，
    未获公开展示授权的数据源一律拒绝写入（fail-closed）。
    """
    provider = get_provider()
    violation = public_deploy_violation(provider)
    if violation:
        raise RuntimeError(violation)

    universe = _universe()
    idx = set(provider.index_codes())
    start, end = provider.date_range
    if not start or not end:
        start, end = "2023-01-01", datetime.now().strftime("%Y-%m-%d")

    written, skipped, failed = 0, 0, []
    for code, name in universe.items():
        existing = market_repo.get_bars(code, start, end)
        if existing:
            skipped += 1
            continue
        env = provider.fetch_daily_bars(code, start, end)
        if not env.ok:
            failed.append({"code": code, "reason": env.reason})
            continue
        market_repo.upsert_stock_basic(code, name, exchange_of(code), code in idx, env.source)
        written += market_repo.upsert_bars(env.data, env.source)

    qenv = provider.fetch_quotes(list(universe))
    quotes_written = 0
    if qenv.ok:
        quotes_written = market_repo.upsert_quotes(qenv.data, qenv.status.value, qenv.source)
    market_repo.log_sync("bootstrap", "success" if not failed else "partial",
                         written, 1, f"跳过已有 {skipped} 个标的；失败 {len(failed)} 个" if failed else None)
    out = {"provider": provider.name, "data_type": provider.data_type.value,
           "public_display_allowed": provider.public_display_allowed,
           "symbols": len(universe), "bars_written": written,
           "quotes_written": quotes_written, "skipped": skipped, "failed": failed,
           "date_range": {"start": start, "end": end}}
    log.info("bootstrap: %s", out)
    return out


def data_center_status() -> dict:
    provider = get_provider()
    con = get_conn()
    quality = con.execute("""SELECT count(*) FROM daily_bars
        WHERE high < greatest(open, close) OR low > least(open, close) OR volume < 0""").fetchone()[0]
    from app.providers.registry import dataset_manifest
    return {
        "provider": provider.describe(),
        "provider_health": provider.health().__dict__,
        "coverage": market_repo.coverage(),
        "quality_issues": quality,
        "recent_syncs": market_repo.recent_syncs(20),
        "last_sync_at": next((s["finished_at"] for s in market_repo.recent_syncs(1)), None),
        "trading_day_today": is_trading_day(datetime.now().date()),
        "dataset": provider.manifest(),
        "isolation": dataset_manifest()["isolation"],
        "note": "周末判定仅用于调度；A 股节假日需授权交易日历，当前不臆测。",
    }
