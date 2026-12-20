# 系统架构

```
浏览器 (Vue 3 + TypeScript)
  │  HTTPS / JSON
  ▼
FastAPI 单端口服务  ──托管──> 前端静态构建产物 (frontend/dist)
  │
  ├─ api/          路由与参数校验、限流、异常处理
  ├─ services/     业务逻辑（市场、个股、情绪、回测、绩效）
  ├─ providers/    可插拔数据源层（demo / authorized / historical_dataset / local_research）
  ├─ indicators/   TA-Lib 指标计算（含兼容实现）
  ├─ strategies/   三种历史研究策略
  ├─ backtesting/   A 股规则撮合与样本内/外验证
  ├─ analytics/    QuantStats 与自定义绩效指标
  ├─ scheduler/     APScheduler（Asia/Shanghai、交易日判断、失败重试）
  └─ database/      DuckDB 持久化（单实例 + 线程局部连接 + 事务锁） + Parquet 导出
```

## 关键设计

- **单端口**：后端同时提供 API 与前端静态文件，便于单端口 HTTP 部署。
- **可插拔数据源层**：所有 provider 实现 `MarketDataProvider` 同一接口，返回带
  `source / updated_at / status / data_type / date_range / public_display_allowed` 元数据的
  标准化 `DataEnvelope`；registry 按配置选择并做启动期 fail-closed 授权校验，失败返回明确状态，
  不回落为伪造的真实行情。
- **数据状态区分**：`realtime` / `delayed` / `historical` / `synthetic_demo` /
  `simulated_ohlcv` / `open_benchmark_dataset` / `local_research_snapshot` / `unavailable`，
  每个页面显式展示；全站顶部 `DataNotice.vue` 与页脚统一标注来源、类型、时间范围、更新时间。
- **公网/本地隔离**：公网只加载 `public_display_allowed=True` 的 provider（默认 `DemoDataProvider`），
  独立 `demo-public.duckdb`；本地研究库 `research-local.duckdb` 不进镜像。
- **DuckDB 并发**：FastAPI 同步端点跑在线程池，单连接跨线程会串扰结果集；现为单数据库实例 +
  每线程 `cursor()` 独立连接 + 事务锁（修复 `/api/data/manifest` 偶发 500）。
- **浅色终端与三态布局**：设计令牌集中在 `frontend/src/styles/main.css`；
  `MainLayout.vue` 按断点切换桌面侧栏 / 平板折叠 / 手机抽屉，图表与表格各自在容器内自适应。
- **回测无未来函数**：信号统一 `shift(1)` 后于次日成交；A 股规则在独立撮合模块中处理。
- **公开演示安全**：管理接口与敏感配置不对匿名访问开放。

## 数据流

定时同步 / 手动触发 → Provider → 校验 → DuckDB（增量 upsert）→ API → 前端图表。
回测读取 DuckDB 历史日线 → 策略信号 → A 股撮合 → 收益序列 → 绩效分析 → 保存结果。
