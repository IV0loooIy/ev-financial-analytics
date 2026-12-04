-- 连续负值：相邻年度组成一段，缺失、零或正数都会中断。
WITH negative AS (
 SELECT ticker,metric,year,
 year-ROW_NUMBER() OVER(PARTITION BY ticker,metric ORDER BY year) AS island
 FROM financial_facts
 WHERE metric IN ('net_income','operating_cash_flow') AND amount_m<0 AND year BETWEEN 2021 AND 2025
)
SELECT ticker,metric,MIN(year) first_year,MAX(year) last_year,COUNT(*) years
FROM negative GROUP BY ticker,metric,island ORDER BY ticker,metric,first_year;
