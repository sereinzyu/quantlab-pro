"""行情查询接口：所有响应都带来源、数据类型、时间范围、更新时间与授权状态。"""
from __future__ import annotations
from fastapi import APIRouter, Depends, HTTPException, Query

from app.providers.registry import dataset_manifest, get_provider
from app.providers.validation import exchange_of, normalize_code
from app.repositories import market_repo
from app.schemas.market import BarOut, EnvelopeOut, QuoteOut, SearchResult, SyncRequest
from app.api.deps import require_admin
from app.services import ingestion

router = APIRouter(prefix="/api", tags=["market"])


def _envelope(env) -> EnvelopeOut:
    return EnvelopeOut(ok=env.ok, status=env.status.value, source=env.source,
                       updated_at=env.updated_at, license_note=env.license_note,
                       warnings=env.warnings[:10], reason=env.reason, data=env.data,
                       data_type=env.data_type.value, date_range=env.date_range,
                       public_display_allowed=env.public_display_allowed)


def _index_codes() -> list[str]:
    codes = get_provider().index_codes()
    return codes or ["000001", "399001", "399006", "000688"]


@router.get("/market/indices", response_model=EnvelopeOut)
def market_indices():
    """指数快照。模拟数据集标注 synthetic_demo，不声称实时。"""
    return _envelope(get_provider().fetch_quotes(_index_codes()))


@router.get("/market/overview", response_model=EnvelopeOut)
def market_overview():
    """市场总览：只返回真实可取的数据，不可用的统计项明确标注。"""
    env = get_provider().fetch_quotes(_index_codes())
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
    """按代码/名称搜索当前数据源的研究标的池（非全市场清单）。"""
    provider = get_provider()
    text = q.strip().lower()
    idx = set(provider.index_codes())
    out = []
    for code, name in provider.universe().items():
        if len(code) != 6:
            continue
        if not text or text in code or text in name:
            out.append(SearchResult(code=code, name=name, exchange=exchange_of(code),
                                    is_index=code in idx))
    return out[:30]


@router.get("/stocks/{code}", response_model=EnvelopeOut)
def stock_quote(code: str):
    try:
        c = normalize_code(code)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return _envelope(get_provider().fetch_quotes([c]))


@router.get("/stocks/{code}/bars")
def stock_bars(code: str, start: str = "2023-01-01", end: str = "2026-12-31",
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
            return {"ok": False, "status": "unavailable", "source": "ingestion",
                    "updated_at": "", "reason": str(e), "count": 0, "data": []}
    rows = market_repo.get_bars(c, start, end, adjust)
    p = get_provider()
    return {"ok": True, "status": "historical", "code": c, "adjust": adjust,
            "source": rows[0]["source"] if rows else "本地无数据，请通过管理接口触发同步",
            "data_type": p.data_type.value,
            "date_range": {"start": p.date_range[0], "end": p.date_range[1]},
            "public_display_allowed": p.public_display_allowed,
            "updated_at": p.manifest().get("updated_at", ""),
            "count": len(rows), "data": [BarOut(**r) for r in rows],
            "note": "数据来源、类型、时间范围与授权状态见 /api/data/manifest"}


@router.get("/data/manifest")
def data_manifest():
    """数据清单：来源、类型、覆盖时间范围、更新时间、授权与公网隔离状态。"""
    m = dataset_manifest()
    m["coverage"] = market_repo.coverage()
    return m


@router.get("/data/status")
def data_status():
    """数据管理中心：状态、覆盖、质量、最近同步、失败原因、重试记录。"""
    d = ingestion.data_center_status()
    d["data_manifest"] = dataset_manifest()
    return d


@router.post("/admin/sync")
def admin_sync(req: SyncRequest, _: None = Depends(require_admin)):
    """管理接口：需 X-Admin-Token；匿名一律 403。"""
    try:
        result = ingestion.sync_daily_bars(req.code, req.start, req.end)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "reason": str(e)}
    return {"ok": True, **result}
