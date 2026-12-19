"""绩效指标计算测试。"""
from __future__ import annotations
import pytest
from app.analytics.performance import _returns
from app.backtesting.engine import run_backtest
from app.repositories import market_repo
from app.database import connection


def test_returns_from_own_equity():
    eq = [{"date": "2026-01-01", "equity": 100}, {"date": "2026-01-02", "equity": 110},
          {"date": "2026-01-05", "equity": 99}]
    r = _returns({"equity_curve": eq})
    assert len(r) == 2 and abs(r.iloc[0] - 0.1) < 1e-9


def test_metrics_and_reports(tmp_path, monkeypatch):
    import app.core.config as cfg
    from dataclasses import replace
    connection.close_conn()
    monkeypatch.setattr(cfg, "settings", replace(cfg.settings, db_path=str(tmp_path/"p.duckdb")))
    monkeypatch.setattr(connection, "settings", cfg.settings)
    bars = [{"trade_date": f"2025-{(i//22)+1:02d}-{(i%22)+1:02d}", "code": "600519",
             "open": 10+i*0.05, "high": 10.4+i*0.05, "low": 9.7+i*0.05, "close": 10+i*0.05,
             "volume": 10000, "amount": None, "adjust": "qfq", "source": "test"} for i in range(120)]
    r = run_backtest("600519", "ma_cross", bars, {"fast": 5, "slow": 20})
    market_repo.save_backtest(r["run_id"], r)
    from app.analytics import performance
    m = performance.metrics(r["run_id"])
    assert "qs_sharpe" in m["metrics"] and "total_return" in m["metrics"]
    assert "equity_curve" in m and "monthly_heatmap" in m
    assert "date,equity" in performance.report_csv(r["run_id"])
    assert "绩效报告" in performance.report_html(r["run_id"])
    with pytest.raises(ValueError): performance.metrics("not-exist")
    connection.close_conn()
