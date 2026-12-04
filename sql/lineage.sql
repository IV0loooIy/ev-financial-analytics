-- 每个入选值关联公司、原始候选、申报文件与换算方法。
CREATE VIEW fact_sources AS
SELECT f.ticker,co.local_name,f.year,f.metric,c.start,c.end,c.currency,c.unit,
 c.raw_value,f.amount_m,c.label,c.method,c.note,c.decision,s.url,s.filed,s.report_end
FROM financial_facts f JOIN companies co USING(ticker)
JOIN candidates c ON c.id=f.candidate_id JOIN filings s ON s.id=c.filing_id;
