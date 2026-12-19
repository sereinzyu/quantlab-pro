# QuantLab Pro · A 股量化研究平台

> 计算机科学与技术专业的个人研究及求职展示作品。仅用于 A 股历史数据研究、技术指标计算与策略回测模拟，
> **不涉及**加密货币、港股、美股、真实资金交易或券商实盘下单。

## 一眼看懂

- **后端**：Python 3.11 / FastAPI / Pydantic / DuckDB / APScheduler / Pandas / NumPy
- **前端**：Vue 3 / TypeScript / Vite / Pinia / Vue Router / Element Plus / **Lightweight Charts** / ECharts
- **量化研究**：VectorBT（向量化参数研究）、QuantStats（绩效）、TA-Lib 指标层（版本兼容说明见下）
- **部署**：单端口 Python 服务，Docker Compose 与 GitHub Actions CI

## 快速开始

```bash
cp .env.example .env
python3 -m pip install -r backend/requirements.txt
cd frontend && npm install --registry=https://registry.npmjs.org && npm run build && cd ..
python3 scripts/run_dev.py       # 或 PYTHONPATH=backend python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
打开 `http://127.0.0.1:8000`（生产模式）或 `http://127.0.0.1:5173`（开发模式）。

## 已完成功能

1. 市场总览：四大指数真实快照、指数成交额对比、**不可用指标明确披露**
2. 个股行情终端：代码/名称搜索、报价、日K线 + 成交量 + 均线叠加（Lightweight Charts）、缩放
3. 技术指标研究：MA/EMA/MACD/RSI/BOLL/KDJ/ATR/ADX/OBV/K线形态，参数配置与历史曲线
4. 策略研究中心：双均线交叉 / RSI / 布林带，参数、虚拟资金、佣金、印花税、滑点配置
5. 回测引擎：独立 A 股撮合（T+1、涨跌停、100 股、最低佣金、滑点、复权披露）、样本内外切分、无未来数据
6. 绩效分析：QuantStats + 自定义指标、资金曲线、月度收益热力图、交易明细、CSV / HTML 报告
7. 市场情绪：研究标的池涨跌分布、涨跌停计数，每项都有明确计算口径
8. 数据管理中心：数据源状态、覆盖范围、质量检查、最近同步、失败原因与重试记录
9. 系统管理：健康检查、版本、调度状态、日志、异常处理、限流、管理接口鉴权、API 文档

## 数据源与授权（重要）

默认 provider 为**腾讯公开行情接口**（本环境唯一实测可取真实 A 股数据的来源）。
同花顺官方接口需授权与 API Key；BaoStock 在本环境被拒（黑名单用户）；AKShare 常用上游不可达。
**未取得书面再分发/公开展示授权**，网站每个页面标注来源、更新时间与状态，不提供批量行情下载。
无权限或额度时显示「不可用」，**绝不伪造数据**。详见 [docs/data-sources.md](docs/data-sources.md)。

## 第三方组件与许可证

| 组件 | 用途 | 许可证 |
| --- | --- | --- |
| Lightweight Charts | K线/成交量/指标/信号 | Apache 2.0，Copyright (c) TradingView, Inc. |
| APScheduler | 定时任务 | MIT |
| DuckDB | 嵌入式存储 | MIT |
| QuantStats | 绩效分析 | Apache 2.0 |
| VectorBT | 向量化参数研究 | Apache 2.0 附加 Commons Clause 条件 |
| TA-Lib | 指标口径参考 | BSD 3-Clause（底层 C 库） |
| skfolio | 组合风险研究（**本版未接入**） | BSD 3-Clause |

完整归属说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。Freqtrade / Cryptofeed 面向加密货币，不采用。

### 依赖版本兼容性实测

- Python 3.11.1 / NumPy 2.3.5 / pandas 2.3.3 / plotly 5.24.1（VectorBT 0.28.4 不兼容 plotly 7）
- TA-Lib C 0.4.0 编译成功，但 `ta-lib-python 0.6.4` 需要 C 0.6.x（运行期 `undefined symbol:
  TA_AVGDEV_Lookback`），0.4.32 在 NumPy 2 下无法编译。第一版指标层因此采用与 TA-Lib 口径一致的
  NumPy/Pandas 实现，接口保持一致，设置 `QUANTLAB_USE_TALIB=1` 可在匹配环境中切换原生 TA-Lib。
- skfolio 0.8.1 在本环境导入失败（`TypeError: unsupported operand type(s) for |`），按要求不影响第一版稳定性，未接入。

## 未完成 / 受限功能

- 分钟行情、全市场股票列表、行业板块与热力图、全市场涨跌家数、炸板率、连板梯队、官方交易日历
  （数据源无授权或无覆盖，页面明确显示不可用）
- 分红/除权、ST 与新股涨跌幅规则、集合竞价撮合的精确建模（在回测报告中披露）
- skfolio 组合风险模块、多策略组合对比（后续迭代）
- 公网部署的持久化磁盘与后台任务常驻能力由托管平台决定

## 测试

```bash
PYTHONPATH=backend python -m pytest backend/tests -c backend/pyproject.toml
cd frontend && npm test && npm run build
```
真实结果见 [docs/development-log.md](docs/development-log.md)。GitHub Actions CI 在 push 时自动执行后端与前端测试。

## 文档

[架构](docs/architecture.md) · [数据源](docs/data-sources.md) · [回测](docs/backtesting.md) ·
[部署](docs/deployment.md) · [API](docs/api.md) · [开发记录](docs/development-log.md)

## 许可证

MIT，见 [LICENSE](LICENSE)。
