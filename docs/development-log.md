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
| Phase 12 | `726b579` | 完整文档、架构/API/部署/开发记录、5 张真实运行截图 | 公网 HTTPS 站点实测 |
| 第二阶段 | `ddf9bb5` | 浅色主题、三态响应式与穿模修复、四类可插拔 provider、公网/本地隔离、模拟 OHLCV 演示数据、文档与截图更新 | 后端 59 passed；前端 build + vitest 3 passed；Playwright 545/545 断言通过 |

## 真实测试结果（第二阶段最后一次全量）

```
后端: 59 passed, 4 warnings   （QUANTLAB_SYNC_ENABLED=0 python -m pytest -q）
前端: 3 passed (vitest)；vue-tsc --noEmit 与 vite build 通过
浏览器: 545 passed / 545，0 失败、0 console error、0 HTTP 5xx（Playwright + Chromium）
并发: 12 线程 × 120 次 /api/data/manifest 全部 200
```

浏览器测试覆盖 360×800 / 375×812 / 390×844 / 412×915 / 768×1024 / 1024×768 /
1440×900 及 720×360 手机横屏、844×390 平板横屏、360×800 竖屏复测；
每个视口逐页检查 8 个页面（hash 路由断言生效），并验证抽屉、折叠、表格、图表、
弹层、表单单列、数据标注与完整交互流程。详见 `docs/responsive-test.md` 与
`docs/responsive-test-results.json`。

第二阶段测试中发现并修复的真实 bug：

1. `/api/data/manifest` 偶发 500：DuckDB 单连接被线程池共享，读结果集串扰 →
   改为单实例 + 每线程 `cursor()` 独立连接 + 事务锁。
2. 绩效页与历史回测记录空白：`/api/backtest/list` 返回 `{"runs": [...]}`，前端未解包 →
   `api/client.ts` 统一解包为数组。
3. 第一轮浏览器测试用 `/path` 访问，因前端是 hash 路由实际全部停在首页 →
   改为 `/#/path` 并逐页断言路由生效，才真正覆盖所有页面。

## 第一版真实测试结果（历史）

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

## 第二阶段公网部署验证（2026-12-20）

重新发布后公网地址不变：`https://aeb70d2ce32eb7dc2.app.workbuddy.host/?sharecode=UTUOCS2AIK`（`verified=true`）。
逐项实测：首页与各 API 全 200；manifest 显示 `demo / simulated_ohlcv / is_simulated=true / seed=20261220`；
库内 12408 行日 K / 12 标的；公网回测 POST 成功；绩效指标、CSV 与 HTML 报告 200（HTML 报告已浅色化）。
公网 Playwright 桌面与手机验证：无横向溢出、无 console error，桌面侧栏不与主内容重叠，
手机端抽屉默认隐藏且点击导航自动关闭。截图见 `docs/screenshots/public-*.png`。

## 已知限制（如实记录）

- 同花顺公开榜单与腾讯 K 线接口偶发 401/501（WAF），靠有限退避重试、结果缓存与真实报价降级覆盖。
- DuckDB 单写进程约束：跨进程同时打开同一文件会触发文件锁冲突，部署只运行一个 worker。
- 数据源无授权或无覆盖的统计项在页面明确显示「不可用」，不推断、不伪造。
- skfolio 与原生 TA-Lib 在本环境的版本兼容问题见 README「依赖版本兼容性实测」。
- 线上使用同花顺公开行情接口 + 腾讯财经公开报价的真实行情；行情为交易所公开快照，存在延迟。
  同花顺五日分时端点已下线（实测 404/502），五日图改用真实日K收盘走势并标注口径。
- GSAS 开放基准数据集仅有致谢要求、无明确公开展示授权、目录实测 403、数据截止 2020.3，
  未用于线上（见 `data-sources.md`）。
- 线上/本地研究数据物理隔离，镜像不含未授权数据与任何凭据。

## 第三阶段：手机证券终端与同花顺公开真实行情

- 数据源改为 `ThsPublicProvider`：实测同花顺 `/v6/line`（日K/周K/月K/年份文件）、
  `/v6/time`（分时）、`/v6/realhead`（个股详情）、`q.10jqka.com.cn` 榜单与板块、
  腾讯 `qt.gtimg.cn` 批量报价，全部返回真实 A 股行情；线上默认且允许公开展示。
- 新增 `backend/app/api/mobile.py` 的 11 个接口与 `scripts/mobile_browser_test.py`；
  前端完全重写为 5 个底部导航的手机证券 APP 风格（白底浅灰分隔线、红涨绿跌、中文术语、
  紧凑高密度），电脑端居中显示手机布局。
- 个股详情用 ECharts 统一绘制分时/五日/日K/周K/月K、MA5/10/20/60、成交量、
  MACD/KDJ/RSI，支持触屏查看数据；复杂表格改为列表与可展开详情，原有量化功能全部保留。
- 可插拔架构与 fail-closed 授权校验保留；新增 `QUANTLAB_BOOTSTRAP_ENABLED` 开关，
  测试环境默认使用离线数据源避免外网依赖。
- 真实测试：后端 `64 passed, 1 skipped`（skip 为 WAF 偶发 501 的真实网络结果）；
  前端 `vue-tsc` / `vite build` / `vitest` 通过；
  Playwright + Chromium `198/198` 断言通过，0 失败、0 console error，
  覆盖 360×800 / 390×844 / 430×932 / 手机横屏 / 桌面居中布局与完整交互流程。
- 详见 `docs/mobile-test.md`、`docs/mobile-test-results.json` 与 `docs/screenshots/mobile-*.png`。

### 第三阶段公网发布修复与线上复验

- 首次重新发布后出现公网全路径 `404 page not found`：发布脚本在快速就绪探测失败时，
  把 `getPorts` 返回的 `8089`（沙箱 sync_server 端口）误判为应用真实监听端口，
  据此重写自启动并发布；uvicorn 绑定 8089 冲突退出，而 sync_server 的 `<500` 响应
  让 `verified=true` 误报成功，网关转发到 8089 导致 404。
- 修复：启动命令把端口固定为 `3000`（不再依赖 `$PORT` 展开），并设
  `QUANTLAB_BOOTSTRAP_ENABLED=0` 缩短启动时间，使首次就绪探测在 5s 内直接命中 3000，
  不进入误判分支。平台自启动日志确认 `Uvicorn running on http://0.0.0.0:3000`。
- 公网地址不变：`https://aeb70d2ce32eb7dc2.app.workbuddy.host/?sharecode=UTUOCS2AIK`。
  带 sharecode cookie 端到端复验：首页与 13 个接口全部 HTTP 200。
- `scripts/mobile_browser_test.py` 增加 `QUANTLAB_RSC_COOKIE` 注入，直接对线上地址跑完整
  Playwright 断言：`TOTAL=198 PASSED=198 FAILED=0 CONSOLE_ERRORS=0`，
  `docs/mobile-test-results.json` 的 `base` 记录为线上 HTTPS 地址；
  六张 `mobile-*.png` 截图均由线上真实行情重新生成。
