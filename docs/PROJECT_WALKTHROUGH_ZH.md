# 从一张表读懂这个项目

打开 Compare，选 FY2025、XPeng 和 Operating margin。表中约 −3.61%，表示每 100 元合并收入对应约 3.61 元营业亏损。Company 中选同一指标，可以看到上年的 −16.29%。两者相减改善 12.68 个百分点。研究问题要再看现金流：同两年，经营现金流占收入从 −4.92% 到 10.76%。

## 数字走过的路径

在 Data & Sources 查 XPEV、2025、operating_income，展开原表链接。CSV 保留年报人民币千元原值。Python 校验币种、期间和报表口径，换为百万，在 SQLite 中建立原值与候选的连接。SQL 用营业利润除以收入，保留完整小数。前端只在呈现时转百分比。点击 Excel，可在比较页看数值，在事实页确认对应分子和分母。

## 自己运行查询

在根目录执行以下命令，观察原始利润和计算结果：

```sh
sqlite3 -header -column data/financials.sqlite "SELECT year, amount_m, currency, label FROM fact_sources WHERE ticker='XPEV' AND metric='operating_income' ORDER BY year"
sqlite3 -header -column data/financials.sqlite "SELECT year,round(100*operating_margin,2) AS margin_pct FROM annual_metrics WHERE ticker='XPEV' ORDER BY year"
sqlite3 -header -column data/financials.sqlite < sql/streaks.sql
```

annual.sql 先在唯一事实表上用 CASE 把指标展开为列。这里 MAX 只拾取已经唯一的一行，不用来选择较大的披露。公司与年份网格使缺年也占一个位置，LAG 取上期时再核对相邻和正基期。streaks.sql 对各公司的负数年份编号，年份减序号相同表示相邻，例如 2022−1 和 2023−2 相同，而 2025−3 会开启新段。

## 三分钟介绍

- **第 1 分钟，研究问题。** 我有比较新能源企业财报的经历，这次独立搭建了一个可复现的个人项目。我想检验销售增长是否同时体现在利润与现金流上。选取四家公司五年的完整财报，对增长和利润率跨币种比较。
- **第 2 分钟，证据链。** 我保留原始披露和候选记录，把合并净利润与归属净利润分开。对账时发现蔚来一份年报中的 Revenues 标签取到了关联方交易额，回到附注后将三条记录排除。打开来源表可以从指标还原到财报。
- **第 3 分钟，演示与局限。** 用小鹏展示销售增长、营业亏损收窄及现金流转正；再看理想的净利润与现金流方向不同。导出当前筛选后检查 Excel 的来源工作表。年度数据能展示同时发生的变化，解释原因还需要业务分部、产品组合和营运资本明细。

## 常见面试问题

**为什么用 SQLite？** 它让公司、期间、候选与来源通过键关联，便于审计。网页读取预先执行的 SQL 输出即可离线静态部署。

**为什么留着被排除的数字？** 同一年度可能被重复披露或修订。保留原值、文件和选择理由，其他人才能复查差异。

**为什么不用净利润推算现金流？** 折旧等非现金项目、应收应付和存货都能让两者走向不同。项目使用现金流量表原值。

**研发费用率下降代表削减研发吗？** 分母收入增长更快也会降低比率。可以把 Financial facts 中研发绝对值与 Company 的占比趋势并读。

**如何保证导出一致？** 表格和导出共享筛选后的 SQL 行与指标列表，测试下载实际工作簿并读回数值和来源链接。
