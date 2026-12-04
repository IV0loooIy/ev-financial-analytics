import sqlite3
import unittest
from pipeline.build import populate
from pipeline.config import AS_OF
from pipeline.select import assess, classify

def row(year=2025,metric='revenue',value='20',**kw):
    return dict(dict(ticker='LI',metric=metric,start=f'{year}-01-01',end=f'{year}-12-31',currency='CNY',unit='million',
      raw_value=value,source_url='https://www.sec.gov/Archives/edgar/data/1791706/test',filed='2026-04-10',report_end='2025-12-31',
      method='Reviewed statement',label=metric,note='Annual consolidated statement'),**kw)

class Rules(unittest.TestCase):
    def test_period_and_cutoff(self):
        for r in [row(start='2025-10-01'),row(filed='2027-01-01'),row(2026)]:
            self.assertIsNone(assess(r,AS_OF)[1])
    def test_expenses_and_losses(self):
        self.assertEqual(assess(row(metric='research_and_development',value='-1000',unit='thousand'),AS_OF)[1],1)
        self.assertEqual(assess(row(metric='operating_cash_flow',value='-1000',unit='thousand'),AS_OF)[1],-1)
        self.assertIsNone(assess(row(currency='USD'),AS_OF)[1])
    def test_selection(self):
        data=[row(),row(),row(value='10',filed='2024-01-01',report_end='2023-12-31'),row(value='888',method='SEC Company Facts',note='20-F',filed='2026-05-01')]
        f=classify(data,AS_OF);self.assertEqual(list(f[f.decision.str.startswith('selected')].amount_m),[20])
        with self.assertRaises(ValueError):classify([row(),row(value='1')],AS_OF)
    def test_revision(self):
        f=classify([row(filed='2026-03-01'),row(value='18')],AS_OF)
        self.assertEqual(list(f[f.decision.str.startswith('selected')].amount_m),[18])
    def test_sql(self):
        db=sqlite3.connect(':memory:')
        populate(db,[row(2021,value='10'),row(2023,value='0'),row(2024,value='10'),row(2025,value='20'),row(metric='net_income',value='-2')],AS_OF)
        out={r['year']:r for r in db.execute("select * from annual_metrics where ticker='LI'")}
        self.assertIsNone(out[2023]['growth']);self.assertIsNone(out[2024]['growth']);self.assertIsNone(out[2023]['net_margin'])
        self.assertEqual(out[2025]['growth'],1);self.assertEqual(out[2025]['net_margin'],-.1)
        self.assertEqual(db.execute("select count(*) from fact_sources").fetchone()[0],5)
    def test_snapshot(self):
        import json
        from pipeline.config import DATA,SNAPSHOT
        db=sqlite3.connect(DATA/'financials.sqlite');db.row_factory=sqlite3.Row
        snap=json.loads(SNAPSHOT.read_text())
        self.assertEqual([dict(r) for r in db.execute('select * from annual_metrics order by year,ticker')],snap['annual'])
        self.assertEqual(len(snap['facts']),144);self.assertTrue(all(f['url'] and f['filed'] for f in snap['facts']))
    def test_all_published_formulas_and_missing_denominator(self):
        import json
        from pipeline.config import SNAPSHOT
        snap=json.loads(SNAPSHOT.read_text())
        facts={(f['ticker'],f['year'],f['metric']):f['amount_m'] for f in snap['facts']}
        for annual in snap['annual']:
            t,y=annual['ticker'],annual['year']
            for key,d in snap['definitions'].items():
                a=facts[t,y,d['inputs'][0]]
                if key=='growth':
                    expected=a/facts[t,y-1,'revenue']-1
                elif d['kind']=='ratio':
                    expected=a/facts[t,y,'revenue']
                else:
                    expected=a
                self.assertAlmostEqual(annual[key],expected)
        db=sqlite3.connect(':memory:')
        populate(db,[row(value='0'),row(metric='net_income',value='-2')],AS_OF)
        self.assertIsNone(db.execute("select net_margin from annual_metrics where year=2025 and ticker='LI'").fetchone()[0])
    def test_cache_hash_and_identity(self):
        import json,tempfile
        from pathlib import Path
        from pipeline.fetch import read_cache,sec_url,sha
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory);path=folder/'LI.json';path.write_text('{"cik":1791706,"facts":{"us-gaap":{"ProfitLoss":{}}}}')
            (folder/'LI.meta.json').write_text(json.dumps(dict(sha256=sha(path),url=sec_url('LI'))))
            self.assertEqual(read_cache('LI',folder)['cik'],1791706)
            path.write_text('{}')
            with self.assertRaises(ValueError):read_cache('LI',folder)
