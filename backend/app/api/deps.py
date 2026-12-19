"""依赖与鉴权：管理接口不对匿名访问开放。"""
from __future__ import annotations
from fastapi import Header, HTTPException
from app.core.config import settings


def require_admin(x_admin_token: str | None = Header(default=None)) -> None:
    """未配置 admin token 时，管理接口一律拒绝（fail-closed）。"""
    if not settings.admin_token or x_admin_token != settings.admin_token:
        raise HTTPException(status_code=403, detail="管理接口不对匿名访问开放")
