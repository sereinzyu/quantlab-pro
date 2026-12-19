"""情绪统计口径测试。"""
from __future__ import annotations
from app.core.models import DataEnvelope, DataStatus, Quote
from app.services import sentiment


def _q(code, pct, limit_up=None, limit_down=None):
    return Quote(code=code, exchange="sh", name="测试", price=10.0*pct/10 + 10,
                  prev_close=10.0, open=10.0, high=11.0, low=9.0, change=pct/10,
                  pct_change=pct, volume=1000, amount=1e8, limit_up=limit_up, limit_down=limit_down)


def test_sentiment_labelled_and_no_fake_full_market(monkeypatch):
    class P:
        def fetch_quotes(self, codes):
            return DataEnvelope(data=[_q("600519", 2.0), _q("000858", -3.0), _q("601318", 0.0)],
                                status=DataStatus.DELAYED, source="unit-test")
    monkeypatch.setattr(sentiment, "get_provider", lambda: P())
    d = sentiment.overview()
    assert d["ok"] and d["sample_size"] == 3
    assert d["metrics"]["上涨家数(池内)"] == 1 and d["metrics"]["下跌家数(池内)"] == 1
    assert "全市场涨跌家数" in d["unavailable"]
    assert "统计范围" in d["methodology"] and sum(x[1] for x in d["distribution"]) == 3


def test_sentiment_unavailable_on_provider_failure(monkeypatch):
    class P:
        def fetch_quotes(self, codes):
            return DataEnvelope.unavailable("unit-test", "模拟失败")
    monkeypatch.setattr(sentiment, "get_provider", lambda: P())
    d = sentiment.overview()
    assert not d["ok"] and d["metrics"] == {} and "模拟失败" in d["reason"]
