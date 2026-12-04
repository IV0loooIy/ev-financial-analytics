-- 日历网格也保留缺失年度；2020 只参与 LAG。
CREATE VIEW annual_metrics AS
WITH years(year) AS (VALUES(2020),(2021),(2022),(2023),(2024),(2025)),
amounts AS (
 SELECT c.ticker,c.currency,y.year,
  MAX(CASE WHEN metric='revenue' THEN amount_m END) revenue,
  MAX(CASE WHEN metric='gross_profit' THEN amount_m END) gross_profit,
  MAX(CASE WHEN metric='operating_income' THEN amount_m END) operating_income,
  MAX(CASE WHEN metric='net_income' THEN amount_m END) net_income,
  MAX(CASE WHEN metric='research_and_development' THEN amount_m END) rd,
  MAX(CASE WHEN metric='operating_cash_flow' THEN amount_m END) operating_cash_flow
 FROM companies c CROSS JOIN years y
 LEFT JOIN financial_facts f ON f.ticker=c.ticker AND f.year=y.year
 GROUP BY c.ticker,y.year
), history AS (
 SELECT *,LAG(revenue) OVER w AS prior_revenue,LAG(year) OVER w AS prior_year
 FROM amounts WINDOW w AS (PARTITION BY ticker ORDER BY year)
)
SELECT ticker,currency,year,revenue,
 CASE WHEN prior_year=year-1 AND prior_revenue>0 THEN revenue/prior_revenue-1 END growth,
 gross_profit/NULLIF(revenue,0) gross_margin,
 operating_income/NULLIF(revenue,0) operating_margin,
 net_income/NULLIF(revenue,0) net_margin,
 rd/NULLIF(revenue,0) rd_ratio,operating_cash_flow,
 operating_cash_flow/NULLIF(revenue,0) ocf_ratio
FROM history WHERE year>=2021;
