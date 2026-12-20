# API 接口文档

FastAPI 自动生成：`/docs`（Swagger UI）、`/openapi.json`。

## 系统
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/health` | 健康检查（版本、数据库、时区） |
| GET | `/api/system/info` | 版本、调度状态、非敏感配置 |
| GET | `/api/system/providers` | 数据源适配层与能力声明 |
| GET | `/api/system/limits` | 限流与鉴权说明 |

## 行情
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/market/indices` | 四大指数快照（delayed） |
| GET | `/api/market/overview` | 市场总览 + 明确不可用的统计项 |
| GET | `/api/stocks/search?q=` | 研究标的池搜索（代码/名称） |
| GET | `/api/stocks/{code}` | 个股报价 |
| GET | `/api/stocks/{code}/bars?start=&end=&adjust=` | 历史日K（读 DuckDB）；`refresh=true` 需管理令牌 |

## 指标 / 回测 / 绩效 / 情绪
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/indicators/list` | 支持的指标 |
| GET | `/api/indicators/series?code=&name=&period=` | 指标历史曲线 |
| POST | `/api/backtest/run` | 运行历史回测（ma_cross / rsi / boll） |
| GET | `/api/backtest/list` | 回测结果列表 |
| GET | `/api/backtest/sensitivity` | VectorBT 参数敏感性（向量化研究） |
| GET | `/api/analytics/metrics/{run_id}` | QuantStats + 自定义绩效指标 |
| GET | `/api/analytics/report/{run_id}?format=csv|html` | 报告导出 |
| GET | `/api/sentiment/overview` | 情绪指标 + 口径 + 不可用项 |

## 数据与管理
| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/data/status` | 数据源状态、覆盖范围、最近同步、失败原因 |
| GET | `/api/data/manifest` | 数据清单（第二阶段）：当前 provider、全部 provider 的授权/能力/覆盖、公网隔离规则、库内实际覆盖 |
| POST | `/api/admin/sync` | 触发日K同步，需 `X-Admin-Token`，匿名 403 |

所有响应都带 `source / updated_at / status`；`status` 取值
`realtime | delayed | historical | synthetic_demo | simulated_ohlcv | open_benchmark_dataset | local_research_snapshot | unavailable`。

第二阶段新增字段：`data_type`（数据类型）、`date_range`（时间范围）、
`public_display_allowed`（是否允许公开展示）、`license_note`（授权说明）、
`is_simulated`（是否模拟数据）、`seed` / `capabilities` / `isolation`（`/api/data/manifest`）。
公网演示模式下这些字段固定标注为 `simulated_ohlcv`，不返回真实行情。
