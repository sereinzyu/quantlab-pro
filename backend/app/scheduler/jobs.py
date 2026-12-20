"""APScheduler 定时任务（Asia/Shanghai、交易日、失败重试、单一实例）。"""
from __future__ import annotations
import logging
from datetime import date, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.core.config import settings
from app.providers.base import ProviderRole
from app.providers.registry import get_provider
from app.providers.validation import is_trading_day
from app.services import ingestion

log = logging.getLogger("quantlab.scheduler")
_scheduler: BackgroundScheduler | None = None


def _trading_day_guard() -> bool:
    """周末不跑；节假日无授权日历，仅记录说明，不臆测。"""
    return is_trading_day(date.today())


def _skip_static_dataset() -> bool:
    """模拟数据集由 bootstrap 一次性写入且固定可复现，无需定时重复同步。"""
    return get_provider().role is ProviderRole.DEMO


def job_sync_quotes() -> None:
    if not _trading_day_guard() or _skip_static_dataset():
        log.info("非交易日或静态模拟数据集，跳过报价同步")
        return
    try:
        ingestion.sync_quotes()
    except Exception as e:  # noqa: BLE001
        log.warning("报价同步失败: %s", e)


def job_sync_daily_bars() -> None:
    if not _trading_day_guard() or _skip_static_dataset():
        log.info("非交易日或静态模拟数据集，跳过日K同步")
        return
    today = date.today()
    p = get_provider()
    start = p.date_range[0] or (today - timedelta(days=400)).isoformat()
    idx = set(p.index_codes())
    codes = [c for c in p.universe() if len(c) == 6 and c not in idx][:4]
    for c in codes:
        try:
            ingestion.sync_daily_bars(c, start, today.isoformat())
        except Exception as e:  # noqa: BLE001
            log.warning("日K同步失败 %s: %s", c, e)


def job_market_stats() -> None:
    """市场统计：数据源不支持全市场覆盖时明确写 unavailable，不推断。"""
    from app.database.connection import transaction
    if not _trading_day_guard():
        return
    with transaction() as con:
        con.execute("""INSERT INTO market_stats VALUES (current_date, 'full_market_breadth', NULL,
            '数据源未提供全市场逐股数据，明确不可用', 'unavailable')
            ON CONFLICT (stat_date, metric) DO UPDATE SET detail=excluded.detail, source=excluded.source""")


def start_scheduler() -> BackgroundScheduler | None:
    global _scheduler
    if not settings.sync_enabled or _scheduler is not None:
        return _scheduler
    _scheduler = BackgroundScheduler(timezone=settings.tz,
                                     job_defaults={"coalesce": True, "max_instances": 1,
                                                   "misfire_grace_time": 3600})
    _scheduler.add_job(job_sync_quotes, CronTrigger(hour=settings.sync_hour,
                        minute=settings.sync_minute, day_of_week="mon-fri", timezone=settings.tz),
                       id="quotes", replace_existing=True)
    _scheduler.add_job(job_sync_daily_bars, CronTrigger(hour=settings.sync_hour,
                        minute=settings.sync_minute + 5 if settings.sync_minute < 55 else 55,
                        day_of_week="mon-fri", timezone=settings.tz),
                       id="daily_bars", replace_existing=True)
    _scheduler.add_job(job_market_stats, CronTrigger(hour=settings.sync_hour,
                        minute=settings.sync_minute + 10 if settings.sync_minute < 50 else 50,
                        day_of_week="mon-fri", timezone=settings.tz),
                       id="market_stats", replace_existing=True)
    _scheduler.start()
    log.info("scheduler started tz=%s", settings.tz)
    return _scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None


def scheduler_status() -> dict:
    if _scheduler is None:
        return {"running": False, "jobs": [], "timezone": settings.tz}
    return {"running": _scheduler.running, "timezone": str(_scheduler.timezone),
            "jobs": [{"id": j.id, "next_run_time": str(j.next_run_time), "trigger": str(j.trigger)}
                     for j in _scheduler.get_jobs()]}
