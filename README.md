# QuantLab Pro · A 股行情与量化研究

面向手机浏览器的证券行情与量化研究终端，参考东方财富、同花顺手机 APP 的视觉与操作逻辑。
白底浅灰分隔线、红涨绿跌、中文证券术语、紧凑信息密度，电脑浏览器访问时居中显示手机布局。

## 数据源

线上默认 `QUANTLAB_DATA_PROVIDER=ths_public`，使用**同花顺公开行情接口 + 腾讯财经公开报价**的真实 A 股行情：

| 数据 | 来源 |
| --- | --- |
| 实时报价 / 四大指数 | 腾讯财经公开报价 `qt.gtimg.cn` |
| 日K / 周K / 月K / 年份历史 | 同花顺 `d.10jqka.com.cn/v6/line` |
| 分时 / 个股详情字段 | 同花顺 `d.10jqka.com.cn/v6/time`、`/v6/realhead` |
| 涨幅 / 跌幅 / 成交额排行 | 同花顺 `q.10jqka.com.cn` 行情榜单 |
| 行业 / 概念板块、涨跌家数 | 同花顺板块榜单 |

行情为交易所公开快照，以交易所最终数据为准；回测与统计结果仅用于研究，不构成投资建议。
接口偶发 401/501 时做有限重试并降级为同样真实的标的池报价统计，不做数值推断。

## 功能

**五个底部导航**：行情｜自选｜市场｜研究｜我的

1. **行情**：股票搜索、交易状态、上证/深证/创业板/沪深300、市场涨跌家数、涨幅/跌幅/成交额排行、行业/概念板块、沪深行情列表（可排序、展开全部）
2. **个股详情**：最新价/涨跌额/涨跌幅、今开/昨收/最高/最低、成交量/成交额/换手率/振幅/市盈率/市净率/总市值/涨停跌停、分时图、五日图、日K/周K/月K、MA5/10/20/60、成交量、MACD/KDJ/RSI、触屏查看数据、添加自选
3. **自选**：本地自选股列表、真实报价、排序、编辑删除
4. **市场**：涨跌家数、市场情绪、板块排行、个股排行、数据中心、数据清单、技术指标清单（复杂表格改为可展开详情）
5. **研究**：策略研究（双均线 / RSI / 布林带）、参数设置、量化回测、收益曲线、最大回撤、夏普比率、交易明细、绩效报告、CSV/HTML 报告、历史回测记录、指标研究、参数敏感性
6. **我的**：品牌、数据源与授权说明、系统信息、快捷入口

## 技术栈

- 后端：Python 3.11 / FastAPI / Pydantic / DuckDB / APScheduler / Pandas / NumPy
- 前端：Vue 3 / TypeScript / Vite / Vue Router / Pinia / ECharts
- 量化：VectorBT（参数敏感性）、QuantStats（绩效）、与 TA-Lib 同口径的 NumPy 指标实现
- 部署：单端口 Python 服务（FastAPI 同时提供 API 与前端产物）、Docker Compose、GitHub Actions CI

## 快速开始

```bash
cp .env.example .env
python3 -m pip install -r backend/requirements.txt
cd frontend && npm install --registry=https://registry.npmjs.org && npm run build && cd ..
PYTHONPATH=backend QUANTLAB_DATA_PROVIDER=ths_public \
  python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
打开 `http://127.0.0.1:8000`。启动期会把研究标的池真实日K引导进 DuckDB（可设置
`QUANTLAB_BOOTSTRAP_ENABLED=0` 跳过），`QUANTLAB_SYNC_ENABLED=1` 时收盘后定时同步。

## 可插拔数据源架构

`backend/app/providers/` 统一继承 `MarketDataProvider`，由 `registry.py` 按
`QUANTLAB_DATA_PROVIDER` 选择并做启动期授权校验（fail-closed）：

| Provider | 角色 | 说明 |
| --- | --- | --- |
| `ThsPublicProvider` | `authorized_market_data` | **线上默认**，同花顺 + 腾讯公开真实行情，允许公开展示 |
| `DemoDataProvider` | `demo` | 离线数据集，供单元测试使用 |
| `AuthorizedMarketDataProvider` | `authorized_market_data` | 授权数据源基类（本地保留） |
| `HistoricalDatasetProvider` | `historical_dataset` | 开放基准数据集本地加载器 |
| `LocalResearchProvider` | `local_research` | 本地研究数据，不进线上镜像 |

所有响应带 `source / data_type / date_range / updated_at / public_display_allowed`；
`GET /api/data/manifest` 返回完整数据清单。详见 [docs/data-sources.md](docs/data-sources.md)。

## 测试

```bash
PYTHONPATH=backend python -m pytest backend/tests -c backend/pyproject.toml
cd frontend && npm test && npm run build
python3 scripts/mobile_browser_test.py     # Playwright 真实浏览器测试（需先启动服务）
```
浏览器测试覆盖 360×800 / 390×844 / 430×932 三个重点视口、手机横屏与桌面居中布局，
逐页检查横向溢出、导航遮挡、图表自适应、表单单列、红涨绿跌与完整交互流程，
结果见 [docs/mobile-test.md](docs/mobile-test.md)，截图见 `docs/screenshots/`。

## 文档

[架构](docs/architecture.md) · [数据源](docs/data-sources.md) · [回测](docs/backtesting.md) ·
[部署](docs/deployment.md) · [API](docs/api.md) · [手机端测试](docs/mobile-test.md) ·
[响应式测试](docs/responsive-test.md) · [开发记录](docs/development-log.md)

## 第三方组件

ECharts（Apache 2.0）、APScheduler（MIT）、DuckDB（MIT）、QuantStats（Apache 2.0）、
VectorBT（Apache 2.0 + Commons Clause）、TA-Lib（BSD 3-Clause，指标口径参考）。
完整归属见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 许可证

MIT，见 [LICENSE](LICENSE)。
