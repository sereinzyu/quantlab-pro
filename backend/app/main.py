"""QuantLab Pro 单端口 HTTP 应用：FastAPI API + 前端静态产物。"""
from __future__ import annotations
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api import market, system, indicators, backtest, analytics, sentiment, mobile
from app.core.config import settings
from app.core.errors import install_error_handlers
from app.database import connection
from app.providers.registry import get_provider, public_deploy_violation
from app.scheduler import jobs
from app.services import ingestion

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("quantlab")
ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "frontend" / "dist"

limiter = Limiter(key_func=get_remote_address, default_limits=["60/minute"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    p = get_provider()                       # 内含公网/本地数据隔离 fail-closed 校验
    violation = public_deploy_violation(p)
    if violation:
        raise RuntimeError(violation)
    connection.get_conn()
    boot = ingestion.bootstrap_active_provider() if settings.bootstrap_enabled else {"bars_written": 0}
    jobs.start_scheduler()
    log.info("QuantLab Pro started provider=%s data_type=%s public_display_allowed=%s bootstrap_bars=%s",
             p.name, p.data_type.value, p.public_display_allowed, boot["bars_written"])
    yield
    jobs.stop_scheduler()
    connection.close_conn()


app = FastAPI(title="QuantLab Pro", version="0.2.0",
              description="QuantLab Pro · A 股行情与量化研究平台（同花顺公开行情接口）",
              lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
install_error_handlers(app)
app.include_router(system.router)
app.include_router(market.router)
app.include_router(indicators.router)
app.include_router(backtest.router)
app.include_router(analytics.router)
app.include_router(sentiment.router)
app.include_router(mobile.router)


@app.get("/api/ping")
def ping():
    return {"pong": True}


# 单端口托管前端产物（若已构建）
if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")


@app.get("/{full_path:path}", include_in_schema=False)
def spa_fallback(full_path: str):
    if full_path.startswith(("api/", "docs", "openapi.json", "redoc")):
        return JSONResponse(status_code=404, content={"ok": False, "error": "接口不存在"})
    index = DIST / "index.html"
    if index.exists():
        return FileResponse(index)
    return JSONResponse(status_code=200, content={"ok": True, "app": "QuantLab Pro",
        "message": "前端产物尚未构建，API 已就绪。访问 /docs 查看接口文档。"})
