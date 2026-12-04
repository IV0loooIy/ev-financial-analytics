-- 缺失整年仍有一行；以目标 7 项为分母。
SELECT a.ticker,a.year,count(f.metric) available,7 AS expected
FROM annual_metrics a LEFT JOIN financial_facts f USING(ticker,year)
GROUP BY a.ticker,a.year ORDER BY a.ticker,a.year;
