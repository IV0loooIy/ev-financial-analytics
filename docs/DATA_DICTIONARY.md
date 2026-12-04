# 字段与指标

四家企业报告年度均于 12 月 31 日结束。ticker 与十位 CIK 标识公司，start/end 是数值对应期间，report_end 是来源报告的期末，filed 是披露日期。三者可以不同。例如 2025 年报可包含 2023 年的完整比较栏。

| financial_facts.metric | 经济含义 | 符号 |
|---|---|---|
| revenue | 全公司收入 | 按表 |
| cost_of_revenue | 全公司销售成本 | 费用规模 |
| gross_profit | 全公司毛利 | 可负 |
| operating_income | 营业利润或亏损 | 可负 |
| net_income | 归属分配前的合并净利润或亏损，含非控股权益 | 可负 |
| research_and_development | 研发费用 | 费用规模 |
| operating_cash_flow | 经营活动现金流净额 | 可负 |

candidates.raw_value 和 unit 保留打印值与单位。unit、thousand、million 分别除以 1,000,000、1,000、1 得到 amount_m。人民币存 CNY、显示 RMB，美国企业使用 USD。年报摘录中的负号成本和研发转换为正费用；现金流与利润保留符号。网页金额以十亿表示，工作簿数值以百万表示。

| 展示指标 | SQLite 字段 | 计算 |
|---|---|---|
| Revenue | revenue | 收入 |
| Revenue Growth YoY | growth | 本年收入 / 相邻上年收入 − 1 |
| Gross Margin | gross_margin | 毛利润 / 收入 |
| Operating Margin | operating_margin | 营业利润 / 收入 |
| Net Margin | net_margin | 合并净利润 / 收入 |
| R&D / Revenue | rd_ratio | 研发费用 / 收入 |
| Operating Cash Flow | operating_cash_flow | 经营现金流 |
| Operating Cash Flow / Revenue | ocf_ratio | 经营现金流 / 收入 |

比例存小数，0.15 显示 15%。从 10% 到 15% 变化 5 个百分点。缺失字段、零分母、缺失或非正同比基期返回 NULL，页面显示 N/A，Excel 留空并注明原因。通过定义中的 inputs 找到同年度支撑行；prior_revenue 指同一企业上一年度收入。
