# QuantLab Pro · A 股量化研究平台

> 计算机科学与技术专业的个人研究及求职展示作品。仅用于 A 股历史数据研究、技术指标计算与策略回测模拟，
> **不涉及**加密货币、港股、美股、真实资金交易或券商实盘下单。

## 一眼看懂

- **后端**：Python 3.11 / FastAPI / Pydantic / DuckDB / APScheduler / Pandas / NumPy
- **前端**：Vue 3 / TypeScript / Vite / Pinia / Vue Router / Element Plus / **Lightweight Charts** / ECharts
- **量化研究**：VectorBT（向量化参数研究）、QuantStats（绩效）、TA-Lib 指标层（版本兼容说明见下）
- **部署**：单端口 Python 服务，Docker Compose 与 GitHub Actions CI
- **第二阶段**：专业浅色金融终端主题、三态响应式布局（桌面侧栏 / 平板折叠 / 手机抽屉）、
  四类可插拔数据源与公网/本地数据隔离、明确标注的模拟 OHLCV 演示数据集

## 快速开始

```bash
cp .env.example .env
python3 -m pip install -r backend/requirements.txt
cd frontend && npm install --registry=https://registry.npmjs.org && npm run build && cd ..
python3 scripts/run_dev.py       # 或 PYTHONPATH=backend python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
打开 `http://127.0.0.1:8000`（生产模式）或 `http://127.0.0.1:5173`（开发模式）。

## 已完成功能

1. 市场总览：四大指数快照（公网为模拟数据，明确标注）、指数成交额对比、**不可用指标明确披露**
2. 个股行情终端：代码/名称搜索、报价、日K线 + 成交量 + 均线叠加（Lightweight Charts）、缩放
3. 技术指标研究：MA/EMA/MACD/RSI/BOLL/KDJ/ATR/ADX/OBV/K线形态，参数配置与历史曲线
4. 策略研究中心：双均线交叉 / RSI / 布林带，参数、虚拟资金、佣金、印花税、滑点配置
5. 回测引擎：独立 A 股撮合（T+1、涨跌停、100 股、最低佣金、滑点、复权披露）、样本内外切分、无未来数据
6. 绩效分析：QuantStats + 自定义指标、资金曲线、月度收益热力图、交易明细、CSV / HTML 报告
7. 市场情绪：研究标的池涨跌分布、涨跌停计数，每项都有明确计算口径
8. 数据管理中心：数据源状态、覆盖范围、质量检查、最近同步、失败原因与重试记录
9. 系统管理：健康检查、版本、调度状态、日志、异常处理、限流、管理接口鉴权、API 文档

## 数据源与授权（重要）

**公网演示默认使用明确标注的模拟 OHLCV 数据集**（`DemoDataProvider`，固定随机种子、趋势、
波动率、成交量与多标的关联性），不是真实行情，不得用于投资依据。原因是没有找到具备明确
书面公开展示/再分发授权的免费 A 股行情源：腾讯公开行情、BaoStock、同花顺扶摇与
GSAS 开放基准数据集都未给出该授权，且 GSAS 数据目录在本环境实测 403、数据截止 2020.3。

四类可插拔 provider（详见 [docs/data-sources.md](docs/data-sources.md)）：

| Provider | 数据类型 | 公网可用 | 说明 |
| --- | --- | --- | --- |
| `DemoDataProvider` | `simulated_ohlcv` | 是（默认） | 固定种子模拟 OHLCV，允许公开展示但必须标注 |
| `AuthorizedMarketDataProvider` | `real_market_quotes` | 否 | 抽象基类，仅留给已获书面公开展示授权的数据源 |
| `HistoricalDatasetProvider` | `open_benchmark_dataset` | 否 | 导入本地开放基准数据集，需先确认授权并显式开启 |
| `LocalResearchProvider` | `local_research_snapshot` | 否 | 本地真实行情快照，仅本地研究，绝不进公网镜像 |

公网部署 `QUANTLAB_PUBLIC_DEPLOY=1` 时启动期 **fail-closed 校验**：只允许
`public_display_allowed=True` 的 provider 加载；本地研究数据使用独立的
`data/research-local.duckdb`（被 `.gitignore` 排除），公网镜像不含任何未授权数据或凭据。
每个页面顶部与页脚都标注**来源、数据类型、时间范围、更新时间**，所有响应带
`source / data_type / date_range / updated_at / public_display_allowed`。
无权限或额度时显示「不可用」，**绝不伪造真实市场统计**。

## 第二阶段：浅色主题与响应式

- **主题**：白卡片 / 浅灰页面 / 蓝色主色，A 股红涨绿跌；Lightweight Charts 与 ECharts
  的背景、坐标轴、网格线、提示框同步改为浅色；统一字体、间距、圆角、边框、按钮与表格样式。
- **响应式三态**：桌面（≥1024）固定侧栏；平板（768–1023）侧栏可折叠；手机（<768）
  侧栏改为 `fixed + transform` 抽屉，顶部汉堡菜单 + 遮罩，点击导航自动关闭。
  穿模根因是旧版手机侧栏仍参与 flex 布局且导航文字挤进窄栏；已用 `min-width:0`、
  `overflow-x:hidden` 与独立抽屉层级修复。
- 表格在 `.table-wrap` 内横向滚动，图表按容器宽度动态调整，表单手机端单列，弹层不超屏。
- 真实浏览器测试覆盖 360×800 / 375×812 / 390×844 / 412×915 / 768×1024 /
  1024×768 / 1440×900 及手机横竖屏，报告见 [docs/responsive-test.md](docs/responsive-test.md)。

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

- 公网演示**不提供真实 A 股行情**：未找到具备明确公开展示授权的免费数据源，全部行情为明确标注的模拟数据
- 分钟行情、全市场股票列表、行业板块与热力图、全市场涨跌家数、炸板率、连板梯队、官方交易日历
  （数据源无授权或无覆盖，页面明确显示不可用，不以模拟数据冒充全市场统计）
- 分红/除权、ST 与新股涨跌幅规则、集合竞价撮合的精确建模（在回测报告中披露）
- skfolio 组合风险模块、多策略组合对比（后续迭代）
- 公网部署的持久化磁盘与后台任务常驻能力由托管平台决定

## 测试

```bash
PYTHONPATH=backend python -m pytest backend/tests -c backend/pyproject.toml
cd frontend && npm test && npm run build
```
真实结果见 [docs/development-log.md](docs/development-log.md)。GitHub Actions CI 在 push 时自动执行后端与前端测试。
第二阶段另有 Playwright 真实浏览器响应式测试（7 个视口 + 横竖屏 + 交互流程 + 截图），
报告见 [docs/responsive-test.md](docs/responsive-test.md)，截图见 `docs/screenshots/`。

## 文档

[架构](docs/architecture.md) · [数据源](docs/data-sources.md) · [回测](docs/backtesting.md) ·
[部署](docs/deployment.md) · [API](docs/api.md) · [响应式测试](docs/responsive-test.md) ·
[开发记录](docs/development-log.md)

## 许可证

MIT，见 [LICENSE](LICENSE)。
