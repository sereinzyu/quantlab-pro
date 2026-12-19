"""数据同步服务：provider → 校验 → 增量 upsert → 同步日志；失败重试。"""
from __future__ import annotations
from datetime import datetime, timezone

from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.providers.registry import get_provider
from app.providers.tencent import INDEX_CODES, RESEARCH_UNIVERSE
from app.providers.validation import exchange_of, is_trading_day
from app.repositories import market_repo
from app.database.connection import get_conn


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


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, max=3),
       retry=retry_if_exception_type(SyncError), reraise=True)
def sync_quotes() -> dict:
    provider = get_provider()
    codes = INDEX_CODES + [c for c in RESEARCH_UNIVERSE if c not in INDEX_CODES and len(c) == 6]
    def run():
        env = provider.fetch_quotes(codes)
        if not env.ok:
            raise SyncError(env.reason or "数据源不可用")
        for q in env.data:
            market_repo.upsert_stock_basic(q.code, q.name, q.exchange,
                                           q.code in INDEX_CODES, env.source)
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
    for c in [c for c in RESEARCH_UNIVERSE if c not in INDEX_CODES and len(c) == 6]:
        try:
            results.append(sync_daily_bars(c, start, end))
        except SyncError as e:
            results.append({"task": f"daily_bars:{c}", "status": "failed", "reason": str(e)})
    return results


def data_center_status() -> dict:
    provider = get_provider()
    con = get_conn()
    quality = con.execute("""SELECT count(*) FROM daily_bars
        WHERE high < greatest(open, close) OR low > least(open, close) OR volume < 0""").fetchone()[0]
    return {
        "provider": provider.describe(),
        "provider_health": provider.health().__dict__,
        "coverage": market_repo.coverage(),
        "quality_issues": quality,
        "recent_syncs": market_repo.recent_syncs(20),
        "last_sync_at": next((s["finished_at"] for s in market_repo.recent_syncs(1)), None),
        "trading_day_today": is_trading_day(datetime.now().date()),
        "note": "周末判定仅用于调度；A 股节假日需授权交易日历，当前不臆测。",
    }
