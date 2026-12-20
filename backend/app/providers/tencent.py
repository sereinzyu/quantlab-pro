"""腾讯公开行情接口适配器。

实测可用端点（2026-12-20）：
  https://qt.gtimg.cn/q=<sh600519,...>                     GBK 文本报价快照
  https://web.ifzq.gtimg.cn/appstock/app/fqkline/get       JSON 前复权日 K

授权状态：公开网页接口，未取得书面再分发/公开展示授权。仅用于个人研究与求职展示，
不提供批量行情下载接口。详见 docs/data-sources.md。
"""
from __future__ import annotations
import json
from datetime import datetime, timezone

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.core.models import (DailyBar, DataEnvelope, DataStatus, DataType, ProviderHealth, Quote)
from app.providers.base import MarketDataProvider, ProviderRole
from app.providers.validation import (exchange_of, market_code, normalize_code,
                                      validate_bars, validate_quote)

QUOTE_URL = "https://qt.gtimg.cn/q="
KLINE_URL = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get"

#: 研究标的池（非全市场股票列表；公开接口不提供全量清单）
RESEARCH_UNIVERSE = {
    "000001": "上证指数", "399001": "深证成指", "399006": "创业板指", "000688": "科创50",
    "600519": "贵州茅台", "000858": "五粮液", "601318": "中国平安", "600036": "招商银行",
    "000001sz": "平安银行", "300750": "宁德时代", "002594": "比亚迪", "601899": "紫金矿业",
    "600030": "中信证券", "000333": "美的集团", "601012": "隆基绿能", "688981": "中芯国际",
    "600276": "恒瑞医药", "002415": "海康威视", "600887": "伊利股份", "601888": "中国中免",
}
INDEX_CODES = ["000001", "399001", "399006", "000688"]
LICENSE_NOTE = ("腾讯公开行情接口；未取得书面再分发/公开展示授权，仅用于个人研究与作品集展示；"
                "页面必须标注来源与更新时间。")


def _f(v: str) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


class TencentProvider(MarketDataProvider):
    name = "tencent"
    role = ProviderRole.LOCAL_RESEARCH
    data_type = DataType.LOCAL_RESEARCH_SNAPSHOT
    public_display_allowed = False
    license_note = LICENSE_NOTE
    capabilities = {
        "index_quotes": True, "stock_quotes": True, "daily_bars": True,
        "minute_bars": False, "full_stock_list": False, "industry_board": False,
        "limit_up_down_stats": False, "market_breadth": False, "trading_calendar": False,
        "amount": True, "pct_change": True, "limit_price": True,
    }

    def __init__(self, timeout: float = 10.0):
        self.timeout = timeout

    def universe(self) -> dict[str, str]:
        return {c: n for c, n in RESEARCH_UNIVERSE.items() if len(c) == 6}

    def index_codes(self) -> list[str]:
        return list(INDEX_CODES)

    @retry(stop=stop_after_attempt(6), wait=wait_exponential(multiplier=0.5, max=2),
           retry=retry_if_exception_type(httpx.HTTPError), reraise=True)
    def _get(self, url: str, params: dict | None = None) -> httpx.Response:
        r = httpx.get(url, params=params, timeout=self.timeout,
                      headers={"User-Agent": "QuantLab-Pro/0.1 (personal research)"})
        r.raise_for_status()
        return r

    def health(self) -> ProviderHealth:
        try:
            r = self._get(QUOTE_URL + "sh000001")
            ok = "v_sh000001" in r.content.decode("gbk", errors="replace")
            return ProviderHealth(self.name, ok, "quote endpoint reachable" if ok else "unexpected payload")
        except Exception as e:  # noqa: BLE001
            return ProviderHealth(self.name, False, f"{type(e).__name__}: {e}")

    def _parse_quotes(self, text: str) -> tuple[list[Quote], list[str]]:
        quotes: list[Quote] = []
        issues: list[str] = []
        for chunk in text.strip().split(";"):
            chunk = chunk.strip()
            if not chunk or '="' not in chunk:
                continue
            raw = chunk.split('="', 1)[1].rstrip('"')
            p = raw.split("~")
            if len(p) < 38:
                issues.append(f"字段数不足: {len(p)}")
                continue
            code = p[2]
            try:
                code = normalize_code(code)
            except ValueError as e:
                issues.append(str(e))
                continue
            q = Quote(
                code=code, exchange=exchange_of(code), name=p[1].strip(),
                price=_f(p[3]) or 0.0, prev_close=_f(p[4]) or 0.0, open=_f(p[5]) or 0.0,
                high=_f(p[33]) or 0.0, low=_f(p[34]) or 0.0,
                change=_f(p[31]) or 0.0, pct_change=_f(p[32]) or 0.0,
                volume=_f(p[36]) or 0.0, amount=(_f(p[37]) or 0.0) * 10000.0,
                turnover_rate=_f(p[38]), pe_ratio=_f(p[39]),
                total_market_cap=_f(p[45]), limit_up=_f(p[47]), limit_down=_f(p[48]),
                quote_time=p[30],
            )
            errs = validate_quote(q)
            if errs:
                issues.extend(errs)
                continue
            quotes.append(q)
        return quotes, issues

    def fetch_quotes(self, codes: list[str]) -> DataEnvelope:
        try:
            mc = [market_code(c) for c in codes]
        except ValueError as e:
            return DataEnvelope.unavailable(self.name, str(e))
        try:
            r = self._get(QUOTE_URL + ",".join(mc))
            text = r.content.decode("gbk", errors="replace")
            quotes, issues = self._parse_quotes(text)
        except Exception as e:  # noqa: BLE001
            return DataEnvelope.unavailable(self.name, f"行情请求失败: {type(e).__name__}: {e}")
        if not quotes:
            return DataEnvelope.unavailable(self.name, "无有效报价数据" + (f"；{'; '.join(issues[:3])}" if issues else ""))
        # 公开快照存在延迟，统一标注 delayed，不声称实时
        return DataEnvelope(data=quotes, status=DataStatus.DELAYED, source="腾讯公开行情 qt.gtimg.cn",
                           warnings=issues, license_note=LICENSE_NOTE)

    def fetch_daily_bars(self, code: str, start: str, end: str, adjust: str = "qfq") -> DataEnvelope:
        try:
            c = normalize_code(code)
        except ValueError as e:
            return DataEnvelope.unavailable(self.name, str(e))
        param = f"{market_code(c)},day,{start},{end},500,{adjust}"
        try:
            # 腾讯 WAF 不接受被 URL 编码的逗号，必须传原始 query 串
            r = self._get(KLINE_URL + "?param=" + param)
            payload = json.loads(r.text)
        except Exception as e:  # noqa: BLE001
            return DataEnvelope.unavailable(self.name, f"日K请求失败: {type(e).__name__}: {e}")
        if payload.get("code") not in (0, "0"):
            return DataEnvelope.unavailable(self.name, f"接口返回错误: {payload.get('msg')}")
        node = (payload.get("data") or {}).get(market_code(c)) or {}
        rows = node.get(f"{adjust}day") or node.get("day") or []
        bars: list[DailyBar] = []
        issues: list[str] = []
        for row in rows:
            if len(row) < 6:
                issues.append("日K字段不足")
                continue
            bars.append(DailyBar(code=c, trade_date=row[0], open=_f(row[1]) or 0.0,
                                 close=_f(row[2]) or 0.0, high=_f(row[3]) or 0.0,
                                 low=_f(row[4]) or 0.0, volume=_f(row[5]) or 0.0,
                                 amount=(_f(row[6]) or 0.0) * 10000.0 if len(row) > 6 and _f(row[6]) else None,
                                 adjust=adjust))
        bars, vissues = validate_bars(bars)
        issues.extend(vissues)
        if not bars:
            return DataEnvelope.unavailable(self.name, "无有效日K数据" + (f"；{'; '.join(issues[:3])}" if issues else ""))
        return DataEnvelope(data=bars, status=DataStatus.HISTORICAL,
                            source="腾讯公开行情 web.ifzq.gtimg.cn（前复权日K）",
                            updated_at=datetime.now(timezone.utc).isoformat(),
                            warnings=issues, license_note=LICENSE_NOTE)
