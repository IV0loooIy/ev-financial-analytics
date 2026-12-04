"""Build an offline release from reviewed excerpts and optional verified SEC caches."""
import argparse
import gzip
import shutil
import json
import sqlite3
import tempfile
import time
from datetime import date
from pathlib import Path

import pandas as pd

from .config import AS_OF, COMPANIES, DATA, DEFINITIONS, ROOT, SNAPSHOT, SQL, TAGS
from .fetch import read_cache, sha, utc_now
from .select import classify, from_sec


def query(db, statement):
    return [dict(row) for row in db.execute(statement)]


def load_rows():
    rows = []
    for ticker in COMPANIES:
        path = DATA / "inputs" / f"{ticker}.csv"
        if path.exists():
            observed = pd.read_csv(path, dtype=str, keep_default_na=False)
            if not observed.ticker.eq(ticker).all():
                raise ValueError(f"Unexpected ticker in {path.name}")
            rows.extend(observed.assign(method="Reviewed statement").to_dict("records"))
        extract = DATA/"evidence"/f"{ticker}-candidates.json.gz"
        if (DATA / "raw" / f"{ticker}.json").exists():
            records = from_sec(read_cache(ticker, DATA / "raw"), ticker)
            extract.write_bytes(gzip.compress(json.dumps(records).encode(),mtime=0))
            rows.extend(records)
        elif extract.exists():
            rows.extend(json.loads(gzip.decompress(extract.read_bytes())))
    return rows


def populate(db, rows, as_of):
    db.row_factory = sqlite3.Row
    db.executescript((SQL / "schema.sql").read_text())
    db.executemany("INSERT INTO companies VALUES(?,?,?,?,?)", [(k,*v) for k,v in COMPANIES.items()])
    frame = classify(rows, as_of)
    for r in frame.itertuples():
        db.execute("INSERT OR IGNORE INTO filings(ticker,url,filed,report_end) VALUES(?,?,?,?)",
                   (r.ticker,r.source_url,r.filed,r.report_end))
        source = db.execute("SELECT * FROM filings WHERE url=?", (r.source_url,)).fetchone()
        if (source["ticker"], source["filed"], source["report_end"]) != (r.ticker,r.filed,r.report_end):
            raise ValueError("Conflicting filing metadata for " + r.source_url)
        db.execute("INSERT INTO candidates VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (r.id,source["id"],r.metric,r.start,r.end,r.currency,r.unit,r.raw_value,
                    r.label,r.note,r.method,r.amount_m,r.decision))
        if r.decision.startswith("selected"):
            db.execute("INSERT INTO financial_facts VALUES(?,?,?,?,?)",
                       (r.ticker,r.year,r.metric,r.id,r.amount_m))
    for name in ["annual.sql","lineage.sql"]:
        db.executescript((SQL / name).read_text())
    validate(db)
    if db.execute("PRAGMA foreign_key_check").fetchall():
        raise ValueError("Broken source reference")


def validate(db):
    def record(ticker,year,rule,status,detail):
        db.execute("INSERT INTO validation_results(ticker,year,rule,status,detail) VALUES(?,?,?,?,?)",
                   (ticker,year,rule,status,detail))
    for ticker in COMPANIES:
        previous = {}
        for year in range(2020,2026):
            rows = query(db, f"SELECT metric,amount_m FROM financial_facts WHERE ticker='{ticker}' AND year={year}")
            facts = {r["metric"]:r["amount_m"] for r in rows}
            for name in (["revenue"] if year==2020 else TAGS):
                if name not in facts:
                    record(ticker,year,name,"missing","No eligible full-year value in the available sources.")
                elif name in previous and previous[name] and abs((facts[name]-previous[name])/previous[name])>1:
                    record(ticker,year,name,"review","Annual movement exceeds 100% of the absolute prior value.")
            if {"revenue","gross_profit","cost_of_revenue"} <= facts.keys():
                delta = facts["revenue"] - facts["cost_of_revenue"] - facts["gross_profit"]
                # Independent rounding of three values can differ by one printed unit.
                units = query(db,f"SELECT unit FROM fact_sources WHERE ticker='{ticker}' AND year={year} AND metric IN ('revenue','gross_profit','cost_of_revenue')")
                tolerance = max({"million":1,"thousand":.001,"unit":.000001}[x["unit"]] for x in units)
                if abs(delta)>tolerance+1e-8:
                    raise ValueError(f"Gross profit mismatch {ticker} {year}: {delta} million")
                record(ticker,year,"gross_profit_identity","pass",f"Revenue less cost less gross profit = {delta:.6f} million.")
            previous = facts
    for r in query(db,"""SELECT s.ticker,substr(c.end,1,4) year,c.metric,c.filed_count FROM
        (SELECT c.*,f.ticker,COUNT(DISTINCT amount_m) filed_count FROM candidates c
         JOIN filings f ON f.id=c.filing_id WHERE amount_m IS NOT NULL
         GROUP BY f.ticker,c.end,c.metric HAVING COUNT(DISTINCT round(amount_m,6))>1) c
         JOIN companies s ON s.ticker=c.ticker"""):
        record(r["ticker"],r["year"],r["metric"],"review","Different values across eligible disclosures; inspect candidates and selected filing.")


def release(db, as_of):
    return dict(as_of=as_of,generated_utc=utc_now(),
        companies=query(db,"SELECT * FROM companies ORDER BY rowid"),
        definitions={k:dict(title=v[0],description=v[1],inputs=v[2],kind=v[3]) for k,v in DEFINITIONS.items()},
        years=list(range(2021,2026)), annual=query(db,"SELECT * FROM annual_metrics ORDER BY year,ticker"),
        facts=query(db,"SELECT * FROM fact_sources ORDER BY ticker,year,metric"),
        checks=query(db,"SELECT ticker,year,rule,status,detail FROM validation_results ORDER BY ticker,year,id"),
        coverage=query(db,(SQL/"coverage.sql").read_text()),streaks=query(db,(SQL/"streaks.sql").read_text()))


def build(as_of=AS_OF):
    date.fromisoformat(as_of)
    start = time.perf_counter()
    rows = load_rows()
    # Stage and validate before replacing the published artifacts.
    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
        work = Path(tmp)
        db = sqlite3.connect(work/"financials.sqlite")
        try:
            populate(db,rows,as_of)
            db.commit()
            snapshot = release(db,as_of)
            comparison = pd.read_sql_query((SQL/"reconcile.sql").read_text(),db)
            comparison.to_csv(work/"reconciliation.csv",index=False)
        finally:
            db.close()
        from .report import write_report
        write_report(snapshot,work/"analysis.md")
        (work/"snapshot.json").write_text(json.dumps(snapshot,ensure_ascii=False,allow_nan=False,separators=(",",":")))
        shutil.copyfile(work/"reconciliation.csv", SNAPSHOT.parent/"reconciliation.csv")
        (work/"reconciliation.csv").replace(DATA/"reconciliation.csv")
        (work/"financials.sqlite").replace(DATA/"financials.sqlite")
        (work/"analysis.md").replace(ROOT/"reports/analysis.md")
        (work/"snapshot.json").replace(SNAPSHOT)
    paths = sorted((DATA/"inputs").glob("*.csv")) + sorted((DATA/"evidence").glob("*-candidates.json.gz"))
    manifest = dict(as_of=as_of,generated_utc=snapshot["generated_utc"],
        inputs={str(p.relative_to(ROOT)):sha(p) for p in paths},candidate_count=len(rows),
        selected_count=len(snapshot["facts"]),snapshot_sha256=sha(SNAPSHOT),
        local_build_seconds=round(time.perf_counter()-start,4))
    (DATA/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps(manifest,indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--as-of",default=AS_OF)
    build(cli.parse_args().as_of)
