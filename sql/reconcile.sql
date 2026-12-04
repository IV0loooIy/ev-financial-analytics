-- 同期同币种的所有合格 API 候选逐条与正式值对照，保留比较期重复披露。
SELECT f.ticker,f.year,f.metric,f.amount_m statement_m,f.url statement_url,
 c.decision candidate_status,s.filed api_filed,c.label api_tag,c.amount_m api_m,s.url api_url,
 round(c.amount_m-f.amount_m,6) difference_m
FROM fact_sources f JOIN filings s ON s.ticker=f.ticker
JOIN candidates c ON c.filing_id=s.id AND c.metric=f.metric AND c.end=f.end
WHERE f.method='Reviewed statement' AND c.method='SEC Company Facts' AND c.amount_m IS NOT NULL
ORDER BY f.ticker,f.year,f.metric,s.filed,c.id;
