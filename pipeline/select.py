"""Classify observations first, then select one eligible value per company, year and field."""
from datetime import date
from decimal import Decimal
from urllib.parse import urlparse

import pandas as pd

from .config import COMPANIES, TAGS

FACTORS = {"unit": Decimal(".000001"), "thousand": Decimal(".001"), "million": Decimal(1)}


def full_year(start, end):
    return start == end[:4] + "-01-01" and end == end[:4] + "-12-31"


def from_sec(payload, ticker):
    taxonomy = payload["facts"]["us-gaap"]
    records = []
    report_ends = {}
    for item in taxonomy.values():
        for observations in item["units"].values():
            for x in observations:
                if x["form"] in {"10-K", "10-K/A", "20-F", "20-F/A"} and full_year(x.get("start",""), x["end"]):
                    acc = x["accn"]
                    report_ends[acc] = max(report_ends.get(acc, ""), x["end"])
    for metric, tags in TAGS.items():
        for tag in tags:
            for currency, observations in taxonomy.get(tag, {}).get("units", {}).items():
                for x in observations:
                    if x["end"][:4] not in map(str,range(2020,2026)):
                        continue
                    acc = x["accn"]
                    cik = int(COMPANIES[ticker][2])
                    records.append(dict(ticker=ticker, metric=metric, start=x.get("start",""), end=x["end"],
                        currency=currency,unit="unit",raw_value=str(x["val"]), filed=x["filed"],
                        report_end=report_ends.get(acc,""), label=tag, note=x["form"],
                        source_url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}-index.htm", method="SEC Company Facts"))
    return records


def assess(r, as_of):
    if r["ticker"] not in COMPANIES or r["metric"] not in TAGS:
        raise ValueError("Unknown company or financial field")
    official = urlparse(r["source_url"])
    if official.scheme != "https" or official.hostname != "www.sec.gov" or f"/{int(COMPANIES[r['ticker']][2])}/" not in official.path:
        raise ValueError(f"Verify source URL and CIK: {r['source_url']}")
    for field in ("filed", "end"):
        date.fromisoformat(r[field])
    if r["method"] == "SEC Company Facts" and r["note"] not in {"10-K","10-K/A","20-F","20-F/A"}:
        return "excluded: other form", None
    if not full_year(r["start"], r["end"]):
        return "excluded: partial period", None
    if not (r["end"] <= r["report_end"] <= r["filed"] <= as_of):
        return "excluded: filing date or report period outside cutoff", None
    year = int(r["end"][:4])
    if not 2020 <= year <= 2025 or (year == 2020 and r["metric"] != "revenue"):
        return "excluded: outside scope", None
    if r["currency"] != COMPANIES[r["ticker"]][3] or r["unit"] not in FACTORS:
        return "excluded: currency or unit", None
    amount = Decimal(str(r["raw_value"])) * FACTORS[r["unit"]]
    if not amount.is_finite():
        raise ValueError("Non-finite raw amount")
    if r["method"] == "Reviewed statement" and r["metric"] in ("cost_of_revenue","research_and_development"):
        # The manual mapping uses the printed expense sign of each statement.
        amount = abs(amount)
    if r["ticker"] == "NIO" and r["label"] == "Revenues" and "0001104659-24-044923" in r["source_url"]:
        return "excluded: related-party revenue, FY2023 Form 20-F note F-57", float(amount)
    return "eligible", float(amount)


def classify(rows, as_of):
    frame = pd.DataFrame(rows)
    if frame.empty:
        raise ValueError("No source observations")
    frame["year"] = frame.end.str[:4].astype(int)
    frame[["decision", "amount_m"]] = [assess(r, as_of) for r in rows]
    frame["reviewed"] = frame.method.eq("Reviewed statement")
    frame["id"] = range(1,len(frame)+1)
    eligible = frame.loc[frame.decision.eq("eligible")]
    for _, candidates in eligible.groupby(["ticker","year","metric"], sort=False):
        pool = candidates[candidates.reviewed] if candidates.reviewed.any() else candidates
        latest = pool[pool.filed.eq(pool.filed.max())]
        # Prefer the precision and scope checked against the actual statement on a filing-date tie.
        best = latest[latest.reviewed] if latest.reviewed.any() else latest
        if best.amount_m.nunique() > 1:
            raise ValueError(f"Conflicting same-date figures require statement review: {best.iloc[0].to_dict()}")
        selected = best.sort_values(["source_url","label","id"]).index[0]
        frame.loc[candidates.index,"decision"] = "earlier filing or duplicate disclosure"
        frame.loc[selected,"decision"] = "selected: reviewed statement preferred; latest within preferred source"
    return frame
