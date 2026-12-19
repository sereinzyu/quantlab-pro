# 开发记录

> 每阶段提交信息对应真实代码变更，不伪造提交日期、作者身份或开发历史。

| 阶段 | 提交 | 内容 | 验证 |
| --- | --- | --- | --- |
| Phase 01 | `0085a05` | 空仓库检查、项目结构、架构、依赖锁定、环境配置、基础 README | `test_project_structure.py` 4 项通过 |
| Phase 02 | `31408b0` | 数据源实测调研、统一适配层、腾讯真实行情、报价/日K、数据校验 | `test_providers.py` 11 项通过（含 2 项真实接口测试） |
| Phase 03 | `213ab8d` | DuckDB 表结构、事务/并发/备份、增量 upsert、APScheduler 定时与重试 | `test_storage_scheduler.py` 9 项通过 |
| Phase 04 | `45c1281` | FastAPI 单端口服务、行情/搜索/状态接口、参数校验、异常处理、限流、管理鉴权 | `test_api.py` 8 项通过 |
| Phase 05/06 | `33804e4` | Vue 3 + TS 工程、深色终端布局、9 页面、Lightweight Charts、ECharts、响应式 | `vue-tsc` + `vite build` 通过；vitest 3 项通过 |
| Phase 06 | `ca96b24` | 指标引擎（10 类指标与 K 线形态）、指标接口 | `test_indicators.py` 7 项通过 |
| Phase 07 | `3bb5b65` | 三种策略、A 股独立撮合引擎、VectorBT 参数敏感性 | `test_backtesting.py` 7 项通过 |
| Phase 08/09 | `1c4e32b` | QuantStats 绩效与报告、市场情绪口径分析 | `test_performance.py` 2 项 + `test_sentiment.py` 2 项通过 |
| 修复 | `11bb8c6` | DuckDB upsert 语法、静态目录路径、最小交易单位披露 | 全量测试通过 |
| Phase 10 | `19ace6d` | GitHub Actions CI、测试隔离 | 后端 `49 passed, 1 skipped` |
| Phase 11 | `45cb16b` | Dockerfile、Compose、开发启动脚本 | 本地单端口端到端验证 |
| Phase 12 | 本提交 | 完整文档、架构/API/部署/开发记录、5 张真实运行截图 | 公网 HTTPS 站点实测 |

## 真实测试结果（最后一次全量）

```
后端: 49 passed, 1 skipped, 4 warnings in 33.05s   （skip 为腾讯 WAF 偶发 501 的真实网络结果）
前端: 3 passed (vitest)；vue-tsc --noEmit 与 vite build 通过
```

## 公网部署验证（2026-12-20）

发布方式：WorkBuddy「发布为应用」单端口 Python 服务，HTTPS + sharecode 访问控制。
逐项实测：首页 200、四大指数 200、股票搜索 200、日K线 200（476 个交易日）、指标 200、
数据状态 200（3000 行日K / 6 标的 / 19 条报价）、策略回测 POST 成功（27 笔交易、
总收益 6.77%）、绩效指标与 CSV/HTML 报告 200、手机端 UA 200、刷新后 cookie 保持 API 200、
`/docs` 200。截图见 `docs/screenshots/`。

## 已知限制（如实记录）

- 腾讯行情 WAF 偶发 501，靠 tenacity 重试缓解；生产环境应改用已获授权的同花顺接口。
- DuckDB 单写进程约束：跨进程同时打开同一文件会触发文件锁冲突，部署只运行一个 worker。
- 数据源无授权或无覆盖的统计项在页面明确显示「不可用」，不推断、不伪造。
- skfolio 与原生 TA-Lib 在本环境的版本兼容问题见 README「依赖版本兼容性实测」。
