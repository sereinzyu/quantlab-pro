# QuantLab Pro · A 股量化研究平台

> 计算机科学与技术专业的个人研究及求职展示作品。仅用于 A 股历史数据研究、技术指标计算与策略回测模拟，
> **不涉及**加密货币、港股、美股、真实资金交易或券商实盘下单。

## 当前状态

本项目正在按阶段开发，功能与数据源授权状态以 `docs/` 下文档和实际测试为准。

- 后端：Python 3.11 / FastAPI / DuckDB / APScheduler
- 前端：Vue 3 / TypeScript / Vite / Pinia / Element Plus / Lightweight Charts / ECharts
- 量化研究：TA-Lib / VectorBT / QuantStats / skfolio（按可用性与许可条件接入）
- 行情数据：统一 Provider 适配层，接入前必须完成真实接口测试与授权核查

## 快速开始

```bash
cp .env.example .env          # 按需填写，不需要密钥也能以公开数据源运行
python3 -m pip install -r backend/requirements.txt
cd frontend && npm install && cd ..
python3 scripts/run_dev.py    # 同时启动后端与前端开发服务
```

生产/容器方式见 `docs/deployment.md`。

## 纪律

- 行情数据必须标注来源、更新时间与状态（实时 / 延迟 / 历史 / 合成演示）。
- 无授权或额度不足时显示「不可用」，不伪造数据。
- 回测仅用于历史模拟，不连接真实交易账户。

## 许可证

项目代码采用 MIT 许可证；第三方组件许可证与版权归属见 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。
