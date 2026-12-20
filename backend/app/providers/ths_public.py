"""同花顺公开行情接口数据源（真实 A 股行情）。

实测量化口径：
  d.10jqka.com.cn  /v6/line/hs_{code}/01|11|21/last.js   日K / 周K / 月K
  d.10jqka.com.cn  /v6/time/hs_{code}/last.js             当日分时（268 点）
  d.10jqka.com.cn  /v6/realhead/hs_{code}/last.js         个股详情头部字段
  q.10jqka.com.cn  /index/index/board/all/field/...       涨幅 / 跌幅 / 成交额排行
  q.10jqka.com.cn  /thshy|gn/index/field/199112/...       行业 / 概念板块
  qt.gtimg.cn      /q=...                                   多标的实时报价快照

所有数据均来自上述公开接口，按公开接口使用条件用于行情展示与量化研究。
接口偶发 401/501（WAF）时做有限重试并返回明确的 unavailable，不做任何数值推断或填充。
"""
from __future__ import annotations

import json
import logging
import re
import threading
import time
from datetime import datetime, timezone

import requests

from app.core.models import DailyBar, DataEnvelope, DataStatus, DataType, ProviderHealth, Quote
from app.providers.base import MarketDataProvider, ProviderRole

log = logging.getLogger("quantlab.ths")

BASE_D = "http://d.10jqka.com.cn"
BASE_Q = "http://q.10jqka.com.cn"
TX_QUOTE = "http://qt.gtimg.cn/q="
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "http://d.10jqka.com.cn/",
}
LICENSE_NOTE = ("同花顺公开行情接口（d.10jqka.com.cn / q.10jqka.com.cn）"
                "与腾讯财经公开报价接口（qt.gtimg.cn），按公开接口使用条件用于行情展示与量化研究")

#: 研究标的池：真实 A 股代码 -> (名称, 同花顺行业)。非全市场清单。
UNIVERSE: dict[str, tuple[str, str]] = {
    "600519": ("贵州茅台", "白酒"),
    "000858": ("五粮液", "白酒"),
    "601318": ("中国平安", "保险"),
    "600036": ("招商银行", "银行"),
    "601166": ("兴业银行", "银行"),
    "300750": ("宁德时代", "电池"),
    "002594": ("比亚迪", "汽车整车"),
    "601012": ("隆基绿能", "光伏设备"),
    "600900": ("长江电力", "电力"),
    "601899": ("紫金矿业", "贵金属"),
    "600030": ("中信证券", "证券"),
    "300059": ("东方财富", "证券"),
    "000333": ("美的集团", "白色家电"),
    "000651": ("格力电器", "白色家电"),
    "600887": ("伊利股份", "饮料制造"),
    "603288": ("海天味业", "调味发酵品"),
    "600276": ("恒瑞医药", "化学制药"),
    "300760": ("迈瑞医疗", "医疗器械"),
    "002415": ("海康威视", "计算机设备"),
    "600703": ("三安光电", "光学光电子"),
    "688981": ("中芯国际", "半导体"),
    "002371": ("北方华创", "半导体"),
    "603259": ("药明康德", "医疗服务"),
    "600309": ("万华化学", "化学制品"),
    "601888": ("中国中免", "旅游及酒店"),
    "600028": ("中国石化", "石油加工贸易"),
    "601857": ("中国石油", "石油加工贸易"),
    "601398": ("工商银行", "银行"),
    "601288": ("农业银行", "银行"),
    "600000": ("浦发银行", "银行"),
    "000725": ("京东方A", "光学光电子"),
    "002230": ("科大讯飞", "软件开发"),
    "300308": ("中际旭创", "通信设备"),
    "002475": ("立讯精密", "消费电子"),
    "600690": ("海尔智家", "白色家电"),
    "601668": ("中国建筑", "建筑装饰"),
    "600585": ("海螺水泥", "建筑材料"),
    "601088": ("中国神华", "煤炭开采加工"),
    "000063": ("中兴通讯", "通信设备"),
}
#: 四大指数（腾讯报价代码 -> 6 位展示代码）
INDEX_CODES = ["000001", "399001", "399006", "000300"]
INDEX_EXCHANGE = {"000001": "sh", "399001": "sz", "399006": "sz", "000300": "sh"}

_CACHE: dict[str, tuple[float, object]] = {}
_LOCK = threading.Lock()


def _cache_get(key: str, ttl: float):
    with _LOCK:
        v = _CACHE.get(key)
        return v[1] if v and time.time() - v[0] < ttl else None


def _cache_set(key: str, value):
    with _LOCK:
        _CACHE[key] = (time.time(), value)


def _http(url: str, timeout: float = 8.0, retries: int = 3,
          referer: str | None = None, ttl: float = 180.0) -> str:
    """带缓存与有限重试的 GET；失败抛 RuntimeError，由调用方转成明确状态。

    同花顺公开榜单对部分路径会返回 401（WAF），因此失败时做有限退避重试，
    并由调用方降级到同样真实的标的池报价统计，绝不填充推断值。
    """
    hit = _cache_get(url, ttl)
    if hit is not None:
        return str(hit)
    headers = dict(HEADERS)
    if referer:
        headers["Referer"] = referer
    last = ""
    for i in range(retries):
        try:
            r = requests.get(url, headers=headers, timeout=timeout)
            if r.status_code == 200 and r.content:
                text = r.content.decode("gbk", errors="ignore") if "10jqka" in url or "gtimg" in url else r.text
                _cache_set(url, text)
                return text
            last = f"HTTP {r.status_code}"
        except Exception as e:  # noqa: BLE001
            last = str(e)[:120]
        if i < retries - 1:
            time.sleep(0.6 * (i + 1))
    raise RuntimeError(f"行情接口不可用: {last}")


def _jsonp(text: str) -> dict:
    m = re.search(r"\((.*)\)\s*;?\s*$", text, re.S)
    if not m:
        raise RuntimeError("行情接口返回格式异常")
    return json.loads(m.group(1))


def _num(s, default=0.0) -> float:
    try:
        return float(str(s).replace("%", "").replace(",", ""))
    except (TypeError, ValueError):
        return default


def _cells(row: str) -> list[str]:
    return [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip()
            for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]


def _rows(html: str) -> list[list[str]]:
    return [_cells(r) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S) if "<td" in r]


def _tx_code(code: str) -> str:
    if code in INDEX_EXCHANGE:
        return INDEX_EXCHANGE[code] + code
    return ("sh" if code.startswith(("6", "5", "9")) else "sz") + code


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ThsPublicProvider(MarketDataProvider):
    """同花顺公开行情接口 + 腾讯财经公开报价，真实 A 股行情。"""

    name = "ths_public"
    role = ProviderRole.AUTHORIZED_MARKET_DATA
    data_type = DataType.REAL_MARKET
    public_display_allowed = True
    license_note = LICENSE_NOTE
    date_range = ("1990-12-19", "")
    capabilities = {
        "quotes": True, "daily_bars": True, "weekly_bars": True, "monthly_bars": True,
        "minute": True, "five_day": True, "stock_detail": True, "rankings": True,
        "sectors": True, "market_breadth": True, "indices": True,
    }

    def __init__(self, timeout: float = 8.0):
        self.timeout = timeout

    # ---------- 基础契约 ----------
    def health(self) -> ProviderHealth:
        try:
            _http(TX_QUOTE + "sh600519", timeout=5, retries=2)
            return ProviderHealth(self.name, True, "同花顺 / 腾讯公开行情接口可达")
        except Exception as e:  # noqa: BLE001
            return ProviderHealth(self.name, False, str(e)[:160])

    def universe(self) -> dict[str, str]:
        return {**{c: v[0] for c, v in UNIVERSE.items()},
                "000001": "上证指数", "399001": "深证成指", "399006": "创业板指", "000300": "沪深300"}

    def index_codes(self) -> list[str]:
        return INDEX_CODES

    def describe(self) -> dict:
        d = super().describe()
        d["source"] = "同花顺公开行情接口 + 腾讯财经公开报价"
        d["coverage_note"] = f"研究标的池 {len(UNIVERSE)} 只真实 A 股 + 4 个指数；排行与板块来自同花顺全市场榜单"
        return d

    # ---------- 实时报价 ----------
    def fetch_quotes(self, codes: list[str]) -> DataEnvelope:
        """腾讯公开报价：一次请求批量取回真实行情快照。"""
        if not codes:
            return DataEnvelope(data=[], status=DataStatus.UNAVAILABLE, source="qt.gtimg.cn",
                                reason="代码列表为空", data_type=DataType.REAL_MARKET)
        q = ",".join(_tx_code(c) for c in codes)
        try:
            text = _http(TX_QUOTE + q, timeout=self.timeout)
        except RuntimeError as e:
            return DataEnvelope.unavailable("qt.gtimg.cn", str(e))
        out: list[Quote] = []
        for line in text.split(";"):
            m = re.search(r'v_\w+="(.*)"', line)
            if not m:
                continue
            f = m.group(1).split("~")
            if len(f) < 40:
                continue
            code = f[2]
            try:
                out.append(Quote(
                    code=code, exchange=_tx_code(code)[:2], name=f[1].replace(" ", ""),
                    price=_num(f[3]), prev_close=_num(f[4]), open=_num(f[5]),
                    high=_num(f[33]), low=_num(f[34]), change=_num(f[31]),
                    pct_change=_num(f[32]), volume=_num(f[36]), amount=_num(f[37]) * 10000,
                    turnover_rate=_num(f[38]) if _num(f[38]) else None,
                    pe_ratio=_num(f[39]) if _num(f[39]) else None,
                    total_market_cap=_num(f[45]) if len(f) > 45 else None,
                    limit_up=_num(f[47]) if len(f) > 47 else None,
                    limit_down=_num(f[48]) if len(f) > 48 else None,
                    quote_time=f[30] if len(f) > 30 else "",
                ))
            except (IndexError, ValueError):
                continue
        return DataEnvelope(data=out, status=DataStatus.DELAYED, source="qt.gtimg.cn",
                            data_type=DataType.REAL_MARKET, license_note=LICENSE_NOTE,
                            public_display_allowed=True,
                            warnings=["交易所行情快照，非逐笔实时推送；以交易所最终数据为准"])

    # ---------- K 线 ----------
    PERIOD_PATH = {"day": "01", "week": "11", "month": "21"}

    def _kline(self, code: str, period: str) -> dict:
        key = f"kline:{code}:{period}"
        hit = _cache_get(key, 300.0)
        if hit:
            return dict(hit)  # type: ignore[arg-type]
        p = self.PERIOD_PATH.get(period)
        if not p:
            raise ValueError(f"不支持的周期: {period}")
        text = _http(f"{BASE_D}/v6/line/hs_{code}/{p}/last.js", timeout=self.timeout,
                     referer="http://d.10jqka.com.cn/")
        j = _jsonp(text)
        # 日K 的 last.js 仅含最近 140 根，合并年份文件补足 2024 年以来的真实历史
        blobs = [j.get("data", "")]
        if period == "day":
            year = datetime.now().year
            urls = [f"{BASE_D}/v6/line/hs_{code}/01/{y}.js" for y in (year - 2, year - 1, year)]
            from concurrent.futures import ThreadPoolExecutor
            def grab(u: str) -> str:
                try:
                    return _jsonp(_http(u, timeout=self.timeout,
                                        referer="http://d.10jqka.com.cn/", ttl=600.0)).get("data", "")
                except Exception:  # noqa: BLE001
                    return ""
            with ThreadPoolExecutor(max_workers=3) as ex:
                blobs.extend(ex.map(grab, urls))
        seen: set[str] = set()
        merged: list[str] = []
        for blob in blobs:
            for raw in blob.split(";"):
                if raw and raw[:8] not in seen:
                    seen.add(raw[:8]); merged.append(raw)
        merged.sort(key=lambda r: r[:8])
        rows = []
        for raw in merged:
            f = raw.split(",")
            # date,open,high,low,close,volume(股),amount(元),turnover(%),,,...
            if len(f) < 7 or not f[0]:
                continue
            try:
                rows.append({
                    "trade_date": f"{f[0][:4]}-{f[0][4:6]}-{f[0][6:8]}",
                    "open": _num(f[1]), "high": _num(f[2]), "low": _num(f[3]),
                    "close": _num(f[4]), "volume": _num(f[5]) / 100.0,
                    "amount": _num(f[6]), "turnover_rate": _num(f[7]) if len(f) > 7 else None,
                })
            except (ValueError, IndexError):
                continue
        out = {"code": code, "period": period, "name": j.get("name", ""),
               "total": int(_num(j.get("total"), len(rows))), "rows": rows,
               "source": "同花顺公开行情接口 d.10jqka.com.cn/v6/line"}
        _cache_set(key, out)
        return out

    def fetch_daily_bars(self, code: str, start: str, end: str,
                         adjust: str = "qfq") -> DataEnvelope:
        try:
            d = self._kline(code, "day")
        except (RuntimeError, ValueError) as e:
            return DataEnvelope.unavailable("d.10jqka.com.cn", str(e))
        rows = [r for r in d["rows"] if start <= r["trade_date"] <= end]
        bars = [DailyBar(code=code, trade_date=r["trade_date"], open=r["open"],
                         close=r["close"], high=r["high"], low=r["low"],
                         volume=r["volume"], amount=r["amount"], adjust=adjust)
                for r in rows]
        return DataEnvelope(data=bars, status=DataStatus.HISTORICAL, source=d["source"],
                            data_type=DataType.REAL_MARKET, license_note=LICENSE_NOTE,
                            public_display_allowed=True,
                            date_range={"start": rows[0]["trade_date"] if rows else "",
                                        "end": rows[-1]["trade_date"] if rows else ""},
                            warnings=["同花顺公开接口返回不复权行情；未做复权因子调整"])

    def kline(self, code: str, period: str = "day", limit: int = 300) -> dict:
        d = self._kline(code, period)
        rows = d["rows"][-limit:]
        return {"code": code, "period": period, "name": d["name"], "total": d["total"],
                "count": len(rows), "source": d["source"], "data_type": "real_market_quotes",
                "updated_at": _now(), "data": rows}

    # ---------- 分时 / 五日 ----------
    def minute(self, code: str) -> dict:
        text = _http(f"{BASE_D}/v6/time/hs_{code}/last.js", timeout=self.timeout)
        j = _jsonp(text)
        key = next((k for k in j if k.startswith("hs_")), None)
        if not key:
            raise RuntimeError("分时数据为空")
        d = j[key]
        pts = []
        for raw in d.get("data", "").split(";"):
            f = raw.split(",")
            # time, price, volume(累计?), avg_price, ...
            if len(f) < 3:
                continue
            pts.append({"time": f"{f[0][:2]}:{f[0][2:]}", "price": _num(f[1]),
                        "volume": _num(f[2]), "avg_price": _num(f[3]) if len(f) > 3 else None})
        return {"code": code, "name": d.get("name", ""), "date": d.get("date", ""),
                "prev_close": _num(d.get("pre")), "is_trading": bool(d.get("isTrading")),
                "count": len(pts), "data": pts, "source": "同花顺公开行情接口 d.10jqka.com.cn/v6/time",
                "data_type": "real_market_quotes", "updated_at": _now()}

    def five_day(self, code: str) -> dict:
        """五日图：用最近 5 个交易日真实分时不可用时的替代口径。

        同花顺公开接口的五日分时端点已下线（实测 404/502），因此使用
        **最近 5 个交易日真实日K** 构造收盘走势与成交量，并在返回中明确标注口径，
        不作为分钟级分时数据展示。
        """
        d = self._kline(code, "day")
        rows = d["rows"][-5:]
        return {"code": code, "name": d["name"], "count": len(rows), "data": rows,
                "chart_type": "daily_close_5d",
                "note": "同花顺五日分时端点不可用，改用最近 5 个交易日真实日K 收盘走势；非分钟分时",
                "source": d["source"], "data_type": "real_market_quotes", "updated_at": _now()}

    # ---------- 个股详情 ----------
    def stock_detail(self, code: str) -> dict:
        """realhead 全字段 + 腾讯报价互补；全部为真实行情字段。"""
        text = _http(f"{BASE_D}/v6/realhead/hs_{code}/last.js", timeout=self.timeout)
        j = _jsonp(text)
        it = j.get("items", {})
        g = lambda k, d=0.0: _num(it.get(k), d)  # noqa: E731
        env = self.fetch_quotes([code])
        q: Quote | None = (env.data or [None])[0]
        return {
            "code": it.get("5", code), "name": it.get("name") or (q.name if q else code),
            "price": g("10"), "prev_close": g("6"), "open": g("7"),
            "high": g("8"), "low": g("9"),
            "change": g("264648"), "pct_change": g("199112"),
            "volume": g("13") / 100.0,          # 股 -> 手
            "amount": g("19"),                  # 元
            "turnover_rate": g("1968584"),
            "amplitude": g("526792"), "avg_price": g("1378761"),
            "pe_ratio": g("134152"), "pb_ratio": g("3153"),
            "total_market_cap": g("3475914") / 1e8,   # 元 -> 亿元
            "limit_up": g("69"), "limit_down": g("70"),
            "volume_ratio": g("1771976"),
            "status": it.get("stockStatus", ""),
            "update_time": it.get("updateTime", ""),
            "quote": q.__dict__ if q else None,
            "source": "同花顺公开行情接口 /v6/realhead + 腾讯财经公开报价",
            "data_type": "real_market_quotes", "updated_at": _now(),
        }

    # ---------- 排行榜 ----------
    RANK_FIELDS = {"gainers": ("zdf", "desc"), "losers": ("zdf", "asc"), "amount": ("cje", "desc")}

    def rankings(self, kind: str = "gainers", limit: int = 10) -> dict:
        field, order = self.RANK_FIELDS.get(kind, self.RANK_FIELDS["gainers"])
        url = f"{BASE_Q}/index/index/board/all/field/{field}/order/{order}/page/1/ajax/1/"
        try:
            html = _http(url, timeout=self.timeout, referer="http://q.10jqka.com.cn/", ttl=240.0)
            out = []
            for c in _rows(html):
                # 序号,代码,名称,现价,涨跌幅,涨跌,涨速,换手,量比,振幅,成交额,...
                if len(c) < 11 or not re.fullmatch(r"\d{6}", c[1]):
                    continue
                out.append({"code": c[1], "name": c[2], "price": _num(c[3]),
                            "pct_change": _num(c[4]), "change": _num(c[5]),
                            "turnover_rate": _num(c[7]), "amplitude": _num(c[9]),
                            "amount_text": c[10]})
            if out:
                return {"kind": kind, "count": len(out), "data": out[:limit],
                        "source": "同花顺公开行情接口 q.10jqka.com.cn 行情排行",
                        "note": "全市场排行榜前 20 条（同花顺榜单第一页）",
                        "data_type": "real_market_quotes", "updated_at": _now()}
        except RuntimeError as e:
            log.warning("榜单接口降级 %s: %s", kind, e)
        return self._rank_from_universe(kind, limit)

    def _rank_from_universe(self, kind: str, limit: int) -> dict:
        """榜单接口被 WAF 拦截时的降级：用研究标的池真实报价排序，口径明确。"""
        env = self.fetch_quotes(list(UNIVERSE))
        qs = [q for q in (env.data or []) if q.pct_change is not None]
        key = (lambda q: q.amount or 0) if kind == "amount" else (lambda q: q.pct_change or 0)
        qs.sort(key=key, reverse=(kind != "losers"))
        out = [{"code": q.code, "name": q.name, "price": q.price,
                "pct_change": q.pct_change, "change": q.change,
                "turnover_rate": q.turnover_rate or 0,
                "amount_text": f"{(q.amount or 0) / 1e8:.2f}亿"} for q in qs[:limit]]
        return {"kind": kind, "count": len(out), "data": out, "fallback": True,
                "source": "腾讯财经公开报价（研究标的池真实行情）",
                "note": f"同花顺榜单接口暂不可用，按研究标的池 {len(qs)} 只真实行情排序；非全市场榜单",
                "data_type": "real_market_quotes", "updated_at": _now()}

    # ---------- 板块 ----------
    def sectors(self, kind: str = "industry", limit: int = 10) -> dict:
        seg = "thshy" if kind == "industry" else "gn"
        # 概念板块主页面内嵌 gnSection JSON，实测比 ajax 页稳定
        url = (f"{BASE_Q}/{seg}/index/field/199112/order/desc/page/1/ajax/1/"
               if kind == "industry" else f"{BASE_Q}/{seg}/")
        try:
            html = _http(url, timeout=self.timeout,
                         referer=f"http://q.10jqka.com.cn/{seg}/", ttl=240.0)
        except RuntimeError as e:
            log.warning("板块接口降级 %s: %s", kind, e)
            if kind == "industry":
                return self._sector_from_universe()
            return {"kind": kind, "count": 0, "data": [], "fallback": True,
                    "source": f"同花顺公开行情接口 q.10jqka.com.cn/{seg}",
                    "note": "板块榜单接口暂不可用，未提供推断数据",
                    "data_type": "real_market_quotes", "updated_at": _now()}
        out: list[dict] = []
        if kind == "industry":
            for c in _rows(html):
                # 序号,板块,涨跌幅,总成交量,总成交额,净流入,上涨家数,下跌家数,均价,领涨股,最新价,涨跌幅
                if len(c) < 12 or not c[1]:
                    continue
                out.append({"name": c[1], "pct_change": _num(c[2]),
                            "amount": _num(c[4]), "net_inflow": _num(c[5]),
                            "advancers": int(_num(c[6])), "decliners": int(_num(c[7])),
                            "leader": c[9], "leader_pct_change": _num(c[11])})
        else:
            m = re.search(r'id="gnSection" value=\'(.*?)\'', html, re.S)
            if m:
                try:
                    sec = json.loads(m.group(1))
                    for v in sec.values():
                        out.append({"name": v.get("platename", ""),
                                    "code": v.get("platecode", ""),
                                    "pct_change": _num(v.get("199112")),
                                    "net_inflow": _num(v.get("zjjlr")),
                                    "leader": "", "advancers": 0, "decliners": 0})
                except json.JSONDecodeError:
                    pass
        if not out and kind == "industry":
            return self._sector_from_universe(limit)
        out.sort(key=lambda x: x["pct_change"], reverse=True)
        return {"kind": kind, "count": len(out), "data": out[:limit],
                "source": f"同花顺公开行情接口 q.10jqka.com.cn/{seg} 板块榜单",
                "data_type": "real_market_quotes", "updated_at": _now()}

    def _sector_from_universe(self, limit: int = 10) -> dict:
        """板块榜单不可用时：按研究标的池行业分组聚合真实报价，口径明确。"""
        env = self.fetch_quotes(list(UNIVERSE))
        groups: dict[str, list[Quote]] = {}
        for q in env.data or []:
            ind = UNIVERSE.get(q.code, ("", ""))[1]
            if ind:
                groups.setdefault(ind, []).append(q)
        out = []
        for name, qs in groups.items():
            leader = max(qs, key=lambda q: q.pct_change or 0)
            out.append({"name": name,
                        "pct_change": round(sum(q.pct_change or 0 for q in qs) / len(qs), 3),
                        "amount": None, "net_inflow": None,
                        "advancers": sum(1 for q in qs if (q.pct_change or 0) > 0),
                        "decliners": sum(1 for q in qs if (q.pct_change or 0) < 0),
                        "leader": leader.name, "leader_pct_change": leader.pct_change})
        out.sort(key=lambda x: x["pct_change"], reverse=True)
        return {"kind": "industry", "count": len(out), "data": out[:limit], "fallback": True,
                "source": "腾讯财经公开报价（研究标的池行业等权聚合）",
                "note": "同花顺板块榜单接口暂不可用，按研究标的池真实报价的行业等权涨跌幅展示；非全市场板块指数",
                "data_type": "real_market_quotes", "updated_at": _now()}

    def market_breadth(self) -> dict:
        """涨跌家数：汇总同花顺行业板块榜单披露的成分股上涨/下跌家数。"""
        s = self.sectors("industry", limit=20)
        if s["data"] and not s.get("fallback"):
            adv = sum(x.get("advancers", 0) for x in s["data"])
            dec = sum(x.get("decliners", 0) for x in s["data"])
            return {"advancers": adv, "decliners": dec,
                    "unchanged": None, "sector_count": len(s["data"]),
                    "scope": f"同花顺行业板块榜单前 {len(s['data'])} 个板块的成分股统计（非全市场逐股汇总）",
                    "source": s["source"], "data_type": "real_market_quotes", "updated_at": _now()}
        env = self.fetch_quotes(list(UNIVERSE))
        qs = env.data or []
        adv = sum(1 for q in qs if (q.pct_change or 0) > 0)
        dec = sum(1 for q in qs if (q.pct_change or 0) < 0)
        return {"advancers": adv, "decliners": dec, "unchanged": len(qs) - adv - dec,
                "sector_count": 0, "fallback": True,
                "scope": f"研究标的池 {len(qs)} 只真实行情统计（非全市场逐股汇总）",
                "source": "腾讯财经公开报价", "data_type": "real_market_quotes",
                "updated_at": _now()}

    def market_status(self) -> dict:
        try:
            d = self.minute("600519")
            return {"date": d["date"], "is_trading": d["is_trading"],
                    "session": "0930-1130,1300-1500", "source": d["source"],
                    "updated_at": _now()}
        except Exception as e:  # noqa: BLE001
            return {"date": "", "is_trading": False, "session": "", "reason": str(e)[:120],
                    "source": "d.10jqka.com.cn", "updated_at": _now()}
