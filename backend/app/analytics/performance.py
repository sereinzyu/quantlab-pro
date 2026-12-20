"""绩效分析：QuantStats + 自定义指标，输入必须是本项目自身回测收益序列。"""
from __future__ import annotations
import io
import json
import numpy as np
import pandas as pd
import quantstats as qs

from app.repositories import market_repo
from app.providers.registry import get_provider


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
    p = get_provider()
    return {"run_id": run_id, "metrics": out, "trades": trades,
            "monthly_heatmap": heat, "equity_curve": eq,
            "source": p.manifest().get("source", p.name),
            "data_type": p.data_type.value,
            "date_range": {"start": p.date_range[0], "end": p.date_range[1]},
            "updated_at": p.manifest().get("updated_at", ""),
            "public_display_allowed": p.public_display_allowed,
            "license_note": p.license_note,
            "note": "QuantStats 输入为本项目回测收益序列，未调用任何海外行情数据；"
                    "底层行情数据类型见 data_type 字段，模拟数据不得表述为真实行情。"}


def report_csv(run_id: str) -> str:
    d = metrics(run_id)
    buf = io.StringIO()
    for key in ("source", "data_type", "date_range", "updated_at", "license_note"):
        buf.write(f"# {key}: {d[key]}\n")
    pd.DataFrame(d["equity_curve"]).to_csv(buf, index=False)
    return buf.getvalue()


def report_html(run_id: str) -> str:
    d = metrics(run_id)
    rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in d["metrics"].items())
    warn = ("<div class='notice'>本报告的底层行情为<b>明确标注的模拟数据</b>，非真实市场行情，"
            "不得用于投资依据。</div>" if d["data_type"] == "simulated_ohlcv" else "")
    return ("<html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>QuantLab Pro 绩效报告</title>"
            "<style>body{background:#f4f7fb;color:#1b2a41;font-family:-apple-system,'PingFang SC',sans-serif;"
            "padding:24px;max-width:960px;margin:auto}h1{color:#1557b0;font-size:22px}"
            ".card{background:#fff;border:1px solid #dde5f0;border-radius:10px;padding:18px;margin:16px 0}"
            "table{border-collapse:collapse;width:100%;background:#fff}td,th{border:1px solid #dde5f0;"
            "padding:8px 12px;text-align:left}th{background:#eef4fd;color:#1557b0}"
            ".notice{background:#fff4e5;border:1px solid #f0c987;color:#8a5300;padding:12px;border-radius:8px}"
            ".muted{color:#5b6b85;font-size:13px;line-height:1.8}</style></head><body>"
            "<h1>QuantLab Pro 绩效报告</h1>"
            f"<div class='card'><p>运行 ID：<b>{run_id}</b></p>"
            f"<p class='muted'>数据来源：{d['source']}<br>数据类型：{d['data_type']}<br>"
            f"时间范围：{d['date_range']['start']} ~ {d['date_range']['end']}<br>更新时间：{d['updated_at']}<br>"
            f"授权说明：{d['license_note']}</p>{warn}</div>"
            f"<div class='card'><table><tr><th>指标</th><th>数值</th></tr>{rows}</table></div>"
            f"<p class='muted'>{d['note']}</p></body></html>")
