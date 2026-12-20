"""第三阶段：同花顺公开真实行情与手机端 API 测试。

网络类测试在公开接口不可达时如实 skip，不填充任何推断值。
"""
from __future__ import annotations
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

import app.core.config as cfg
import app.providers.registry as reg
from app.database import connection
from app.main import app
from app.providers.base import ProviderRole
from app.providers.ths_public import ThsPublicProvider, UNIVERSE, INDEX_CODES
from app.core.models import DataType


@pytest.fixture()
def real_env(tmp_path, monkeypatch):
    connection.close_conn()
    monkeypatch.setattr(cfg, "settings", replace(cfg.settings, db_path=str(tmp_path / "p3.duckdb"),
                                                 bootstrap_enabled=False))
    monkeypatch.setattr(connection, "settings", cfg.settings)
    monkeypatch.setattr(reg, "settings", replace(reg.settings, provider="ths_public",
                                                 public_deploy=True))
    reg.get_provider.cache_clear()
    yield
    connection.close_conn()
    reg.get_provider.cache_clear()


def test_provider_manifest_and_universe():
    p = ThsPublicProvider()
    assert p.name == "ths_public"
    assert p.role is ProviderRole.AUTHORIZED_MARKET_DATA
    assert p.data_type is DataType.REAL_MARKET
    assert p.public_display_allowed is True
    assert "同花顺" in p.license_note and "腾讯" in p.license_note
    assert len(UNIVERSE) >= 30 and INDEX_CODES == ["000001", "399001", "399006", "000300"]
    m = p.manifest()
    assert m["data_type"] == "real_market_quotes"
    assert m["capabilities"]["minute"] and m["capabilities"]["rankings"]
    assert p.describe()["source"].startswith("同花顺")
    assert len(p.universe()) >= len(UNIVERSE)


def test_public_deploy_allows_real_market_provider(real_env):
    assert reg.public_deploy_violation() == ""
    assert reg.get_provider().name == "ths_public"


def test_real_quotes():
    p = ThsPublicProvider()
    env = p.fetch_quotes(["000001", "399001", "600519"])
    if not env.ok:
        pytest.skip(f"公开报价接口不可用：{env.reason}")
    assert env.status.value in ("delayed", "realtime")
    assert env.data_type is DataType.REAL_MARKET
    assert len(env.data) == 3
    for q in env.data:
        assert q.code and q.name and q.price > 0
    assert "上证指数" in [q.name for q in env.data]


def test_real_kline_periods():
    p = ThsPublicProvider()
    for period in ("day", "week", "month"):
        try:
            d = p.kline("600519", period, 60)
        except Exception as e:  # noqa: BLE001
            pytest.skip(f"公开 K 线接口不可用（{period}）：{str(e)[:120]}")
        assert d["count"] > 20
        dates = [r["trade_date"] for r in d["data"]]
        assert dates == sorted(dates)
        assert all(r["high"] >= r["low"] and r["volume"] > 0 for r in d["data"])


def test_mobile_api_endpoints(real_env):
    with TestClient(app) as c:
        for path in ("/api/market/status", "/api/market/breadth", "/api/market/universe",
                     "/api/market/quotes?codes=600519,300750",
                     "/api/market/rankings?kind=gainers&limit=5",
                     "/api/market/sectors?kind=industry&limit=5"):
            r = c.get(path)
            assert r.status_code == 200, (path, r.status_code, r.text[:200])
        u = c.get("/api/market/universe").json()
        assert u["count"] == len(UNIVERSE) and len(u["indices"]) == 4
        q = c.get("/api/market/quotes?codes=600519").json()
        assert q["ok"] and q["count"] >= 1
        d = c.get("/api/stocks/600519/detail").json()
        assert d["code"] == "600519" and d["price"] > 0
        for k in ("open", "high", "low", "volume", "amount", "turnover_rate", "pct_change"):
            assert k in d, k
        k = c.get("/api/stocks/600519/kline?period=day&limit=80").json()
        assert k["count"] >= 30 and k["data_type"] == "real_market_quotes"
        ind = c.get("/api/stocks/600519/indicators?name=MACD&limit=80").json()
        assert len(ind["DIF"]) == len(k["data"]) and "engine" in ind
        ind2 = c.get("/api/stocks/600519/indicators?name=KDJ&period=9&limit=80").json()
        assert len(ind2["K"]) == len(k["data"])


def test_manifest_reports_real_market(real_env):
    with TestClient(app) as c:
        m = c.get("/api/data/manifest").json()
        assert m["active_provider"] == "ths_public"
        assert m["active_manifest"]["data_type"] == "real_market_quotes"
        assert "同花顺" in m["active_manifest"]["source"]
