"""系统管理：健康检查、版本、运行状态、调度状态、API 文档入口。"""
from __future__ import annotations
import logging
from fastapi import APIRouter
from app.core.config import settings
from app.database import connection
from app.scheduler import jobs
from app.providers.registry import get_provider, list_providers, dataset_manifest

router = APIRouter(tags=["system"])
log = logging.getLogger("quantlab.system")

VERSION = "0.1.0"


@router.get("/api/health")
def health():
    try:
        connection.get_conn().execute("SELECT 1").fetchone()
        db_ok = True
    except Exception:  # noqa: BLE001
        db_ok = False
    return {"status": "ok" if db_ok else "degraded", "version": VERSION,
            "env": settings.env, "database": db_ok, "timezone": settings.tz}


@router.get("/api/system/info")
def system_info():
    """仅返回非敏感配置；密钥、令牌、数据库路径等绝不通过公开接口返回。"""
    p = get_provider()
    return {"version": VERSION, "env": settings.env, "timezone": settings.tz,
            "provider": settings.provider, "data_type": p.data_type.value,
            "public_deploy": settings.is_public_deploy,
            "public_display_allowed": p.public_display_allowed,
            "sync_enabled": settings.sync_enabled,
            "scheduler": jobs.scheduler_status(),
            "api_docs": "/docs", "openapi": "/openapi.json", "data_manifest": "/api/data/manifest",
            "logging": "标准输出 + sync_log 记录运行与失败原因"}


@router.get("/api/system/providers")
def providers():
    return {"providers": list_providers(), "active": get_provider().name,
            "isolation": dataset_manifest()["isolation"]}


@router.get("/api/system/limits")
def limits():
    return {"rate_limit": "60/minute per IP（slowapi）", "admin_endpoints": "需 X-Admin-Token",
            "anonymous": "仅可访问公开行情与状态接口"}
