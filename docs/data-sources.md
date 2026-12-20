# 数据源调研与授权说明

> 本文记录**实测**结果，不代表对接口稳定性或授权范围的保证。接入前必须重新验证。

## 核查结果（2026-12-20，本沙箱网络）

| 数据源 | 端点 | 实测结果 | 授权/额度 |
| --- | --- | --- | --- |
| 同花顺金融数据（扶摇） | `fuyao.aicubes.cn` | 首页 HTTP 200；接口文档需登录/申请 | 需申请授权与 API Key，未获得额度，不作为默认源 |
| 同花顺 Financial-API | github.com/Hithink-Tech-Org/Financial-API | 仓库可达 | 授权条件以官方为准 |
| AKShare 常用上游（东方财富 push2 / 新浪 hq） | `push2.eastmoney.com`、`hq.sinajs.cn` | 502 / 403 | 本环境不可达，不作为默认源 |
| BaoStock | 登录 `baostock.com` | `10001011 黑名单用户，请与管理员联系` | 本环境 IP 被拒绝，不作为默认源 |
| 腾讯公开行情 | `qt.gtimg.cn` | HTTP 200，返回真实指数快照（GBK） | 公开网页接口，未取得书面分发授权 |
| 腾讯历史 K 线 | `web.ifzq.gtimg.cn/appstock/app/fqkline/get` | HTTP 200，返回真实前复权日 K | 同上 |
| 上交所官网 / AKShare 文档站 | `sse.com.cn` / `akshare.akfamily.xyz` | HTTP 200 | 仅作参考 |
| **GSAS 中国股市开放基准数据集** | `www.gsas.edu.hk/china-stock-market-open-benchmark-datasets/` | 介绍页 HTTP 200；数据目录 `wp-content/uploads/bigfile/DailyBar/` 本环境实测 **403 Forbidden**（多种 UA / Referer / HTTP 组合均失败） | 页面仅要求**致谢/引用**，**没有**明确书面公开展示或再分发授权；见下方专项核查 |

## GSAS 开放基准数据集专项核查（2026-12-20）

| 核查项 | 结论 |
| --- | --- |
| 数据内容 | 官方介绍列出的中国 A 股市场日频/基准数据（DailyBar 等目录，含 OHLCV 类字段） |
| 覆盖范围 | 介绍页给出的数据截止约 **2020 年 3 月**；无 2020 年之后更新，不含分钟行情、全市场实时快照 |
| 使用条件 | 页面要求**引用/致谢**（acknowledgement / citation），未给出可执行的许可证文本或分发条款 |
| 公开展示权限 | **未明确授予**公开展示 / 再分发权；仅有致谢要求不等于授权，按本项目规则判定为「无法确认授权」 |
| 实际可下载性 | 数据目录在本沙箱实测 **403**（多次尝试不同 UA、Referer、HTTP/HTTPS 均失败），无法拉取完整数据文件做验证 |
| 结论 | **不作为公网演示数据源**；仅在本地研究且取得明确授权后，通过 `HistoricalDatasetProvider` 显式导入 |

其余候选源的授权结论：腾讯公开行情为公开网页接口但无书面分发授权；BaoStock 本环境 IP 被拒且无公开展示条款；
AKShare 上游不可达且其上游数据条款各异；同花顺扶摇需申请授权与 API Key。
**没有任何免费 A 股真实行情源可确认满足公开展示条件**，因此公网演示改用明确标注的模拟数据。

## 可插拔数据源架构

`backend/app/providers/` 下四类角色，统一继承 `MarketDataProvider`（`base.py`），由
`registry.py` 按 `QUANTLAB_DATA_PROVIDER` 选择并做启动期授权校验：

| 类 / 文件 | 角色 | 数据类型 | public_display_allowed | 用途 |
| --- | --- | --- | --- | --- |
| `DemoDataProvider` (`demo.py`) | `demo` | `simulated_ohlcv` | **True** | 公网演示默认；固定种子模拟 OHLCV |
| `AuthorizedMarketDataProvider` (`authorized.py`) | `authorized_market_data` | `real_market_quotes` | False | 抽象基类，预留给已获书面公开展示授权的数据源；当前无可用实现，故不可用 |
| `HistoricalDatasetProvider` (`historical_dataset.py`) | `historical_dataset` | `open_benchmark_dataset` | False | 导入本地开放基准数据集；需 `QUANTLAB_ALLOW_LOCAL_RESEARCH=1` 且授权确认后才加载 |
| `LocalResearchProvider` (`local_research.py`) | `local_research` | `local_research_snapshot` | False | 本地真实行情快照（含腾讯 provider 适配），仅本地研究 |

每个 provider 声明 `capabilities`（指数/个股报价、日K、分钟线、全市场清单、行业板块、
涨跌停统计、市场宽度、交易日历、回测/指标/报告能力）、`license_note`、`date_range`、
`universe`、`index_codes` 与 `dataset_meta()`；`DataEnvelope` 统一携带
`source / status / data_type / date_range / updated_at / license_note / warnings /
public_display_allowed / is_simulated`。

## 公网演示模拟数据集

`DemoDataProvider` 生成参数（全部真实实现，见 `demo.py` 与 `tests/test_phase2_data.py`）：

- 固定随机种子 `seed=20261220`（可由 `QUANTLAB_DEMO_SEED` 配置），相同种子结果可复现；
- 共同市场因子 + 个股 beta 与特有波动，构造**多标的关联性**；趋势漂移、波动率聚集（regime）、
  每标的独立 sigma 与成交量基准；
- 涨跌停约束、100 股整数手、模拟交易日历（周一至周五，不含法定节假日，已披露）；
- OHLCV 经 `validation.validate_bars` 校验（OHLC 关系、非负值、日期单调、重复交易日等）；
- 12 个标的（4 指数 + 8 只个股）、1034 个交易日、约 12000 行日 K，
  范围 `2023-01-03 ~ 2026-12-18`，写入 `data/demo-public.duckdb`。

该数据集真实驱动：市场总览、个股行情、K 线图、技术指标、策略回测、市场情绪、
绩效分析、CSV 与 HTML 回测报告；每个环节保留来源/类型/时间范围/更新时间标注，
并由 `DataNotice.vue` 在全站顶部统一披露「模拟数据 · 非真实行情」。

**不得把模拟数据冒充真实行情**：真实市场统计类指标（全市场涨跌家数、涨跌停统计、
行业板块、市场宽度、炸板率等）一律显示「不可用」，不用模拟数据推断。

## 公网 / 本地数据隔离

| 层面 | 规则 |
| --- | --- |
| 启动期 fail-closed | `QUANTLAB_PUBLIC_DEPLOY=1` 时，registry 拒绝任何 `public_display_allowed=False` 的 provider；真实行情 provider 在公网模式下不可选 |
| 数据库隔离 | 公网 `data/demo-public.duckdb`（仅模拟数据）；本地研究 `data/research-local.duckdb`，被 `.gitignore` 排除，不进镜像 |
| 凭据隔离 | 公网部署不注入 `HITHINK_API_KEY` / `QUANTLAB_ADMIN_TOKEN` 等凭据；管理接口匿名一律 403 |
| 数据集开关 | `QUANTLAB_ALLOW_LOCAL_RESEARCH` 默认关闭；导入开放基准数据集需先确认授权并显式开启 |
| 接口披露 | `GET /api/data/manifest` 返回当前 provider 清单、授权状态、覆盖范围与隔离规则 |

## 采用方式与风险披露（历史记录）

- 第一版默认 provider 为**腾讯公开行情接口**（唯一在本环境实测可取到真实 A 股数据的来源），
  用于个人研究与求职展示；`TencentProvider` 现归入 `LocalResearchProvider` 角色，仅本地可用。
- 需要授权的接口通过服务端环境变量 `HITHINK_API_KEY` 配置，不写入代码、日志或前端。
- **没有权限或额度时显示「不可用」，绝不伪造数据**；模拟数据只在明确标注后用于公网演示与离线单元测试。

## 需验证的项目清单

A 股股票列表、名称与代码、最新报价、历史日 K、指数行情、行业板块、成交量与成交额、涨跌幅、
涨停跌停统计、交易日历、分钟行情。逐项实测结果见 `backend/tests/` 与 `docs/development-log.md`。

## 数据项实测验证清单（Phase 02，2026-12-20）

| 需验证项 | 结果 | 说明 |
| --- | --- | --- |
| 指数行情（上证/深证/创业板/科创50） | 通过 | `qt.gtimg.cn` 批量返回 4 个指数快照，测试用例 `test_live_index_quotes` |
| 股票名称与代码 | 通过 | 报价字段 [1][2]；研究标的池见 `backend/app/providers/tencent.py` |
| 最新报价 | 通过（标注 delayed） | 公开快照存在延迟，不声称实时 |
| 历史日 K 线 | 通过 | `fqkline/get` 前复权日线，`test_live_daily_bars`；WAF 偶发 501，靠重试缓解 |
| 成交量与成交额 | 通过 | 字段 [36] 手 / [37] 万元 |
| 涨跌幅 | 通过 | 字段 [31][32] |
| 涨停跌停价 | 通过（个股级） | 字段 [47][48]；**无全市场涨跌停统计** |
| A 股股票列表 | 不可用 | 公开接口不提供全量清单，仅提供研究标的池，页面不得声称全市场覆盖 |
| 行业板块 / 行业热力图 | 不可用 | 数据源未提供，页面显示不可用 |
| 市场宽度 / 涨跌家数 | 不可用 | 无全市场逐股数据，不得推断 |
| 交易日历 | 部分 | 仅能判断周末；节假日需授权数据源，页面披露 |
| 分钟行情 | 不开放 | 无授权，接口未提供 |

异常场景测试（离线，真实执行）：连接失败、请求超时、空/畸形响应、无效股票代码、
重复交易日、OHLCV 异常、非交易日、合成数据标注，见 `backend/tests/test_providers.py`。
