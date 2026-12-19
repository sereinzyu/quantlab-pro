"""行情查询接口：所有响应都带来源、更新时间与数据状态。"""
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, Query

from app.providers.registry import get_provider
from app.providers.tencent import INDEX_CODES, RESEARCH_UNIVERSE
from app.providers.validation import exchange_of, normalize_code
from app.repositories import market_repo
from app.schemas.market import BarOut, EnvelopeOut, QuoteOut, SearchResult, SyncRequest
from app.api.deps import require_admin
from app.services import ingestion

router = APIRouter(prefix="/api", tags=["market"])


def _envelope(env) -> EnvelopeOut:
    return EnvelopeOut(ok=env.ok, status=env.status.value, source=env.source,
                       updated_at=env.updated_at, license_note=env.license_note,
                       warnings=env.warnings[:10], reason=env.reason, data=env.data)


@router.get("/market/indices", response_model=EnvelopeOut)
def market_indices():
    """四大指数快照。公开快照标注 delayed，不声称实时。"""
    return _envelope(get_provider().fetch_quotes(INDEX_CODES))


@router.get("/market/overview", response_model=EnvelopeOut)
def market_overview():
    """市场总览：只返回真实可取的数据，不可用的统计项明确标注。"""
    env = get_provider().fetch_quotes(INDEX_CODES)
    unavailable = {
        "market_amount": "数据源未提供全市场成交额合计，不可用",
        "advancers_decliners_unchanged": "无全市场逐股数据，不可用",
        "industry_ranking": "数据源未提供行业板块数据，不可用",
        "industry_heatmap": "数据源未提供行业板块数据，不可用",
        "limit_up_down_stats": "无全市场涨跌停统计，不可用",
        "market_breadth": "无全市场逐股数据，不可用",
    }
    out = _envelope(env)
    out.data = {"indices": [q.__dict__ for q in (env.data or [])],
               "unavailable_metrics": unavailable,
               "note": "不可用项不做推断、不填充虚假统计；研究标的池非全市场股票列表。"}
    return out


@router.get("/stocks/search")
def search(q: str = Query(default="", max_length=32)) -> list[SearchResult]:
    """按代码/名称搜索研究标的池（非全市场清单）。"""
    text = q.strip().lower()
    out = []
    for code, name in RESEARCH_UNIVERSE.items():
        if len(code) != 6:
            continue
        if not text or text in code or text in name:
            out.append(SearchResult(code=code, name=name, exchange=exchange_of(code),
                                    is_index=code in INDEX_CODES))
    return out[:30]


@router.get("/stocks/{code}", response_model=EnvelopeOut)
def stock_quote(code: str):
    try:
        c = normalize_code(code)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return _envelope(get_provider().fetch_quotes([c]))


@router.get("/stocks/{code}/bars")
def stock_bars(code: str, start: str = "2025-01-01", end: str = "2026-12-31",
               adjust: str = "qfq", refresh: bool = False):
    """历史日K：优先读 DuckDB；refresh=true 时从 provider 增量同步（管理接口）。"""
    try:
        c = normalize_code(code)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    if adjust not in ("qfq", "hfq", "none"):
        raise HTTPException(status_code=422, detail="adjust 必须是 qfq/hfq/none")
    if refresh:
        require_admin()
        try:
            ingestion.sync_daily_bars(c, start, end, adjust)
        except Exception as e:  # noqa: BLE001
            return EnvelopeOut(ok=False, status="unavailable", source="ingestion",
                               updated_at="", reason=str(e))
    rows = market_repo.get_bars(c, start, end, adjust)
    return {"ok": True, "status": "historical", "code": c, "adjust": adjust,
            "source": rows[0]["source"] if rows else "本地无数据，请通过管理接口触发同步",
            "count": len(rows), "data": [BarOut(**r) for r in rows],
            "note": "历史行情；数据来源与授权状态见 /api/data/status"}


@router.get("/data/status")
def data_status():
    """数据管理中心：状态、覆盖、质量、最近同步、失败原因、重试记录。"""
    return ingestion.data_center_status()


@router.post("/admin/sync")
def admin_sync(req: SyncRequest, _: None = Depends(require_admin)):
    """管理接口：需 X-Admin-Token；匿名一律 403。"""
    try:
        result = ingestion.sync_daily_bars(req.code, req.start, req.end)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "reason": str(e)}
    return {"ok": True, **result}
