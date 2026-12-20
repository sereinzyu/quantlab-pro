# API 接口文档

FastAPI 自动生成：`/docs`（Swagger UI）、`/openapi.json`。

## 系统
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查（版本、数据库、时区） |
| GET | `/api/system/info` | 版本、调度状态、非敏感配置 |
| GET | `/api/system/providers` | 数据源适配层与能力声明 |
| GET | `/api/system/limits` | 限流与鉴权说明 |

## 行情（第三阶段新增）
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/market/indices` | 四大指数快照（delayed） |
| GET | `/api/market/overview` | 市场总览（指数 + 涨跌家数 + 行业板块） |
| GET | `/api/market/status` | 交易状态、日期与交易时段 |
| GET | `/api/market/breadth` | 涨跌家数与统计口径 |
| GET | `/api/market/rankings?kind=gainers\|losers\|amount` | 涨幅 / 跌幅 / 成交额排行 |
| GET | `/api/market/sectors?kind=industry\|concept` | 行业 / 概念板块 |
| GET | `/api/market/universe` | 研究标的池（39 只真实 A 股 + 4 指数） |
| GET | `/api/market/quotes?codes=` | 批量真实报价 |
| GET | `/api/stocks/search?q=` | 标的池搜索（代码/名称） |
| GET | `/api/stocks/{code}` | 个股报价 |
| GET | `/api/stocks/{code}/detail` | 个股详情全字段 |
| GET | `/api/stocks/{code}/minute` | 当日分时（268 点） |
| GET | `/api/stocks/{code}/five-day` | 近 5 交易日收盘走势（口径已标注） |
| GET | `/api/stocks/{code}/kline?period=day\|week\|month&limit=` | 真实 K 线 |
| GET | `/api/stocks/{code}/indicators?name=&period=&limit=` | 基于真实 K 线的指标序列 |
| GET | `/api/stocks/{code}/bars?start=&end=&adjust=` | 历史日K（读 DuckDB） |

## 指标 / 回测 / 绩效 / 情绪
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/indicators/list` | 支持的指标 |
| GET | `/api/indicators/series?code=&name=&period=` | 指标历史曲线（DuckDB 日K） |
| POST | `/api/backtest/run` | 运行历史回测（ma_cross / rsi / boll） |
| GET | `/api/backtest/list` | 回测结果列表 |
| GET | `/api/backtest/sensitivity` | VectorBT 参数敏感性 |
| GET | `/api/analytics/metrics/{run_id}` | QuantStats + 自定义绩效指标 |
| GET | `/api/analytics/report/{run_id}?format=csv\|html` | 报告导出 |
| GET | `/api/sentiment/overview` | 情绪指标与计算口径 |

## 数据与管理
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/data/status` | 数据源状态、覆盖范围、最近同步、失败原因 |
| GET | `/api/data/manifest` | 数据清单：当前 provider、授权/能力/覆盖、隔离规则、库内覆盖 |
| POST | `/api/admin/sync` | 触发日K同步，需 `X-Admin-Token`，匿名 403 |

所有响应带 `source / status / data_type / date_range / updated_at / license_note /
public_display_allowed`；线上 `data_type` 为 `real_market_quotes`，
`status` 取值 `realtime | delayed | historical | synthetic_demo | unavailable`。
接口不可用时返回明确的 `unavailable` 状态或降级为同样真实的标的池报价统计，
并带 `fallback` 与口径说明，不填充推断值。
