"""策略回测接口。"""
from __future__ import annotations
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.backtesting.engine import run_backtest
from app.backtesting.vectorbt_research import parameter_sensitivity
from app.providers.registry import get_provider
from app.repositories import market_repo

router = APIRouter(prefix="/api/backtest", tags=["backtest"])


class BacktestRequest(BaseModel):
    code: str = Field(default="600519", pattern=r"^[0-9]{6}$")
    strategy: str = "ma_cross"
    start: str = "2024-01-01"
    end: str = "2026-12-31"
    fast: int = 5
    slow: int = 20
    initial_capital: float = 100000
    fee_rate: float = 0.0003
    tax_rate: float = 0.001
    slippage: float = 0.001


@router.post("/run")
def run(req: BacktestRequest):
    if req.strategy not in ("ma_cross", "rsi", "boll"):
        raise HTTPException(status_code=422, detail="策略必须是 ma_cross/rsi/boll")
    bars = market_repo.get_bars(req.code, req.start, req.end)
    if not bars:
        raise HTTPException(status_code=400, detail="本地无历史日K，请先通过数据同步接口写入")
    try:
        result = run_backtest(req.code, req.strategy, bars,
                              {"fast": req.fast, "slow": req.slow, "period": 14},
                              req.initial_capital, req.fee_rate, req.tax_rate, req.slippage)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    p = get_provider()
    m = p.manifest()
    result = {**result,
              "source": m.get("source", p.name), "data_type": p.data_type.value,
              "date_range": m.get("date_range", {}), "updated_at": m.get("updated_at", ""),
              "public_display_allowed": p.public_display_allowed,
              "license_note": p.license_note,
              "disclosures": list(result.get("disclosures", [])) + [
                  f"底层行情数据类型：{p.data_type.value}；来源：{m.get('source', p.name)}",
                  "模拟数据回测结果仅用于功能演示，不代表真实市场表现。" if
                  p.data_type.value == "simulated_ohlcv" else "历史数据回测仅用于研究，不代表未来表现。",
              ]}
    market_repo.save_backtest(result["run_id"], result)
    return result


@router.get("/list")
def list_runs():
    return {"runs": market_repo.list_backtests()}


@router.get("/sensitivity")
def sensitivity(code: str = "600519", start: str = "2024-01-01", end: str = "2026-12-31"):
    bars = market_repo.get_bars(code, start, end)
    if not bars:
        return {"grid": [], "note": "无历史日K"}
    return {"grid": parameter_sensitivity(bars),
            "note": "VectorBT 向量化研究仅用于参数敏感性，A 股规则以独立撮合模块为准"}
