"""技术指标接口。"""
from __future__ import annotations
from fastapi import APIRouter, HTTPException, Query
from app.indicators.engine import compute, INDICATORS
from app.repositories import market_repo

router = APIRouter(prefix="/api/indicators", tags=["indicators"])


@router.get("/list")
def indicator_list():
    return {"indicators": sorted(INDICATORS)}


@router.get("/series")
def series(code: str = "600519", name: str = "MACD", period: int = Query(default=14, ge=2, le=200),
           start: str = "2024-01-01", end: str = "2026-12-31"):
    try:
        bars = market_repo.get_bars(code, start, end)
        return compute(name, bars, {"period": period})
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
