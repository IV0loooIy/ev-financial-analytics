# 可复核的项目证据

个人项目，本次快照截止 2026-12-03。正式数据库和构建清单在 data/financials.sqlite 与 data/manifest.json。

| 交付证据 | 实际结果 |
|---|---|
| 年报与 API | 4 份 Company Facts 原始 JSON，10 份正式年报原件的 SHA-256 已复核 |
| 正式值 | 20 个公司年度、140 个正式原始财务值，另有 4 个 2020 年收入 |
| 分析结果 | 160 个有效公司年度指标，包含 20 个相邻年度同比 |
| 候选及核对 | 1,203 个候选；348 条 API/主表对账记录；3 条关联方收入标签差异留档 |
| 数据交付 | SQLite、静态 JSON、逐行对账 CSV、全样本四页 Excel、英文报告 4 个案例 |
| 产品交付 | 4 个英文页面，按筛选导出 CSV/Excel，生产构建位于 dist |
| 自动验证 | 8 个 Python 测试与 4 个前端逻辑测试；独立从 144 个正式值重算并核对 160 个结果；类型检查、构建均通过 |
| 浏览器验证 | 本机 Chrome，1440×960 和 390×844，四页导航、空选、年份和公司筛选、两个下载文件、移动端宽度与脚本错误检查；已查看两张 Compare 截图 |

## 耗时口径

Apple Silicon macOS，项目 Python 3.12 虚拟环境、pandas 2.2.3、Node 24。以下是单机单次测量，受网络、缓存和运行负载影响。

- 四份 Company Facts 成功下载记录的用时合计 5.147 秒，含请求节流及写盘。早期 DNS 失败另记于 data/evidence/companyfacts-fetch.jsonl，未计入成功用时。随后明确验证四个缓存命中。
- 使用本地完整 JSON 和年报摘录，清洗、建库、校验、SQL、对账 CSV、网页数据及 Markdown 输出一次为 0.1084 秒，见 manifest 的 local_build_seconds。这是本地处理时间。
- 已有静态快照生成全样本 Excel 一次为 0.1425 秒，从启动 make excel 至文件写完。浏览器交互导出、人工财报核对及依赖安装耗时另计，未设手工比较基线。

## 英文简历草稿

- Built a personal financial research platform covering four EV manufacturers across five fiscal years, using Python and SQLite to calculate 160 annual metrics from consolidated financial statements.
- Reconciled 348 SEC Company Facts observations against reviewed filings and traced three revenue-tag discrepancies to a related-party disclosure.
- Delivered a React comparison interface, filter-aware CSV and Excel exports, and a four-case research report with filing-level provenance.

## 验证界限

Excel 通过生成、下载、读回单元格类型、数值、格式及链接验证；未在桌面 Excel 中逐页人工验收。网页浏览器验证覆盖 Chrome 桌面和手机视口，未使用实体手机或逐一测试 Safari、Firefox。部署产物已在本机提供 HTTP 服务。
