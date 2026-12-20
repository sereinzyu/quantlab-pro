"""Phase 2 数据治理测试：四类角色、模拟数据质量、公网隔离、全链路标注。"""
from __future__ import annotations
from dataclasses import replace

import numpy as np
import pytest
from fastapi.testclient import TestClient

import app.core.config as cfg
from app.core.models import DataStatus
from app.database import connection
from app.main import app
from app.providers.base import ProviderRole
from app.providers.demo import DemoDataProvider, dataset
from app.providers.registry import (get_provider, list_providers, public_deploy_violation,
                                    dataset_manifest)
from app.providers.validation import validate_bars


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    connection.close_conn()
    monkeypatch.setattr(cfg, "settings", replace(cfg.settings, db_path=str(tmp_path / "p2.duckdb")))
    monkeypatch.setattr(connection, "settings", cfg.settings)
    get_provider.cache_clear()
    yield
    connection.close_conn()
    get_provider.cache_clear()


def test_four_provider_roles_registered():
    roles = {p["role"] for p in list_providers()}
    assert roles == {r.value for r in ProviderRole}
    by_name = {p["name"]: p for p in list_providers()}
    assert by_name["demo"]["public_display_allowed"] is True
    assert by_name["local_research"]["public_display_allowed"] is False
    assert by_name["gsas_open_benchmark"]["public_display_allowed"] is False
    assert "公开展示授权" in by_name["authorized_market_data"]["license_note"]
    assert by_name["authorized_market_data"]["capabilities"]["public_display"] is False


def test_default_provider_is_demo_and_labelled():
    p = get_provider()
    assert p.name == "demo" and p.role is ProviderRole.DEMO
    assert p.public_display_allowed is True
    assert p.data_type.value == "simulated_ohlcv"
    assert "非真实" in p.license_note


def test_demo_dataset_is_reproducible_and_valid():
    a, b = dataset(20261220), dataset(20261220)
    assert len(a) == 12
    assert a["600519"][0].trade_date == b["600519"][0].trade_date
    assert a["600519"][100].close == b["600519"][100].close
    c = dataset(999)
    assert c["600519"][100].close != a["600519"][100].close
    for code, bars in a.items():
        clean, issues = validate_bars(bars)
        assert len(clean) == len(bars) and not issues, (code, issues[:3])
        assert all(b.volume > 0 and b.amount and b.amount > 0 for b in bars)
        assert [b.trade_date for b in bars] == sorted(b.trade_date for b in bars)


def test_demo_has_trend_volatility_and_cross_symbol_correlation():
    ds = dataset()
    r1 = np.diff(np.log([b.close for b in ds["600519"]]))
    r2 = np.diff(np.log([b.close for b in ds["601318"]]))
    assert np.std(r1) > 0.005                       # 波动率
    assert abs(np.mean(r1)) < 0.02                   # 有漂移但不过度
    assert np.corrcoef(r1, r2)[0, 1] > 0.25          # 多标的关联性（共同市场因子）
    vols = [b.volume for b in ds["600519"]]
    assert min(vols) > 0 and np.std(vols) > 0        # 成交量随行情变化


def test_demo_envelope_metadata():
    p = DemoDataProvider()
    env = p.fetch_daily_bars("600519", "2024-01-01", "2026-12-31")
    assert env.status is DataStatus.SYNTHETIC_DEMO
    assert env.data_type.value == "simulated_ohlcv"
    assert env.date_range == {"start": "2023-01-03", "end": "2026-12-18"}
    assert env.public_display_allowed is True
    assert env.updated_at and "非真实" in env.license_note
    assert any("模拟数据" in w for w in env.warnings)
    q = p.fetch_quotes(["600519"])
    assert q.data[0].price == dataset()["600519"][-1].close   # 报价与日K一致


def test_public_deploy_rejects_unauthorized_provider(monkeypatch):
    import app.providers.registry as reg
    monkeypatch.setattr(reg, "settings", replace(reg.settings, public_deploy=True,
                                                  provider="local_research"))
    assert "数据隔离拦截" in public_deploy_violation()
    with pytest.raises(RuntimeError):
        get_provider()
    get_provider.cache_clear()
    monkeypatch.setattr(reg, "settings", replace(reg.settings, public_deploy=True, provider="demo"))
    assert public_deploy_violation() == ""
    assert get_provider().name == "demo"


def test_historical_dataset_verification_recorded():
    from app.providers.historical_dataset import HistoricalDatasetProvider, VERIFICATION
    p = HistoricalDatasetProvider()
    assert p.public_display_allowed is False
    assert "403" in VERIFICATION["download_check"]
    assert "无法确认" in VERIFICATION["public_display_permission"]
    assert p.fetch_daily_bars("600519", "2019-01-01", "2019-12-31").ok is False


def test_manifest_and_full_chain_labelled():
    with TestClient(app) as c:
        m = c.get("/api/data/manifest").json()
        assert m["active_provider"] == "demo"
        assert m["active_manifest"]["data_type"] == "simulated_ohlcv"
        assert m["active_manifest"]["date_range"]["start"] == "2023-01-03"
        assert m["isolation"]["public_db"] != m["isolation"]["local_research_db"]

        idx = c.get("/api/market/indices").json()
        assert idx["status"] == "synthetic_demo" and idx["data_type"] == "simulated_ohlcv"
        assert idx["public_display_allowed"] is True and len(idx["data"]) == 4

        bars = c.get("/api/stocks/600519/bars").json()
        assert bars["count"] > 700 and bars["data_type"] == "simulated_ohlcv"

        s = c.get("/api/sentiment/overview").json()
        assert s["ok"] and s["data_type"] == "simulated_ohlcv" and s["sample_size"] == 8

        ind = c.get("/api/indicators/series?code=600519&name=RSI&period=14"
                    "&start=2023-01-01&end=2026-12-31").json()
        assert len(ind["RSI"]) == bars["count"]

        run = c.post("/api/backtest/run", json={"code": "600519", "strategy": "ma_cross",
                     "start": "2024-01-01", "end": "2026-12-31", "initial_capital": 1000000}).json()
        assert run["data_type"] == "simulated_ohlcv" and run["date_range"]["start"] == "2023-01-03"
        assert any("模拟数据" in d for d in run["disclosures"])
        rid = run["run_id"]

        perf = c.get(f"/api/analytics/metrics/{rid}").json()
        assert perf["data_type"] == "simulated_ohlcv" and "qs_sharpe" in perf["metrics"]
        csv = c.get(f"/api/analytics/report/{rid}?format=csv").text
        html = c.get(f"/api/analytics/report/{rid}?format=html").text
        assert "simulated_ohlcv" in csv and "date,equity" in csv
        assert "模拟数据" in html and "时间范围" in html and "#f4f7fb" in html


def test_search_uses_active_provider_universe():
    with TestClient(app) as c:
        found = c.get("/api/stocks/search?q=600519").json()
        assert len(found) == 1 and "模拟" in found[0]["name"]
        assert len(c.get("/api/stocks/search").json()) == 12
