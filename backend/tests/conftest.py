"""测试环境：默认使用离线数据源与关闭定时同步，保证回归测试不依赖外网。

线上环境默认 QUANTLAB_DATA_PROVIDER=ths_public（同花顺公开真实行情）；
第三阶段真实行情能力由 test_phase3_real_market.py 单独验证。
"""
import os

os.environ.setdefault("QUANTLAB_DATA_PROVIDER", "demo")
os.environ.setdefault("QUANTLAB_SYNC_ENABLED", "0")
