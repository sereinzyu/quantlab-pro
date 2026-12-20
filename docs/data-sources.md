# 数据源说明（第三阶段：同花顺公开真实行情）

> 本文记录**实测**结果；线上默认数据源为同花顺公开行情接口 + 腾讯财经公开报价，返回真实 A 股行情。

## 实测核查结果

| 数据源 | 端点 | 实测结果 | 用途 |
| --- | --- | --- | --- |
| 同花顺公开 K 线 | `d.10jqka.com.cn/v6/line/hs_{code}/01\|11\|21/last.js` | HTTP 200，日K/周K/月K；日K另可下载年份文件 `01/{year}.js` | 日K、周K、月K、历史回测 |
| 同花顺分时 | `d.10jqka.com.cn/v6/time/hs_{code}/last.js` | HTTP 200，268 点当日分时，含昨收与均价 | 分时图、交易状态 |
| 同花顺个股详情 | `d.10jqka.com.cn/v6/realhead/hs_{code}/last.js` | HTTP 200，含最新价/开高低收/量额/换手/市盈率/市值/涨停跌停等字段 | 个股详情头部 |
| 同花顺行情榜单 | `q.10jqka.com.cn/index/index/board/all/field/...` | HTTP 200（偶发 401，重试后可用） | 涨幅/跌幅/成交额排行 |
| 同花顺行业板块 | `q.10jqka.com.cn/thshy/index/field/199112/...` | HTTP 200，含涨跌幅、成交额、上涨/下跌家数、领涨股 | 行业板块、涨跌家数 |
| 同花顺概念板块 | `q.10jqka.com.cn/gn/` 内嵌 `gnSection` | HTTP 200，含 294 个概念板块的真实涨跌幅 | 概念板块 |
| 腾讯财经公开报价 | `qt.gtimg.cn/q=` | HTTP 200，批量真实报价（GBK），含最新价、涨跌、量额、换手、市值等 | 指数与个股报价快照 |
| 腾讯历史 K 线 | `web.ifzq.gtimg.cn/appstock/app/fqkline/get` | WAF 501，本环境不可用 | 不使用 |
| 东方财富 push2 / 新浪 hq | `push2.eastmoney.com`、`hq.sinajs.cn` | 502 / 403 | 不使用 |
| BaoStock | `baostock.com` | 登录被拒（黑名单用户） | 不使用 |
| 同花顺扶摇 | `fuyao.aicubes.cn` | 需申请 API Key | 不使用 |

## GSAS 开放基准数据集核查（历史调研，2026-12-20）

| 核查项 | 结论 |
| --- | --- |
| 介绍页 | `www.gsas.edu.hk/china-stock-market-open-benchmark-datasets/` HTTP 200 |
| 数据内容 | 中国 A 股市场日频/基准数据（DailyBar 等目录） |
| 覆盖范围 | 数据截止约 2020 年 3 月，不含分钟行情 |
| 使用条件 | 页面仅要求引用/致谢，未给出可执行的许可证文本或分发条款 |
| 公开展示权限 | 未明确授予；仅有致谢要求不等于授权 |
| 实际可下载性 | 数据目录 `wp-content/uploads/bigfile/DailyBar/` 实测 403，多种 UA/Referer/协议组合均失败 |
| 结论 | 数据截止较早且无法确认公开展示授权、无法下载验证，**不作为线上数据源** |

## 可插拔数据源架构

`backend/app/providers/` 下四类角色，统一继承 `MarketDataProvider`（`base.py`），
由 `registry.py` 按 `QUANTLAB_DATA_PROVIDER` 选择并做启动期授权校验（fail-closed）：

| 类 / 文件 | 角色 | 数据类型 | 公开展示 | 用途 |
| --- | --- | --- | --- | --- |
| `ThsPublicProvider` (`ths_public.py`) | `authorized_market_data` | `real_market_quotes` | **True** | **线上默认**：同花顺 + 腾讯公开真实行情 |
| `DemoDataProvider` (`demo.py`) | `demo` | `simulated_ohlcv` | True | 离线数据集，单元测试使用 |
| `AuthorizedMarketDataProvider` (`authorized.py`) | `authorized_market_data` | `real_market_quotes` | False | 授权数据源基类 |
| `HistoricalDatasetProvider` (`historical_dataset.py`) | `historical_dataset` | `open_benchmark_dataset` | False | 本地开放基准数据集加载器 |
| `LocalResearchProvider` (`local_research.py`) | `local_research` | `local_research_snapshot` | False | 本地研究数据 |

`ThsPublicProvider` 声明 `capabilities`（报价、日/周/月K、分时、五日、个股详情、
排行榜、板块、涨跌家数、指数）、`license_note`、`date_range`、`universe` 与 `index_codes`；
`DataEnvelope` 统一携带 `source / status / data_type / date_range / updated_at /
license_note / warnings / public_display_allowed`。

## 线上真实行情数据

- **研究标的池**：39 只真实 A 股 + 4 个指数（上证指数、深证成指、创业板指、沪深300），
  非全市场股票清单；排行与板块来自同花顺全市场榜单。
- **历史日K**：`last.js` 最近 140 根 + 2024/2025/2026 年份文件合并去重，
  覆盖 2023 年以来真实交易日，启动期写入本地 DuckDB（实测 22242 行）。
- **行情字段**：最新价、涨跌额、涨跌幅、今开、昨收、最高、最低、成交量、成交额、
  换手率、振幅、市盈率、市净率、总市值、涨停/跌停、均价、量比、市场状态、更新时间。
- **五日图口径**：同花顺五日分时端点实测 404/502 已不可用，改用最近 5 个交易日真实日K
  的收盘走势与成交量，页面明确标注「近 5 交易日收盘走势，非分钟分时」。
- **涨跌家数口径**：汇总同花顺行业板块榜单前 20 个板块披露的成分股上涨/下跌家数，
  标注「非全市场逐股汇总」；板块接口不可用时降级为研究标的池真实报价统计。
- **标注**：页面与所有响应带来源、数据类型、时间范围与更新时间；
  `/api/data/manifest` 返回完整清单。

接口偶发 401/501（WAF）时做有限退避重试并缓存成功结果（榜单 240s、K线 300s），
失败时返回明确状态或降级为同样真实的标的池报价统计，**绝不填充推断值或伪造统计**。

## 数据隔离

| 层面 | 规则 |
| --- | --- |
| 启动期 fail-closed | 线上只加载 `public_display_allowed=True` 的 provider |
| 数据库 | `data/quantlab.duckdb` 为本地行情缓存，被 `.gitignore` 排除，不进版本库 |
| 凭据 | 线上不注入 `HITHINK_API_KEY` / `QUANTLAB_ADMIN_TOKEN`；管理接口匿名一律 403 |
| 数据集开关 | `QUANTLAB_ALLOW_LOCAL_RESEARCH` 默认关闭，导入开放基准数据集需显式开启 |
| 接口披露 | `GET /api/data/manifest` 返回 provider 清单、授权状态、覆盖范围与隔离规则 |

## 数据项验证清单

| 需验证项 | 结果 | 说明 |
| --- | --- | --- |
| 指数行情（上证/深证/创业板/沪深300） | 通过 | `qt.gtimg.cn` 批量真实快照 |
| 股票名称与代码 | 通过 | 报价字段与同花顺榜单 |
| 最新报价 / 涨跌幅 / 成交量额 | 通过（标注 delayed） | 公开快照存在延迟 |
| 历史日K / 周K / 月K | 通过 | 同花顺 `/v6/line`，年份文件补足历史 |
| 分时与五日走势 | 通过 | 分时为真实 268 点；五日为真实日K收盘走势（已标注口径） |
| 涨幅/跌幅/成交额排行 | 通过 | 同花顺榜单，偶发 401 由重试与真实报价降级覆盖 |
| 行业板块 / 概念板块 | 通过 | 同花顺板块榜单 50 行业 / 294 概念 |
| 涨跌家数 | 通过（板块成分股口径） | 非全市场逐股汇总，已标注 |
| 涨停跌停价 | 通过（个股级） | 无全市场涨跌停统计 |
| A 股全量股票列表 | 不可用 | 公开接口不提供全量清单 |
| 行业热力图 / 官方交易日历 | 不可用 / 部分 | 热力图无数据；日历仅能判断周末 |
| 分钟级五日分时 | 不可用 | 端点已下线，不以日K冒充分时 |

异常场景测试见 `backend/tests/`；手机端真实数据链路测试见 `backend/tests/test_phase3_real_market.py`
与 `docs/mobile-test.md`。
