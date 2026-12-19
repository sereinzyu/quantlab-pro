"""Phase 03 测试：事务、去重/增量、写入失败、并发、备份、调度与同步失败重试。"""
from __future__ import annotations
import threading
from datetime import date

import pytest

from app.core.models import DailyBar, DataEnvelope, DataStatus
from app.database import connection
from app.repositories import market_repo
from app.providers.demo import DemoProvider
from app.providers.validation import is_trading_day
from app.scheduler import jobs


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """每个用例独立 DuckDB 文件，避免污染持久化数据。"""
    connection.close_conn()
    import app.core.config as cfg
    from dataclasses import replace
    monkeypatch.setattr(cfg, "settings", replace(cfg.settings, db_path=str(tmp_path / "test.duckdb")))
    monkeypatch.setattr(connection, "settings", cfg.settings)
    connection.get_conn()
    yield
    connection.close_conn()


def _bar(d: str, close: float = 10.5) -> DailyBar:
    return DailyBar("600519", d, 10.0, close, 11.0, 9.5, 1000, adjust="qfq")


def test_schema_created():
    con = connection.get_conn()
    names = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
    assert {"daily_bars", "quotes", "stock_basic", "sync_log", "backtest_results"} <= names


def test_incremental_upsert_and_dedup():
    assert market_repo.upsert_bars([_bar("2026-01-05")], "unit-test") == 1
    assert market_repo.upsert_bars([_bar("2026-01-05", 12.0), _bar("2026-01-06")], "unit-test") == 2
    rows = market_repo.get_bars("600519", "2026-01-01", "2026-12-31")
    assert len(rows) == 2
    assert rows[0]["close"] == 12.0      # 增量更新生效
    assert rows[0]["trade_date"] < rows[1]["trade_date"]


def test_transaction_rollback_on_bad_write():
    with pytest.raises(Exception):
        with connection.transaction() as con:
            con.execute("INSERT INTO daily_bars VALUES ('600519',DATE '2026-02-02',1,2,3,4,5,6,'qfq','x')")
            con.execute("INSERT INTO nonexistent_table VALUES (1)")  # 故意失败
    assert market_repo.get_bars("600519", "2026-02-01", "2026-02-03") == []


def test_concurrent_writes_serialized():
    errors = []
    def worker(i):
        try:
            market_repo.upsert_bars([_bar(f"2026-03-{i+1:02d}")], "thread")
        except Exception as e:  # noqa: BLE001
            errors.append(e)
    ts = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert not errors
    assert len(market_repo.get_bars("600519", "2026-03-01", "2026-03-31")) == 8


def test_backup_creates_real_parquet(tmp_path):
    market_repo.upsert_bars([_bar("2026-01-05")], "unit-test")
    files = connection.backup(tmp_path / "bk")
    assert files and all(__import__("os").path.getsize(f) > 0 for f in files)


def test_sync_log_and_coverage():
    market_repo.log_sync("quotes", "failed", 0, 1, "模拟失败")
    logs = market_repo.recent_syncs()
    assert logs[0]["status"] == "failed"
    assert market_repo.coverage()["bar_rows"] == 0


def test_demo_ingestion_is_labelled():
    env = DemoProvider().fetch_daily_bars("600519", "2026-01-01", "2026-01-20")
    assert env.status is DataStatus.SYNTHETIC_DEMO
    assert market_repo.upsert_bars(env.data, env.source) > 0


def test_trading_day_guard():
    assert is_trading_day(date(2026, 12, 18))
    assert not is_trading_day(date(2026, 12, 20))


def test_scheduler_jobs_registered(monkeypatch):
    import app.core.config as cfg
    from dataclasses import replace
    monkeypatch.setattr(cfg, "settings", replace(cfg.settings, sync_enabled=True))
    monkeypatch.setattr(jobs, "settings", cfg.settings)
    jobs.stop_scheduler()
    s = jobs.start_scheduler()
    try:
        assert s is not None and s.running
        assert {j.id for j in s.get_jobs()} == {"quotes", "daily_bars", "market_stats"}
        assert str(s.timezone) == "Asia/Shanghai"
    finally:
        jobs.stop_scheduler()
