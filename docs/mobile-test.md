# 手机端真实浏览器测试报告（第三阶段）

测试工具：**Playwright + Chromium**（真实渲染与触屏事件，非 CSS 推断）。
脚本：`scripts/mobile_browser_test.py`，可用 `QUANTLAB_BASE_URL` 指向线上地址；
线上地址需同时设置 `QUANTLAB_RSC_COOKIE` 注入发布平台的 `__wb_rsc` cookie。
逐项结果：`docs/mobile-test-results.json`（`base` 字段记录本轮实际测试地址）。

线上公网复验命令：

```bash
QUANTLAB_BASE_URL=https://aeb70d2ce32eb7dc2.app.workbuddy.host \
QUANTLAB_RSC_COOKIE=<sharecode 首访下发的 __wb_rsc> \
python3 scripts/mobile_browser_test.py
```

## 测试视口

| 视口 | 说明 |
| --- | --- |
| 360×800 | 小屏手机竖屏 |
| 390×844 | 主流手机竖屏 |
| 430×932 | 大屏手机竖屏 |
| 844×390 | 手机横屏 |
| 1440×900 | 电脑浏览器（验证居中手机布局） |

每个视口逐页访问 5 个底部导航页面（行情 / 自选 / 市场 / 研究 / 我的），共 198 项断言。

## 断言项

- 页面无横向溢出（`documentElement.scrollWidth <= innerWidth`）
- 白色页面背景、五个底部导航且固定在底部
- 滚动到底后，内容不被底部导航遮挡（最后一个内容元素底部 ≤ 导航顶部）
- 图表 canvas 宽度不超过手机容器、表单控件单列且不超宽
- 红涨绿跌元素同时存在（A 股配色）
- 无 console error、无 pageerror、无 HTTP ≥ 400

## 交互流程（390×844）

1. 行情首页搜索 `600519` → 结果列表 → 进入个股详情
2. 详情页字段核对：今开、昨收、最高、最低、成交量、成交额、换手率
3. 周期切换：分时 / 五日 / 日K / 周K / 月K，每次检查图表渲染与无溢出
4. 技术指标切换：MACD / KDJ / RSI
5. 添加自选 → 自选页列表核对
6. 研究页运行量化回测 → 核对总收益、最大回撤、夏普比率、收益曲线、交易明细
7. 展开交易明细（复杂表格改为手机列表/可展开详情）

## 最终实测结果

本地服务与线上公网地址各跑一轮完整断言，结果一致：

```
TOTAL=198 PASSED=198 FAILED=0 CONSOLE_ERRORS=0
线上公网：https://aeb70d2ce32eb7dc2.app.workbuddy.host（198/198，0 console error）
后端：64 passed, 1 skipped（腾讯 WAF 偶发 501 的真实网络结果）
前端：vue-tsc --noEmit / vite build / vitest 3 passed
```

线上服务端到端复验（带 sharecode cookie）首页与 13 个接口全部 HTTP 200：
`/`、`/api/health`、`/api/data/manifest`、`/api/market/status`、`/api/market/breadth`、
`/api/market/rankings`、`/api/market/sectors`、`/api/market/universe`、`/api/market/quotes`、
`/api/stocks/600519/detail`、`/api/stocks/600519/minute`、`/api/stocks/600519/kline`、`/docs`。

## 截图

| 文件 | 内容 |
| --- | --- |
| `mobile-quotes-home.png` | 手机行情首页（搜索、交易状态、四大指数、涨跌家数、排行榜、板块、行情列表） |
| `mobile-stock-detail.png` | 手机个股详情（报价、盘口字段、分时图、周期切换、添加自选） |
| `mobile-stock-kline.png` | 手机个股详情日K与指标副图 |
| `mobile-watchlist.png` | 手机自选股 |
| `mobile-backtest.png` | 手机量化回测（策略参数、结果指标、收益曲线） |
| `mobile-360x800-quotes.png` | 360×800 小屏行情首页 |

## 说明

所有行情数据来自同花顺公开行情接口与腾讯财经公开报价，为真实 A 股行情；
五日图使用最近 5 个交易日真实日K收盘走势（同花顺五日分时端点已下线，页面标注口径），
涨跌家数为同花顺行业板块榜单成分股统计口径，均已在页面标注。
