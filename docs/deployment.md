# 部署与维护

## 部署方式

应用是**单端口 HTTP 服务**：FastAPI 同时提供 `/api/*` 与前端静态产物，监听 `PORT` 并绑定 `0.0.0.0`。

1. **容器化**：`docker compose up -d --build`，`quantlab-data` 卷持久化 DuckDB。
2. **直接运行**：
   ```bash
   python -m pip install -r backend/requirements.txt
   cd frontend && npm ci && npm run build && cd ..
   PYTHONPATH=backend QUANTLAB_DATA_PROVIDER=ths_public \
     python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
3. **WorkBuddy「发布为应用」**（本项目实际公网部署方式）：单端口 Python 服务，HTTPS 域名，
   目录内 `frontend/dist` 与 DuckDB 行情缓存随应用一起发布。

## 线上启动命令（第三阶段）

```bash
PYTHONPATH=backend \
QUANTLAB_PUBLIC_DEPLOY=1 \
QUANTLAB_DATA_PROVIDER=ths_public \
QUANTLAB_SYNC_ENABLED=1 \
QUANTLAB_BOOTSTRAP_ENABLED=0 \
python -m uvicorn app.main:app --host 0.0.0.0 --port 3000
```

线上端口固定写为 `3000`，关闭启动期 bootstrap 让服务在发布平台的快速就绪探测内完成启动，
避免被误判为其它监听端口；行情由 `ThsPublicProvider` 实时提供，收盘后仍由定时任务同步。

| 变量 | 作用 |
| --- | --- |
| `QUANTLAB_PUBLIC_DEPLOY` | 启动期 fail-closed 授权校验，只加载允许公开展示的 provider |
| `QUANTLAB_DATA_PROVIDER` | 默认 `ths_public`（同花顺公开真实行情）；测试环境可设 `demo` |
| `QUANTLAB_BOOTSTRAP_ENABLED` | 启动期是否引导真实行情到 DuckDB，测试环境设 0 以加速 |
| `QUANTLAB_SYNC_ENABLED` | 收盘后定时同步开关 |
| `QUANTLAB_ALLOW_LOCAL_RESEARCH` | 默认关闭；本地研究数据集需显式开启 |

密钥只从服务端环境变量读取，绝不写入代码、前端、日志或 Git 历史。
`QUANTLAB_ADMIN_TOKEN` 为空时管理接口一律 403（fail-closed）。

## 部署前检查（实测）

| 项目 | 结果 |
| --- | --- |
| 云端访问行情数据源 | 同花顺公开接口（`d.10jqka.com.cn` / `q.10jqka.com.cn`）与腾讯报价（`qt.gtimg.cn`）均可达，偶发 401/501 由重试与真实报价降级覆盖 |
| 启动期数据引导 | 43 标的 / 22242 行真实日K / 43 条报价，`real_market_quotes` |
| 持久化磁盘 | DuckDB 为嵌入式文件；容器方案用命名卷；单端口发布方案依赖平台目录状态 |
| 后台定时任务 | APScheduler 进程内运行（Asia/Shanghai 收盘后），需服务常驻 |
| HTTPS | 由发布平台提供 |
| 公开展示行情数据 | 同花顺公开行情接口 + 腾讯财经公开报价，按公开接口使用条件用于行情展示与研究 |
| 隔离校验 | `QUANTLAB_PUBLIC_DEPLOY=1` 启动期 fail-closed，仅加载允许公开展示的 provider |

## 维护

- 数据备份：`app.database.connection.backup(dir)` 导出 Parquet；`snapshot_file_backup()` 做文件级快照。
- 同步日志：`sync_log` 表记录任务、状态、行数、重试次数与失败原因；「我的 / 市场」页可查看。
- 限流：slowapi 默认 60 次/分钟/IP。
- DuckDB 单写进程：只运行一个 worker；连接层使用「单实例 + 线程局部连接 + 事务锁」，
  避免 FastAPI 线程池并发读的结果集串扰。

## 公网部署实测（第三阶段）

按 WorkBuddy「发布为应用」发布单端口 Python 服务，HTTPS 访问并启用 sharecode 访问控制。
首次访问链接后平台下发 `__wb_rsc` cookie，同源 API 请求自动携带，刷新页面不报错。

实测清单与浏览器测试结果见 [mobile-test.md](mobile-test.md) 与 `docs/mobile-test-results.json`；
公网地址见 README 与交付说明。未购买任何付费服务，未开通付费资源。
