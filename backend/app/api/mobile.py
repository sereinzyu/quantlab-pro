"""手机证券行情与研究接口：全部基于同花顺公开真实行情。"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.indicators.engine import compute
from app.providers.registry import get_provider
from app.providers.ths_public import UNIVERSE, INDEX_CODES
from app.providers.validation import exchange_of, normalize_code

router = APIRouter(prefix="/api", tags=["mobile"])


def _provider():
    p = get_provider()
    if not hasattr(p, "rankings"):
        raise HTTPException(status_code=503, detail="当前数据源不支持行情榜单")
    return p


def _code(code: str) -> str:
    try:
        return normalize_code(code)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/market/status")
def market_status():
    return _provider().market_status()


@router.get("/market/breadth")
def market_breadth():
    return _provider().market_breadth()


@router.get("/market/rankings")
def rankings(kind: str = "gainers", limit: int = Query(default=10, ge=1, le=20)):
    if kind not in ("gainers", "losers", "amount"):
        raise HTTPException(status_code=422, detail="kind 必须是 gainers/losers/amount")
    try:
        return _provider().rankings(kind, limit)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(e)[:160]) from e


@router.get("/market/sectors")
def sectors(kind: str = "industry", limit: int = Query(default=10, ge=1, le=20)):
    if kind not in ("industry", "concept"):
        raise HTTPException(status_code=422, detail="kind 必须是 industry/concept")
    try:
        return _provider().sectors(kind, limit)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(e)[:160]) from e


@router.get("/market/universe")
def universe():
    """研究标的池（真实 A 股），供行情列表与自选股使用。"""
    idx = set(INDEX_CODES)
    return {
        "count": len(UNIVERSE),
        "indices": [{"code": c, "name": n, "exchange": exchange_of(c), "is_index": True}
                    for c, n in get_provider().universe().items() if c in idx],
        "data": [{"code": c, "name": v[0], "industry": v[1],
                  "exchange": exchange_of(c), "is_index": c in idx} for c, v in UNIVERSE.items()],
        "source": "同花顺公开行情接口 / 腾讯财经公开报价",
    }


@router.get("/market/quotes")
def quotes(codes: str = ""):
    """批量真实报价；codes 为逗号分隔的 6 位代码。"""
    p = _provider()
    wanted = [c.strip() for c in codes.split(",") if c.strip()][:60]
    if not wanted:
        wanted = list(UNIVERSE)
    env = p.fetch_quotes(wanted)
    return {"ok": env.ok, "status": env.status.value, "source": env.source,
            "updated_at": env.updated_at, "count": len(env.data or []),
            "data": [q.__dict__ for q in (env.data or [])],
            "data_type": env.data_type.value, "license_note": env.license_note}


@router.get("/stocks/{code}/detail")
def stock_detail(code: str):
    try:
        return _provider().stock_detail(_code(code))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(e)[:160]) from e


@router.get("/stocks/{code}/minute")
def stock_minute(code: str):
    try:
        return _provider().minute(_code(code))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(e)[:160]) from e


@router.get("/stocks/{code}/five-day")
def stock_five_day(code: str):
    try:
        return _provider().five_day(_code(code))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(e)[:160]) from e


@router.get("/stocks/{code}/kline")
def stock_kline(code: str, period: str = "day", limit: int = Query(default=160, ge=10, le=1000)):
    if period not in ("day", "week", "month"):
        raise HTTPException(status_code=422, detail="period 必须是 day/week/month")
    try:
        return _provider().kline(_code(code), period, limit)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(e)[:160]) from e


@router.get("/stocks/{code}/indicators")
def stock_indicators(code: str, name: str = "MACD",
                     period: int = Query(default=14, ge=2, le=200),
                     kline_period: str = "day", limit: int = Query(default=160, ge=30, le=1000)):
    """基于真实 K 线计算 MA / MACD / KDJ / RSI 等指标。"""
    try:
        rows = _provider().kline(_code(code), kline_period, limit)["data"]
        return {"code": code, "name": name, "period": period,
                "kline_period": kline_period,
                "source": "同花顺公开行情接口 /v6/line + 本地指标计算",
                **compute(name, rows, {"period": period})}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(e)[:160]) from e
