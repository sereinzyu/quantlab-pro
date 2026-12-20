"""HistoricalDatasetProvider：GSAS 中国股市开放基准历史数据集加载器（本地研究用）。

核查记录（2026-12-20，逐项实测）：
  1. 数据使用条件：官方页面原文 "Researchers are welcome to download and utilize the
     data as described in the following table. Please acknowledge the data source and
     GSAS' publications as appropriate." 仅要求致谢数据来源与 GSAS 出版物。
  2. 公开展示权限：页面未给出任何许可证（如 CC BY）、再分发或公开展示条款，
     "download and utilize" 面向研究者本人；无法确认可在公网演示站公开展示原始数据
     → 按项目规则 public_display_allowed=False，不自动发布。
  3. 覆盖范围：DailyBar 全历史 1991.2–2020.3（季度更新），涵盖中国交易所全部 A 股、
     B 股与基金；字段 Date, Open, High, Low, Close, Volume, Amount（CSV）。
     1min-Bar 2010–2019；另有 Dividend / Trading Halt / Level-2 订单与成交数据。
  4. 实际可下载性：本环境实测 https://www.gsas.edu.hk/wp-content/uploads/bigfile/DailyBar/
     与 /bigfile/ 均返回 HTTP 403（Tengine WAF），换 UA、Referer、HTTP/HTTPS 均 403；
     官方说明页可访问但数据目录不可下载，无法在本环境完成下载与完整性核验。
  5. 时效性：日K 截止 2020.3，无法覆盖 2023–2026 的演示交互需求。

结论：实现为可插拔的本地加载器，读取研究者自行合法取得并放置在
QUANTLAB_DATASET_DIR/gsas_dailybar/ 下的 CSV；不自动下载、不自动发布、
不把未核验数据混入公网演示数据库。
"""
from __future__ import annotations
import csv
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import settings
from app.core.models import DailyBar, DataEnvelope, DataStatus, DataType, ProviderHealth, Quote
from app.providers.base import MarketDataProvider, ProviderRole
from app.providers.validation import exchange_of, normalize_code

DATASET_URL = "https://www.gsas.edu.hk/china-stock-market-open-benchmark-datasets/"
LICENSE_NOTE = (
    "GSAS FinTech Lab 中国股市开放基准数据集；官方仅要求 'acknowledge the data source and "
    "GSAS’ publications as appropriate'，未提供明确许可证或公开展示/再分发授权；"
    "仅用于本地研究，禁止自动发布到公网演示。"
)
VERIFICATION = {
    "source_url": DATASET_URL,
    "usage_conditions": "Researchers are welcome to download and utilize the data；需致谢数据来源与 GSAS 出版物",
    "public_display_permission": "无法确认：页面无许可证、无再分发/公开展示条款",
    "coverage": "DailyBar 1991.2–2020.3 全历史（A股/B股/基金），季度更新；1min-Bar 2010–2019",
    "fields": ["Date", "Open", "High", "Low", "Close", "Volume", "Amount"],
    "download_check": "HTTP 403（Tengine WAF），官方说明页可访问但数据目录在本环境不可下载",
    "checked_at": "2026-12-20",
    "decision": "不得自动发布到公网；公网演示改用明确标注的模拟 OHLCV 数据集",
}


class HistoricalDatasetProvider(MarketDataProvider):
    """本地开放基准数据集加载器（不自动下载、不自动发布）。"""

    name = "gsas_open_benchmark"
    role = ProviderRole.HISTORICAL_DATASET
    data_type = DataType.OPEN_BENCHMARK
    public_display_allowed = False
    license_note = LICENSE_NOTE
    date_range = ("1991-02-01", "2020-03-31")
    capabilities = {"daily_bars": False, "stock_quotes": False, "minute_bars": False,
                    "public_display": False, "auto_download": False}

    def __init__(self, dataset_dir: str | Path | None = None):
        self.dir = Path(dataset_dir) if dataset_dir else settings.dataset_path / "gsas_dailybar"

    def _files(self) -> list[Path]:
        if not self.dir.is_dir():
            return []
        return sorted(p for p in self.dir.glob("*.csv") if p.is_file())

    def _code_of(self, path: Path) -> str | None:
        stem = path.stem.replace("sh", "").replace("sz", "").replace(".", "")
        digits = "".join(ch for ch in stem if ch.isdigit())
        if len(digits) < 6:
            return None
        c = digits[-6:]
        try:
            return normalize_code(c)
        except ValueError:
            return None

    def _read(self, path: Path) -> list[DailyBar]:
        code = self._code_of(path)
        if not code:
            return []
        out: list[DailyBar] = []
        with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    d = (row.get("Date") or row.get("date") or "").strip()
                    if not d:
                        continue
                    d = d.replace("/", "-")
                    if len(d) == 8 and "-" not in d:
                        d = f"{d[:4]}-{d[4:6]}-{d[6:]}"
                    datetime.strptime(d, "%Y-%m-%d")
                    o, h, l, c = (float(row[k]) for k in ("Open", "High", "Low", "Close"))
                    v = float(row.get("Volume") or 0)
                    amt = float(row.get("Amount") or 0) or None
                    if min(o, h, l, c) <= 0 or h < max(o, c) or l > min(o, c) or v < 0:
                        continue
                    out.append(DailyBar(code=code, trade_date=d, open=o, high=h, low=l,
                                        close=c, volume=v, amount=amt, adjust="none"))
                except (ValueError, TypeError, KeyError):
                    continue
        return sorted(out, key=lambda b: b.trade_date)

    def health(self) -> ProviderHealth:
        files = self._files()
        return ProviderHealth(self.name, bool(files),
                              f"本地 CSV {len(files)} 个（{self.dir}）；" if files
                              else "未放置本地 CSV；且官方数据目录在本环境返回 403，未自动下载")

    def universe(self) -> dict[str, str]:
        return {c: f"{c}（GSAS 基准数据集）" for c in
                (self._code_of(p) for p in self._files()) if c}

    def describe(self) -> dict:
        return {**super().describe(), "verification": VERIFICATION,
                "local_csv_count": len(self._files()),
                "dataset_dir": str(self.dir)}

    def manifest(self) -> dict:
        m = super().manifest()
        m.update({"verification": VERIFICATION, "local_csv_count": len(self._files()),
                  "updated_at": VERIFICATION["checked_at"], "is_simulated": False})
        return m

    def _env(self, data, note: str) -> DataEnvelope:
        return DataEnvelope(data=data, status=DataStatus.HISTORICAL,
                            source=f"GSAS 开放基准数据集（本地 CSV，{note}）",
                            warnings=[LICENSE_NOTE, "仅本地研究，不得发布到公网演示", note],
                            license_note=LICENSE_NOTE, data_type=DataType.OPEN_BENCHMARK,
                            date_range={"start": self.date_range[0], "end": self.date_range[1]},
                            public_display_allowed=False,
                            updated_at=datetime.now(timezone.utc).isoformat())

    def fetch_daily_bars(self, code: str, start: str, end: str,
                         adjust: str = "qfq") -> DataEnvelope:
        try:
            c = normalize_code(code)
        except ValueError as e:
            return DataEnvelope.unavailable(self.name, str(e))
        match = next((p for p in self._files() if self._code_of(p) == c), None)
        if not match:
            return DataEnvelope.unavailable(
                self.name, f"本地未放置 {c} 的 GSAS CSV；官方目录实测 403，未自动下载，也未自动发布公网")
        bars = [b for b in self._read(match) if start <= b.trade_date <= end]
        if not bars:
            return DataEnvelope.unavailable(self.name, f"本地 CSV 在 {start}~{end} 内无数据")
        return self._env([DailyBar(**{**b.__dict__, "adjust": adjust}) for b in bars],
                         f"文件 {match.name}")

    def fetch_quotes(self, codes: list[str]) -> DataEnvelope:
        quotes: list[Quote] = []
        for raw in codes:
            try:
                c = normalize_code(raw)
            except ValueError as e:
                return DataEnvelope.unavailable(self.name, str(e))
            env = self.fetch_daily_bars(c, self.date_range[0], self.date_range[1])
            bars = env.data or []
            if len(bars) < 2:
                continue
            last, prev = bars[-1], bars[-2]
            quotes.append(Quote(code=c, exchange=exchange_of(c), name=c,
                                price=last.close, prev_close=prev.close, open=last.open,
                                high=last.high, low=last.low,
                                change=round(last.close - prev.close, 3),
                                pct_change=round((last.close / prev.close - 1) * 100, 3),
                                volume=last.volume, amount=last.amount or 0.0,
                                quote_time=f"{last.trade_date}（历史数据集末日快照）"))
        if not quotes:
            return DataEnvelope.unavailable(self.name, "本地数据集无可用末日快照")
        return self._env(quotes, "由本地 CSV 末两根日K派生，非实时行情")
