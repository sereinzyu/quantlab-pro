# 部署与维护

## 部署方式

应用是**单端口 HTTP 服务**：FastAPI 同时提供 `/api/*` 与前端静态产物，监听 `PORT` 并绑定 `0.0.0.0`。

1. **容器化**：`docker compose up -d --build`，`quantlab-data` 卷持久化 DuckDB。
2. **直接运行**：
   ```bash
   python -m pip install -r backend/requirements.txt
   cd frontend && npm ci && npm run build && cd ..
   PYTHONPATH=backend python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
3. **WorkBuddy「发布为应用」**（本项目实际公网部署方式）：单端口 Python 服务，HTTPS 域名，
   目录内 `frontend/dist` 与 `data/*.duckdb` 随应用一起发布。

## 部署前检查（实测）

| 项目 | 结果 |
| --- | --- |
| 云端访问行情数据源 | 腾讯公开行情端点在本沙箱可达（偶发 WAF 501，靠重试缓解） |
| 持久化磁盘 | DuckDB 为嵌入式文件；容器方案用命名卷；单端口发布方案依赖平台目录状态，重启后需复检 |
| 后台定时任务 | APScheduler 进程内运行（Asia/Shanghai 收盘后），需服务常驻 |
| HTTPS | 由发布平台提供 |
| 休眠限制 / 免费额度 | 由发布平台决定，未购买任何付费资源 |
| 公开展示行情数据 | 未取得书面再分发授权；公网演示改用明确标注的模拟 OHLCV，详见 `data-sources.md` |
| 公网/本地数据隔离 | `QUANTLAB_PUBLIC_DEPLOY=1` 启动期 fail-closed 校验，仅加载 `public_display_allowed=True` 的 provider |

## 环境变量

见 `.env.example`；密钥只从服务端环境变量读取，绝不写入代码、前端、日志或 Git 历史。
`QUANTLAB_ADMIN_TOKEN` 为空时管理接口一律 403（fail-closed）。

## 维护

- 数据备份：`app.database.connection.backup(dir)` 导出 Parquet；`snapshot_file_backup()` 做文件级快照。
- 同步日志：`sync_log` 表记录任务、状态、行数、重试次数与失败原因；页面「数据管理中心」可查看。
- 限流：slowapi 默认 60 次/分钟/IP。
- DuckDB 单写进程：只运行一个 worker；跨进程同时打开同一文件会触发文件锁冲突（设计约束，已披露）。


## 公网部署实测（2026-12-20）

按 WorkBuddy「发布为应用」发布单端口 Python 服务，HTTPS 访问并启用 sharecode 访问控制。
首次访问链接后平台下发 `__wb_rsc` cookie，同源 API 请求自动携带，刷新页面不报错。

实测清单（全部为真实 HTTP 结果）：

| 检查项 | 结果 |
| --- | --- |
| 首页 / 手机端 UA / 刷新 | HTTP 200 |
| 股票搜索、日K线、指标曲线、市场情绪、数据状态、API 文档 | HTTP 200 |
| 策略回测运行 | 成功，27 笔交易，总收益 6.77%，夏普 0.2983 |
| 绩效指标 / CSV 报告 / HTML 报告 | HTTP 200 |
| 数据来源标识 | 页面与页脚标注腾讯公开行情、更新时间与「延迟行情」 |
| 数据库重启后状态 | 发布后 `coverage` 仍为 3000 行日K / 6 标的 / 19 条报价，符合设计 |
| K线图 | Chromium 真实渲染，476 个交易日，含成交量与均线，无空白/报错 |

未购买任何付费服务，未开通付费资源。持久化与后台任务常驻能力取决于托管平台，已在部署前检查中披露。

## 第二阶段部署模式（公网 / 本地隔离）

公网演示启动命令（本阶段实际使用）：

```bash
PYTHONPATH=backend \
QUANTLAB_PUBLIC_DEPLOY=1 \
QUANTLAB_DATA_PROVIDER=demo \
QUANTLAB_SYNC_ENABLED=1 \
python -m uvicorn app.main:app --host 0.0.0.0 --port 3000
```

| 变量 | 作用 |
| --- | --- |
| `QUANTLAB_PUBLIC_DEPLOY` | 开启公网演示模式：启动期 fail-closed 校验，拒绝未获公开展示授权的 provider |
| `QUANTLAB_DATA_PROVIDER` | `demo`（公网唯一默认）/ `local_research`（仅本地）/ `historical_dataset`（需授权开关） |
| `QUANTLAB_DEMO_SEED` | 模拟数据随机种子，默认 `20261220`，保证可复现 |
| `QUANTLAB_ALLOW_LOCAL_RESEARCH` | 默认关闭；开启后才允许本地研究数据集/快照加载，公网模式无效 |
| `QUANTLAB_SYNC_ENABLED` | 定时同步开关；demo 模式启动期用固定种子数据做 bootstrap |

数据库：`data/demo-public.duckdb` 只含模拟数据；`data/research-local.duckdb` 为本地研究真实行情，
被 `.gitignore` 排除，不随公网镜像发布。公网部署不设置任何第三方接口密钥或管理令牌。

### 第二阶段实测（2026-12-20）

- 启动期 bootstrap：12 标的 / 12408 行日 K / 12 条报价，`simulated_ohlcv`、`public_display_allowed=true`。
- `GET /api/data/manifest` 返回 provider 清单、授权状态、覆盖范围与隔离规则。
- 并发压测：12 线程 × 120 次 `/api/data/manifest` 全部 200（修复了 DuckDB 单连接跨线程串扰导致的偶发 500，
  改为「单数据库实例 + 线程局部连接 + 事务锁」，见 `backend/app/database/connection.py`）。
- 后端 `pytest` 全量通过；前端 `vue-tsc` / `vite build` / `vitest` 通过。
- Playwright 真实浏览器测试覆盖 7 个要求视口 + 手机横竖屏 + 交互流程，报告见 `responsive-test.md`。
- 凭据检查：仓库、`.env.example`、Docker/Compose、CI 与部署环境均无明文令牌；
  `.token` / `askpass.sh` 仅存在于沙箱外的工作目录，不在仓库内。

### 公网 HTTPS 复验（重新部署后）

发布地址：`https://aeb70d2ce32eb7dc2.app.workbuddy.host/?sharecode=UTUOCS2AIK`（与第一阶段同一链接，`verified=true`）。

| 检查项 | 结果 |
| --- | --- |
| 首页 / `api/health` / `api/data/manifest` / `api/system/providers` | HTTP 200 |
| 指数 / 搜索 / 日K / 指标 / 情绪 / 回测列表 / `/docs` | HTTP 200 |
| manifest 关键字段 | `active_provider=demo`、`simulated_ohlcv`、`is_simulated=true`、`seed=20261220`、范围 `2023-01-03~2026-12-18`、隔离规则生效 |
| 库内覆盖 | 12408 行日 K / 12 标的 |
| 策略回测 POST | 200，返回 `run_id=30c96194d24dca2f`、`data_type=simulated_ohlcv` |
| 绩效指标 / CSV 报告 / HTML 报告 | 200；HTML 报告已改为浅色模板 |
| 公网桌面浏览器（1440×900） | 无横向溢出、侧栏 0–220、主内容 220–1440、数据标注条可见、0 console error |
| 公网手机浏览器（390×844） | 侧栏在屏外、主内容 0–390、汉堡打开抽屉、点导航自动关闭并跳转 `#/terminal`、0 console error |

公网浏览器截图：`docs/screenshots/public-desktop.png`、`public-mobile.png`、
`public-mobile-drawer.png`。
