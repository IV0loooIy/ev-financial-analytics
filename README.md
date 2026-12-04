# EV Financial Analytics｜新能源汽车企业财务分析平台

这是一个个人研究项目。研究问题是收入增长是否伴随利润率和经营现金流改善，以及研发投入占收入的比重如何变化。读者可以从比较图一路查到合并报表中的金额、期间和披露日。

快照截止 **2026-12-03**，覆盖理想 LI、蔚来 NIO、小鹏 XPEV 和 Tesla TSLA 的 2021—2025 完整年度。2020 年只用于收入同比基期。网站和研究报告使用英文。

[打开正式网站](https://ev-financial-analytics.vercel.app/)

## 立即查看

本机已安装依赖。在当前项目目录运行以下命令，打开 [本地网页](http://127.0.0.1:5173/)。

```sh
make dev
```

如 5173 已由本项目占用，直接打开上述地址。也可以只使用 Python 预览已构建文件：

```sh
python3 -m http.server 4173 --bind 127.0.0.1 --directory dist
```

静态预览地址为 [127.0.0.1:4173](http://127.0.0.1:4173/)。部署时将 **dist 的内容**上传到静态托管服务。资源使用相对路径，页面使用 hash 导航，服务器无需重写路由。只上传构建目录。

## 更新与发布到 Vercel

[正式网站](https://ev-financial-analytics.vercel.app/) · [公开 GitHub 仓库](https://github.com/IV0loooIy/ev-financial-analytics)

项目位于 Vercel Hobby 工作区 iv0loooiys-projects，名称为 ev-financial-analytics。从仓库根目录按锁文件安装依赖，Node 24.x 执行 npm run build，输出目录为 dist。生产构建直接读取已提交的快照。

1. 更新数据时在本地复核年报与 SEC 缓存，必要时执行 `.venv/bin/python -m pipeline.fetch --refresh`，随后运行 `make data excel test build`。
2. 检查改动，提交并推送 main。当前使用手动发布。
3. 在干净克隆的根目录，以现有 Vercel 账号执行以下命令。已经链接到该项目的克隆可跳过第一行。

```sh
pnpm dlx vercel link --project ev-financial-analytics --scope iv0loooiys-projects
pnpm dlx vercel deploy --prod --scope iv0loooiys-projects
TEST_URL=https://ev-financial-analytics.vercel.app make browser
```

浏览器检查需要本地项目依赖和 Chrome。SEC_USER_AGENT 仅供本地获取数据使用。

## 从干净目录复现

macOS 实测 Apple Silicon、Python 3.12、Node 24、pnpm 11。需要 make（Xcode Command Line Tools）。普通环境先准备相应运行时，在根目录运行：

```sh
make setup PYTHON=python3.12
make data
make test
make excel
make build
make dev
```

Makefile 会识别本机 Codex 提供的运行时。Python 包安装在 .venv；requirements.lock 和 pnpm-lock.yaml 固定版本。初次安装依赖需要网络。运行快照、重建分析和筛选导出均可离线。

| 任务 | 入口 |
|---|---|
| 下载 SEC 官方数据或使用有效缓存 | make fetch |
| 导入手动下载的 CIK##########.json 文件 | make import DIR=/absolute/path |
| 显式更新已有缓存 | .venv/bin/python -m pipeline.fetch --refresh |
| 从缓存或随附的紧凑候选重建数据库、对账表、网站数据和报告 | make data |
| 导出包含所有年度的工作簿 | make excel |
| 单元与数据一致性测试 | make test |
| 类型检查、生产构建 | make build |
| 浏览器测试与截图 | 启动 make dev 后在另一个终端运行 make browser，需本机 Chrome |
| 补存原始年报 | .venv/bin/python -m pipeline.archive_html |

首次联网获取前，仅在 .env 缺失时复制 .env.example，编辑 SEC_USER_AGENT 为真实项目名称及联系邮箱。程序只在 Python 网络请求中使用该值。网页读取 web/public/snapshot.json。原始缓存与 .env 已被 Git 忽略。访问受限时查看 data/raw/fetch-log.jsonl，现有快照仍可使用。

## 页面与导出

- **Compare** 默认显示 FY2025 四家公司的八项指标。可按年度、公司和指标筛选，点击列名排序。金额按币种分组。CSV 和 Excel 跟随当前表格的行、列和顺序。
- **Company** 选择公司与指标，查看五年趋势和逐年明细。
- **Data & Sources** 可筛选、排序和展开每项来源，查看检查记录、下载完整 API 对账表。
- **Findings** 展示四个案例及限制，数字与 [英文研究报告](reports/analysis.md) 来自同一组 SQL 结果。
- [完整 Excel](reports/annual-financials.xlsx) 包含比较结果、支撑事实、定义和来源。Excel 的百分比是数值格式，CSV 明确标注小数比例与百万单位。基期收入随同比指标进入支撑表。

完整工作簿的 Financial facts 含 140 条年度财务值（4 家 × 5 年 × 7 个字段）和 4 条基期收入，共 144 条。导出毛利率时附带销售成本，便于核对收入减成本是否等于已披露毛利；仅导出其他指标时按其所需字段取数。

Excel 是静态快照。修改 Financial facts 中的数值不会触发 Comparison 重算。更新项目中的来源数据后，在根目录运行 `make data && make excel`，重新打开生成的工作簿。如果只需从当前已生成的 JSON 再次导出，运行 `make excel` 即可。

截图由 tests/browser.mjs 生成到 test-results/compare-desktop.png 与 compare-mobile.png。

## 数据与目录

Python/pandas 读入年报摘录和 SEC 标签候选，SQLite 保存原始候选、选定值及检查。SQL 视图汇总年度值，Python 输出静态 JSON 和 Markdown，React、Chart.js 和 ExcelJS 使用同一快照。

| 路径 | 用途 |
|---|---|
| data/inputs、data/evidence | 可追溯年报摘录、压缩 API 候选、文件指纹、核验记录 |
| data/raw | 本地原始 JSON、年报文件与下载日志 |
| data/financials.sqlite、data/reconciliation.csv | 数据库与逐条对账 |
| pipeline、sql | 获取、清洗、选择、计算及报告生成 |
| web/src、web/public、dist | 交互界面、快照及可部署文件 |
| tests、reports、docs | 测试、交付物及学习说明 |

[指标字典](docs/DATA_DICTIONARY.md) · [方法](docs/METHODOLOGY.md) · [数据质量](docs/DATA_QUALITY.md) · [中文讲解与面试](docs/PROJECT_WALKTHROUGH_ZH.md) · [项目证据](docs/PROJECT_EVIDENCE.md)

四家公司业务组合不同，合并收入可能包含服务、能源及其他业务。利润率和现金流率可跨币种比较，金额保留 RMB 或 USD。分析描述同期变化，因果判断和估值需要其他证据。[SEC API 说明](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
