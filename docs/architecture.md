# 系统架构

```
手机浏览器 (Vue 3 + TypeScript + ECharts)
  │  HTTPS / JSON
  ▼
FastAPI 单端口服务  ──托管──> 前端静态构建产物 (frontend/dist)
  │
  ├─ api/          路由与参数校验、限流、异常处理（含 mobile.py 手机端接口）
  ├─ services/     业务逻辑（行情、情绪、同步、绩效）
  ├─ providers/    可插拔数据源层（ths_public / demo / authorized / historical_dataset / local_research）
  ├─ indicators/   与 TA-Lib 同口径的指标计算
  ├─ strategies/   三种历史研究策略
  ├─ backtesting/   A 股规则撮合与样本内/外验证
  ├─ analytics/    QuantStats 与自定义绩效指标
  ├─ scheduler/     APScheduler（Asia/Shanghai、交易日判断、失败重试）
  └─ database/      DuckDB 持久化（单实例 + 线程局部连接 + 事务锁） + Parquet 导出
```

## 关键设计

- **手机优先**：`#phone-shell` 最大宽度 430px 居中，电脑浏览器显示为居中的手机布局；
  底部固定五个导航（行情/自选/市场/研究/我的），内容区留出导航高度避免遮挡。
  个股详情为独立页面，返回栏 + 加自选操作。
- **单端口**：后端同时提供 API 与前端静态文件，便于单端口 HTTP 部署。
- **可插拔数据源层**：所有 provider 实现 `MarketDataProvider` 同一接口，返回带
  `source / updated_at / status / data_type / date_range / public_display_allowed` 元数据的
  标准化 `DataEnvelope`；registry 按配置选择并做启动期 fail-closed 授权校验。
  线上默认 `ThsPublicProvider`（同花顺公开行情接口 + 腾讯财经公开报价，真实 A 股行情）。
- **接口韧性**：公开榜单偶发 401/501（WAF）时有限退避重试并缓存成功结果；
  失败时降级为同样真实的标的池报价统计（带 `fallback` 与口径说明），不填充推断值。
- **数据状态区分**：`realtime` / `delayed` / `historical` / `synthetic_demo` / `unavailable`；
  页面与响应统一标注来源、数据类型、时间范围与更新时间。
- **DuckDB 并发**：FastAPI 同步端点跑在线程池，单连接跨线程会串扰结果集；现为单数据库实例 +
  每线程 `cursor()` 独立连接 + 事务锁。
- **图表**：ECharts 统一绘制分时、五日、日K/周K/月K、均线与 MACD/KDJ/RSI/成交量副图；
  `ResizeObserver` 按容器宽度自适应，tooltip 支持手机触屏查看数据。
- **回测无未来函数**：信号统一 `shift(1)` 后于次日成交；A 股规则在独立撮合模块中处理。
- **公开部署安全**：管理接口与敏感配置不对匿名访问开放，不注入任何第三方密钥或管理令牌。

## 数据流

启动期引导 / 定时同步 → Provider（同花顺 + 腾讯公开接口）→ 校验 → DuckDB（增量 upsert）
→ API → 手机端页面与图表。
回测读取 DuckDB 历史日线 → 策略信号 → A 股撮合 → 收益序列 → 绩效分析 → 保存结果与报告。
