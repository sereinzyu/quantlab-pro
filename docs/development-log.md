# 开发记录

| 阶段 | 内容 | 验证方式 |
| --- | --- | --- |
| Phase 01 | 仓库检查、项目结构、技术架构、依赖锁定、环境配置、基础 README | `test_project_structure.py` 4 项通过 |
| Phase 02 | 数据源调研、统一适配层、腾讯真实行情接入、股票/指数报价、历史日K、数据校验 | `test_providers.py` 11 项通过（含 2 项真实接口测试） |
| Phase 03 | DuckDB 表结构、事务/并发/备份、增量 upsert、APScheduler 定时任务与失败重试 | `test_storage_scheduler.py` 9 项通过 |
| Phase 04 | FastAPI 单端口服务、行情/搜索/状态接口、参数校验、异常处理、限流、管理接口鉴权 | `test_api.py` 8 项通过 |
| Phase 05/06 | Vue 3 + TypeScript 工程、深色金融终端布局、9 个页面、Lightweight Charts K线/成交量/均线、ECharts、响应式 | `vue-tsc` + `vite build` 通过；前端 vitest 3 项通过 |

> 每阶段提交信息对应真实代码变更，不伪造开发历史。
