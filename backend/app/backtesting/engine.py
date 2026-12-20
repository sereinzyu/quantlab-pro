"""A 股独立撮合与规则模拟模块（VectorBT 不承担 A 股规则）。

规则清单：T+1、涨跌停、最小 100 股、佣金（最低 5 元）、印花税（卖出）、滑点、
按实际交易日撮合、停牌日不成交（无 bar 即无该交易日）。
数据不足而未能准确模拟的规则（分红/除权、板块差异、历史交易日历）在 disclosures 中明确披露。
"""
from __future__ import annotations
import hashlib
import json
import math
from datetime import date

import numpy as np

from app.strategies.builtin import signals

DEFAULT_DISCLOSURES = [
    "历史日K为前复权数据；分红、配股与除权事件未单独建模，仅体现在复权价格中。",
    "涨跌停限制按主板 10% / 创业板与科创板 20% 近似，ST 股 5% 与新股上市前 5 日无涨跌幅规则未建模。",
    "交易日历以数据源实际返回的交易日为准，未使用官方节假日日历；停牌日因无日K而不参与撮合。",
    "未接入逐笔/集合竞价数据，成交价以次日开盘价加滑点近似，不等同于真实撮合。",
    "最小交易单位 100 股：若虚拟初始资金不足以买入 100 股，则该策略无成交（真实规则，非功能异常）。",
    "回测仅用于历史数据研究，不连接真实交易账户，不涉及真实资金。",
]


def _limit_ratio(code: str, trade_date: str) -> float:
    # 2020-08-24 创业板注册制后 20%；科创板自设立起 20%（近似，按适用市场及历史日期配置）
    if code.startswith(("30", "68")) and trade_date >= "2020-08-24":
        return 0.20
    if code.startswith("68"):
        return 0.20
    return 0.10


def run_backtest(code: str, strategy: str, bars: list[dict], params: dict,
                initial_capital: float = 100000.0, fee_rate: float = 0.0003,
                tax_rate: float = 0.001, slippage: float = 0.001) -> dict:
    if len(bars) < 30:
        raise ValueError("历史日K不足 30 个交易日，无法进行可信回测")
    if initial_capital <= 0 or fee_rate < 0 or tax_rate < 0 or slippage < 0:
        raise ValueError("资金与费率参数不合法")
    ent, ex = signals(strategy, bars, params)
    cash = float(initial_capital); shares = 0; last_buy_idx = -999
    equity_curve: list[dict] = []; trades: list[dict] = []
    n = len(bars)
    for i in range(n):
        b = bars[i]
        close, open_ = float(b["close"]), float(b["open"])
        # 当日信号在 T+1（下一根 bar）以开盘价成交，禁止未来数据
        sig_i = i - 1
        if sig_i >= 0 and shares == 0 and ent[sig_i]:
            ratio = _limit_ratio(code, b["trade_date"])
            limit_up = round(float(bars[sig_i]["close"]) * (1 + ratio), 2)
            px = open_ * (1 + slippage)
            if px < limit_up:
                qty = int(math.floor(cash / (px * (1 + fee_rate)) / 100) * 100)
                if qty >= 100:
                    gross = qty * px
                    fee = max(gross * fee_rate, 5.0)
                    cash -= gross + fee; shares = qty; last_buy_idx = i
                    trades.append({"date": b["trade_date"], "side": "买入", "price": round(px, 3),
                                  "shares": qty, "fee": round(fee, 2)})
        elif sig_i >= 0 and shares > 0 and ex[sig_i] and i > last_buy_idx:  # T+1
            ratio = _limit_ratio(code, b["trade_date"])
            limit_down = round(float(bars[sig_i]["close"]) * (1 - ratio), 2)
            px = open_ * (1 - slippage)
            if px > limit_down:
                gross = shares * px
                fee = max(gross * fee_rate, 5.0)
                tax = gross * tax_rate
                cash += gross - fee - tax
                trades.append({"date": b["trade_date"], "side": "卖出", "price": round(px, 3),
                               "shares": shares, "fee": round(fee + tax, 2)})
                shares = 0
        equity_curve.append({"date": b["trade_date"], "equity": round(cash + shares * close, 2),
                             "close": close})
    eq = np.array([p["equity"] for p in equity_curve])
    ret = np.diff(eq) / eq[:-1] if len(eq) > 1 else np.array([])
    total_return = float(eq[-1] / initial_capital - 1)
    years = max(len(bars) / 244, 1/244)
    annual = (1 + total_return) ** (1 / years) - 1
    peak = np.maximum.accumulate(eq)
    mdd = float(np.min((eq - peak) / peak))
    sharpe = float(np.mean(ret) / np.std(ret) * math.sqrt(244)) if len(ret) > 1 and np.std(ret) > 0 else 0.0
    downside = ret[ret < 0]
    sortino = float(np.mean(ret) / np.std(downside) * math.sqrt(244)) if len(downside) > 1 and np.std(downside) > 0 else 0.0
    sells = [t for t in trades if t["side"] == "卖出"]
    wins = sum(1 for j, t in enumerate(sells)
               if j < len(trades) - 1 and t["price"] > next((x["price"] for x in trades if x["side"] == "买入"), 0))
    metrics = {"total_return": round(total_return, 6), "annual_return": round(float(annual), 6),
               "max_drawdown": round(mdd, 6), "sharpe": round(sharpe, 4),
               "sortino": round(sortino, 4), "trade_count": len(trades),
               "win_rate": round(wins / len(sells), 4) if sells else 0.0,
               "annual_volatility": round(float(np.std(ret) * math.sqrt(244)), 6) if len(ret) > 1 else 0.0}
    # 样本内/外切分，缓解参数过拟合（不做最优参数挑选）
    cut = int(n * 0.7)
    is_oos = {"in_sample": [bars[0]["trade_date"], bars[cut-1]["trade_date"]],
              "out_of_sample": [bars[cut]["trade_date"], bars[-1]["trade_date"]],
              "in_sample_return": round(float(eq[cut] / eq[0] - 1), 6),
              "out_of_sample_return": round(float(eq[-1] / eq[cut] - 1), 6)}
    rid = hashlib.sha1(json.dumps([code, strategy, params, bars[0]["trade_date"],
                                  bars[-1]["trade_date"], initial_capital, fee_rate,
                                  tax_rate, slippage], sort_keys=True).encode()).hexdigest()[:16]
    no_trade = None
    if not trades:
        min_cost = min((b["open"] * 100 for b in bars), default=0)
        no_trade = ("无成交：虚拟初始资金不足以买入 100 股最小单位，或策略区间内未产生有效信号。"
                    f"区间内最低 100 股成本约 {min_cost:.0f} 元。可提高初始资金或调整参数/区间。")
    return {"run_id": rid, "code": code, "strategy": strategy, "params": params,
            "start_date": bars[0]["trade_date"], "end_date": bars[-1]["trade_date"],
            "initial_capital": initial_capital, "fee_rate": fee_rate, "tax_rate": tax_rate,
            "slippage": slippage, "metrics": metrics, "equity_curve": equity_curve,
            "trades": trades, "sample_split": is_oos, "disclosures": DEFAULT_DISCLOSURES,
            "source": "DuckDB 历史日K（数据源见 /api/data/status）", "no_trade_reason": no_trade}
