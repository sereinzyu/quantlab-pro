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
| 公开展示行情数据 | 未取得书面再分发授权，页面已标注来源与授权状态，详见 `data-sources.md` |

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
