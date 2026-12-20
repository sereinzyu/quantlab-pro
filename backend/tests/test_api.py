"""Phase 04 API 测试：健康检查、参数校验、异常处理、无效代码、管理接口权限、空数据。"""
from __future__ import annotations
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """API 测试使用独立 DuckDB 文件，避免与外部同步进程争用同一文件。"""
    import app.core.config as cfg
    from dataclasses import replace
    from app.database import connection
    connection.close_conn()
    monkeypatch.setattr(cfg, "settings", replace(cfg.settings, db_path=str(tmp_path / "api.duckdb")))
    monkeypatch.setattr(connection, "settings", cfg.settings)
    yield
    connection.close_conn()


@pytest.fixture()
def client(isolated_db):
    with TestClient(app) as c:
        yield c


def test_health_and_system(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["status"] in ("ok", "degraded")
    info = client.get("/api/system/info").json()
    assert "api_docs" in info and "admin_token" not in str(info).lower()
    assert "api_key" not in str(info).lower()
    assert client.get("/api/system/providers").status_code == 200


def test_no_secrets_in_public_endpoints(client):
    body = ""
    for path in ["/api/health", "/api/system/info", "/api/system/providers",
                 "/api/system/limits", "/api/data/status", "/openapi.json"]:
        body += client.get(path).text
    import re
    assert not re.search(r"(gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}", body)
    assert "HITHINK_API_KEY" not in body or "你的" in body


def test_invalid_code_and_params(client):
    assert client.get("/api/stocks/ABC").status_code == 400
    assert client.get("/api/stocks/600519/bars?adjust=bad").status_code == 422
    assert client.get("/api/stocks/search?q=" + "x" * 100).status_code == 422


def test_admin_sync_forbidden_for_anonymous(client):
    r = client.post("/api/admin/sync", json={"code": "600519"})
    assert r.status_code == 403


def test_bars_empty_state(client):
    r = client.get("/api/stocks/600519/bars?start=2030-01-01&end=2030-01-31")
    assert r.status_code == 200
    assert r.json()["count"] == 0
    assert "无数据" in r.json()["source"]


def test_unknown_api_404(client):
    assert client.get("/api/does-not-exist").status_code == 404


def test_overview_declares_unavailable(client):
    r = client.get("/api/market/overview")
    assert r.status_code == 200
    d = r.json()
    assert "unavailable_metrics" in (d.get("data") or {})
    assert d["status"] in ("delayed", "unavailable", "historical", "realtime", "synthetic_demo")


def test_data_status_shape(client):
    d = client.get("/api/data/status").json()
    assert {"provider", "coverage", "recent_syncs", "quality_issues"} <= set(d)
