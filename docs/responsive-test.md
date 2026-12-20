# 响应式与主题浏览器实测报告

> 真实浏览器自动化：Playwright + Chromium（headless）。不是只根据 CSS 判断。
> 复现命令（先启动单端口服务）：`python3 scripts/responsive_browser_test.py`，
> 可用 `QUANTLAB_BASE_URL` 指向其它地址；结果 JSON 写入 `docs/responsive-test-results.json`，
> 截图写入 `docs/screenshots/responsive-*.png`。

## 穿模根因

第一版 `MainLayout.vue` 在手机端仍让 `.side` 参与 flex 布局（宽 64px 常驻），
导航文字被挤进窄栏并溢出，同时 `.main` 未设置 `min-width:0`，导致图表/表格把整页撑宽，
侧栏与右侧内容视觉重叠。

第二阶段修复：

- 手机端 `.side` 改为 `position:fixed` + `transform:translateX(-100%)`，脱离文档流；
  顶部汉堡菜单切换 `.drawer-open`，配 `.drawer-mask` 遮罩；`watch(route.path)` 与
  `@click` 在导航后自动关闭抽屉。
- `.main` / `.content` 设 `min-width:0` + `overflow-x:hidden`，主内容在手机端恒为 100% 宽。
- 表格统一包进 `.table-wrap`（自身 `overflow-x:auto`，`.el-table` 设 `min-width`），
  不撑开页面；图表用 `ResizeObserver`/容器宽度自适应；表单在手机端 `label-position="top"`
  且单列；Element Plus 下拉弹层与 dialog 均限制在视口内。
- 断点：≥1024 桌面固定侧栏；768–1023 平板可折叠（默认折叠）；<768 手机抽屉。

## 测试视口

| 视口 | 类型 | 期望布局 |
| --- | --- | --- |
| 360×800 | 手机竖屏 | 抽屉隐藏、汉堡菜单、单列 |
| 375×812 | 手机竖屏 | 同上 |
| 390×844 | 手机竖屏 | 同上 |
| 412×915 | 手机竖屏 | 同上 |
| 768×1024 | 平板 | 侧栏折叠（可展开） |
| 1024×768 | 桌面小屏 | 侧栏常驻 |
| 1440×900 | 桌面 | 侧栏常驻 |
| 720×360 | 手机横屏 | 抽屉隐藏、窄屏可用 |
| 844×390 | 平板横屏 | 折叠侧栏 |
| 360×800（portrait 复测） | 竖屏复测 | 与首轮一致 |

> 前端使用 `createWebHashHistory`，所有页面导航均以 `/#/path` 访问；
> 测试脚本逐页断言 hash 路由确实生效，避免「看似测了 8 个页面、实际都停在首页」。

## 断言清单（每个视口 × 8 个页面）

- 无横向溢出：`document.documentElement.scrollWidth <= innerWidth + 1`
- 无深色残留：只统计**可见、不透明**且 RGB 均偏暗的大区块（透明 `rgba(0,0,0,0)` 不算）
- 全站数据披露条 `.notice-bar` 可见（来源 / 类型 / 范围 / 更新时间）
- 所有 `canvas` 宽度不超过其容器；`.table-wrap` 的 clientWidth 不超视口
- 弹窗 / 下拉弹层 bounding rect 不超出屏幕
- 手机端：侧栏在屏外、主内容左边界为 0 且宽度等于视口、汉堡菜单打开抽屉、
  抽屉不超屏、点击导航后自动关闭且路由生效
- 平板端：默认折叠、可展开、展开后主内容不与侧栏重叠
- 桌面端：侧栏常驻、主内容不与侧栏重叠
- 手机端策略表单所有 `.el-form-item` 等宽（单列）
- 记录所有 HTTP 5xx 与 console error，任何 5xx 视为失败

## 交互流程（桌面 1440×900）

搜索标的 → 切换个股终端 → 调整指标参数 → 运行策略回测 → 查看回测结果 →
打开绩效页 → 检查指标卡 / 交易明细 / CSV 与 HTML 导出控件。

## 截图索引

`docs/screenshots/responsive-<视口>-overview.png`（10 个视口）、
`responsive-<视口>-terminal.png`、`responsive-<视口>-drawer.png`（手机抽屉）、
`responsive-flow-backtest.png`（回测结果）、`responsive-1440x900-performance.png`（绩效页）。

## 实测结果（2026-12-20，最终一轮）

```
total 545, passed 545, failed 0
console_errors: 0, http5xx: 0
```

完整逐项结果见 `docs/responsive-test-results.json`，截图 30 张见 `docs/screenshots/responsive-*.png`。
经典截图 `01-overview.png` ~ `06-mobile-drawer.png` 已全部更新为浅色主题。

关键结论：

| 项目 | 结果 |
| --- | --- |
| 7 个要求视口 + 3 个横竖屏补充视口 | 全部通过无横向溢出、无深色残留、无文字/图表看不清 |
| 10 个视口 × 8 个页面 | 全部逐页断言 hash 路由生效（不是只测首页） |
| 手机端抽屉 | 默认屏外、汉堡可开、导航后自动关闭、主内容不被遮挡，5 个手机/横屏视口全通过 |
| 平板 / 桌面 | 折叠与常驻侧栏均不与主内容重叠 |
| 图表 / 表格 / 弹层 | canvas 不超容器、表格在自身容器滚动、下拉弹层不超屏、手机表单单列 |
| 数据标注 | 每个视口每个页面 `.notice-bar` 可见，标注来源/类型/范围/更新时间 |
| 交互流程 | 搜索标的、K 线渲染（7 canvas）、指标参数调整（period=20）、回测运行出结果、绩效 7 张指标卡、交易明细、CSV 下载（`30c96194d24dca2f.csv`）、HTML 报告导出全部可用 |
| HTTP 5xx / console error | 0 |

真实修复的 bug（测试中发现，非推测）：

1. **DuckDB 单连接跨线程串扰**：FastAPI 同步端点在线程池共享一个连接，读结果集被其它线程覆盖，
   `/api/data/manifest` 偶发 500。改为单数据库实例 + 每线程 `cursor()` 独立连接 + 事务锁。
   修复后 12 线程 × 120 次并发 `/api/data/manifest` 全部 200。
2. **回测列表结构未解包**：`/api/backtest/list` 返回 `{"runs": [...]}`，前端当数组用，
   导致绩效页与历史回测记录空白。`api/client.ts` 统一解包后绩效指标卡与交易明细正常渲染。
3. **hash 路由误判**：第一轮测试用 `/path` 访问，实际全部停在 `#/overview`；
   已改为 `/#/path` 并逐页断言路由生效，测试才真正覆盖所有页面。

## 公网 HTTPS 复验（重新部署后）

对公网地址再做一次真实浏览器验证：

- 桌面 1440×900：`scrollWidth=1440=innerWidth`，侧栏 `[0,220]`、主内容 `[220,1440]`，
  数据标注条可见，0 console error / 0 HTTP 4xx-5xx。
- 手机 390×844：侧栏 `[-264,0]` 在屏外、主内容 `[0,390]`，汉堡打开抽屉成功，
  点击导航后跳转 `#/terminal` 且抽屉自动关闭。
- 截图：`public-desktop.png`、`public-mobile.png`、`public-mobile-drawer.png`。
