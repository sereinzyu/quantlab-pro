"""绩效分析：QuantStats + 自定义指标，输入必须是本项目自身回测收益序列。"""
from __future__ import annotations
import io
import json
import numpy as np
import pandas as pd
import quantstats as qs

from app.repositories import market_repo


def _returns(result: dict) -> pd.Series:
    eq = [p["equity"] for p in result["equity_curve"]]
    idx = pd.to_datetime([p["date"] for p in result["equity_curve"]])
    return pd.Series(eq, index=idx).pct_change().dropna()


def metrics(run_id: str) -> dict:
    runs = market_repo.list_backtests(200)
    if not any(r["run_id"] == run_id for r in runs):
        raise ValueError("回测运行不存在")
    # 从 DuckDB 取回完整结果
    from app.database.connection import get_conn
    con = get_conn()
    row = con.execute("""SELECT equity_curve, trades, disclosures, params, code, strategy
        FROM backtest_results WHERE run_id=?""", [run_id]).fetchone()
    if not row:
        raise ValueError("回测运行不存在")
    eq = json.loads(row[0]); trades = json.loads(row[1] or "[]")
    ret = _returns({"equity_curve": eq})
    out = {}
    for name, fn in [("sharpe", qs.stats.sharpe), ("sortino", qs.stats.sortino),
                     ("max_drawdown", qs.stats.max_drawdown), ("annual_return", qs.stats.cagr),
                     ("annual_volatility", qs.stats.volatility)]:
        try:
            v = fn(ret); out["qs_" + name] = round(float(v), 6) if v == v else None
        except Exception:  # noqa: BLE001
            out["qs_" + name] = None
    # 自定义口径（与回测引擎一致，作为交叉验证）
    e = np.array([p["equity"] for p in eq])
    out["total_return"] = round(float(e[-1] / e[0] - 1), 6)
    out["trade_count"] = len(trades)
    # 月度收益热力图（真实计算，不调用海外行情）
    s = pd.Series(e, index=pd.to_datetime([p["date"] for p in eq]))
    monthly = s.resample("ME").last().pct_change().dropna()
    heat = [[d.strftime("%Y-%m"), str(d.year), round(float(v) * 100, 3)] for d, v in monthly.items()]
    return {"run_id": run_id, "metrics": out, "trades": trades,
            "monthly_heatmap": heat, "equity_curve": eq,
            "note": "QuantStats 输入为本项目回测收益序列，未调用任何海外行情数据。"}


def report_csv(run_id: str) -> str:
    d = metrics(run_id)
    buf = io.StringIO()
    pd.DataFrame(d["equity_curve"]).to_csv(buf, index=False)
    return buf.getvalue()


def report_html(run_id: str) -> str:
    d = metrics(run_id)
    rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in d["metrics"].items())
    return ("<html><head><meta charset='utf-8'><title>QuantLab Pro 绩效报告</title>"
            "<style>body{background:#0c121c;color:#e6edf7;font-family:sans-serif;padding:24px}"
            "table{border-collapse:collapse}td,th{border:1px solid #22304a;padding:6px 12px}"
            "</style></head><body><h1>QuantLab Pro 绩效报告</h1>"
            f"<p>运行 ID：{run_id}</p><table><tr><th>指标</th><th>数值</th></tr>{rows}</table>"
            f"<p>{d['note']}</p></body></html>")
