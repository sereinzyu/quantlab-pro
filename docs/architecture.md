# 系统架构

```
浏览器 (Vue 3 + TypeScript)
  │  HTTPS / JSON
  ▼
FastAPI 单端口服务  ──托管──> 前端静态构建产物 (frontend/dist)
  │
  ├─ api/          路由与参数校验、限流、异常处理
  ├─ services/     业务逻辑（市场、个股、情绪、回测、绩效）
  ├─ providers/    统一行情数据源适配层（可替换）
  ├─ indicators/   TA-Lib 指标计算（含兼容实现）
  ├─ strategies/   三种历史研究策略
  ├─ backtesting/   A 股规则撮合与样本内/外验证
  ├─ analytics/    QuantStats 与自定义绩效指标
  ├─ scheduler/     APScheduler（Asia/Shanghai、交易日判断、失败重试）
  └─ database/      DuckDB 持久化（单写连接 + 事务） + Parquet 导出
```

## 关键设计

- **单端口**：后端同时提供 API 与前端静态文件，便于单端口 HTTP 部署。
- **数据源适配层**：所有 provider 实现同一接口，返回带 `source / updated_at / status` 元数据的标准化数据；失败返回明确状态，不回落为伪造数据。
- **数据状态区分**：`realtime` / `delayed` / `historical` / `synthetic_demo`，每个行情页面显式展示。
- **回测无未来函数**：信号统一 `shift(1)` 后于次日成交；A 股规则在独立撮合模块中处理。
- **公开演示安全**：管理接口与敏感配置不对匿名访问开放。

## 数据流

定时同步 / 手动触发 → Provider → 校验 → DuckDB（增量 upsert）→ API → 前端图表。
回测读取 DuckDB 历史日线 → 策略信号 → A 股撮合 → 收益序列 → 绩效分析 → 保存结果。
