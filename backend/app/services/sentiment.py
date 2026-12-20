"""市场情绪分析：只统计研究标的池内真实可取的数据，口径明确。"""
from __future__ import annotations
from app.providers.registry import get_provider


def _codes() -> list[str]:
    """兼容任意 provider（含仅实现 fetch_quotes 的测试桩），不假设额外接口。"""
    p = get_provider()
    universe = getattr(p, "universe", None)
    index_codes = getattr(p, "index_codes", None)
    if not callable(universe):
        return []
    idx = set(index_codes() if callable(index_codes) else [])
    return [c for c in universe() if len(c) == 6 and c not in idx]


def overview() -> dict:
    CODES = _codes()
    env = get_provider().fetch_quotes(CODES)
    if not env.ok:
        return {"ok": False, "status": env.status.value, "reason": env.reason,
                "metrics": {}, "distribution": [], "methodology": {},
                "unavailable": {"全市场情绪": "数据源不可用"}}
    qs = env.data
    ups = [q for q in qs if q.pct_change > 0]
    downs = [q for q in qs if q.pct_change < 0]
    flat = [q for q in qs if q.pct_change == 0]
    limit_ups = [q for q in qs if q.limit_up and q.price >= q.limit_up * 0.999]
    limit_downs = [q for q in qs if q.limit_down and q.price <= q.limit_down * 1.001]
    # 涨跌分布：按涨跌幅分桶，仅覆盖研究标的池
    bins = [(-100, -7), (-7, -3), (-3, 0), (0, 3), (3, 7), (7, 100)]
    labels = ["<-7%", "-7~-3%", "-3~0%", "0~3%", "3~7%", ">7%"]
    dist = [[labels[i], sum(1 for q in qs if lo < q.pct_change <= hi)] for i, (lo, hi) in enumerate(bins)]
    return {
        "ok": True, "status": env.status.value, "source": env.source, "updated_at": env.updated_at,
        "data_type": env.data_type.value, "date_range": env.date_range,
        "public_display_allowed": env.public_display_allowed, "license_note": env.license_note,
        "sample_size": len(qs),
        "metrics": {"上涨家数(池内)": len(ups), "下跌家数(池内)": len(downs),
                     "平盘家数(池内)": len(flat), "涨停数(池内)": len(limit_ups),
                     "跌停数(池内)": len(limit_downs),
                     "池内平均涨跌幅": round(sum(q.pct_change for q in qs)/len(qs), 3),
                     "池内成交额合计(亿元)": round(sum(q.amount for q in qs)/1e8, 3)},
        "distribution": dist,
        "methodology": {
            "统计范围": f"研究标的池 {len(CODES)} 个标的（非全市场）；数据类型 {env.data_type.value}",
            "涨跌家数": "按报价快照涨跌幅 >0 / <0 / =0 计数",
            "涨停跌停": "报价快照价 >= 涨停价 / <= 跌停价，非全市场连板梯队",
            "涨跌分布": "按涨跌幅分桶计数，仅覆盖池内标的",
            "成交额变化": "池内成交额合计，按快照时间更新；无历史序列时不推断变化率",
        },
        "unavailable": {
            "炸板率": "无盘中逐笔数据，不做推断",
            "连板梯队": "无历史涨停序列，不做推断",
            "行业热度": "数据源未提供行业板块数据",
            "全市场涨跌家数": "无全市场逐股数据，明确不可用",
            "市场情绪历史变化": "当前仅快照统计，无授权历史全市场数据",
        },
        "note": ("所有指标均标注计算口径；不得通过不完整数据推断全市场统计。"
                 + ("当前为模拟数据，不代表真实市场情绪。" if env.status.value == "synthetic_demo" else "")),
    }
