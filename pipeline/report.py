"""Publish the same evidence tables and text to the website and the Markdown report."""
from .config import COMPANIES, DEFINITIONS

CASES = [
    ("XPEV","Can rapid sales growth close an operating loss?",
     ["growth","operating_margin","ocf_ratio"],
     "Operating margin measures how much revenue remains after operating expenses. Cash from operations also reflects collection and payment timing.",
     "Annual aggregates cannot isolate the effects of volume, vehicles sold, pricing or individual contracts."),
    ("LI","Did net profit and cash generation move together?",
     ["growth","net_margin","operating_margin","ocf_ratio"],
     "Net income includes non-operating items and accruals. The cash measure captures a different part of the business cycle.",
     "Explaining the gap requires a working-capital bridge and the non-operating items in the income statement."),
    ("NIO","How did cash generation change during a run of losses?",
     ["growth","operating_margin","net_margin","ocf_ratio"],
     "A company can collect more operating cash than it pays out during a year while reporting an accounting loss.",
     "One year of operating cash inflow cannot establish that future cash flows will stay positive."),
    ("TSLA","How did R&D spending change relative to sales?",
     ["growth","rd_ratio","operating_margin"],
     "R&D intensity measures the share of current revenue absorbed by research expense. Both spending and the revenue denominator affect it.",
     "Tesla consolidates energy, services and automotive activities. This ratio cannot isolate vehicle research or measure its eventual return.")
]


def write_report(snapshot, path):
    lookup = {(r["ticker"],r["year"]):r for r in snapshot["annual"]}
    facts = {(r["ticker"],r["year"],r["metric"]):r for r in snapshot["facts"]}
    cases = []
    for ticker,question,metrics,interpretation,limit in CASES:
        a,b = (lookup[ticker,y] for y in (2024,2025))
        required = {(ticker,y,"research_and_development") for y in (2024,2025)} if ticker=="TSLA" else set()
        if any(r[m] is None for r in (a,b) for m in metrics) or not required <= facts.keys():
            continue
        def delta(m):
            return f"{100*(b[m]-a[m]):+.2f} percentage points"
        def movement(before, after):
            return "rose" if after > before else "fell" if after < before else "was unchanged"
        if ticker=="XPEV":
            outcome = "still recorded an operating loss" if b["operating_margin"] < 0 else "reached operating break-even or better"
            answer = f"Revenue {movement(a['revenue'], b['revenue'])} and operating margin {movement(a['operating_margin'], b['operating_margin'])}, while XPeng {outcome} in FY2025."
            title = f"XPeng posted {b['growth']:.1%} revenue growth"
            evidence = f"Its operating margin changed by {delta('operating_margin')} to {b['operating_margin']:.2%}. Operating cash flow per unit of revenue reached {b['ocf_ratio']:.2%}."
        elif ticker=="LI":
            profit = [facts[ticker,y,"net_income"]["amount_m"] for y in (2024,2025)]
            cash = [r["operating_cash_flow"] for r in (a,b)]
            answer = f"Net income {movement(*profit)} and operating cash flow {movement(*cash)}, ending FY2025 at RMB {profit[1]/1000:.2f} billion and RMB {cash[1]/1000:.2f} billion respectively."
            title = f"Li Auto recorded a {b['net_margin']:.2%} net margin"
            evidence = f"Operating margin was {b['operating_margin']:.2%} and operating cash flow was {b['ocf_ratio']:.2%} of revenue. Sales changed by {b['growth']:.2%} over the year."
        elif ticker=="NIO":
            answer = f"Operating cash flow moved from RMB {a['operating_cash_flow']/1000:.2f} billion to RMB {b['operating_cash_flow']/1000:.2f} billion while NIO recorded a {b['net_margin']:.2%} net margin in FY2025."
            title = f"NIO generated operating cash flow equal to {b['ocf_ratio']:.2%} of sales"
            run = next((r["years"] for r in snapshot["streaks"] if r["ticker"]=="NIO" and r["last_year"]==2025 and r["metric"]=="net_income"),0)
            evidence = f"Cash flow as a share of sales changed by {delta('ocf_ratio')}. Net margin stood at {b['net_margin']:.2%}, with {run} consecutive loss years through 2025 in this sample."
        else:
            title = f"Tesla spent {b['rd_ratio']:.2%} of revenue on R&D"
            old,new = (facts[ticker,y,"research_and_development"]["amount_m"]/1000 for y in (2024,2025))
            answer = f"R&D spending {movement(old,new)} and revenue {movement(a['revenue'],b['revenue'])}, with R&D taking {b['rd_ratio']:.2%} of sales compared with {a['rd_ratio']:.2%} a year earlier."
            evidence = f"Research expense moved from USD {old:.3f} billion to USD {new:.3f} billion as revenue changed by {b['growth']:.2%}. R&D intensity changed by {delta('rd_ratio')}."
        # Include the older net-income observations used by the NIO loss streak.
        filings = {(r["report_end"],r["url"]) for r in snapshot["facts"] if r["ticker"] == ticker
                   and (2023 <= r["year"] <= 2025 or (ticker == "NIO" and r["metric"] == "net_income"))}
        form = "10-K" if ticker == "TSLA" else "20-F"
        sources = [dict(label=f"{COMPANIES[ticker][0]} FY{end[:4]} Form {form}",url=url)
                   for end,url in sorted(filings,reverse=True)]
        cases.append(dict(ticker=ticker,question=question,answer=answer,title=title,evidence=evidence,interpretation=interpretation,
                          limitation=limit,metrics=metrics,years=[2024,2025],sources=sources))
    snapshot["findings"] = cases
    report = ["# EV Financial Analytics", "", "## Growth, margins and cash generation", "",
        f"Annual US GAAP consolidated figures for four EV manufacturers, FY2021–2025. Disclosure cutoff {snapshot['as_of']}. The paired observations below compare FY2024 with FY2025. Percentage-point changes use unrounded ratios.", ""]
    for case in cases:
        ticker = case["ticker"]
        report.extend([f"## {case['title']}","",case["question"],"",case["answer"],"",case["evidence"],"",
                       "| Metric | FY2024 | FY2025 |","|---|---:|---:|"])
        for m in case["metrics"]:
            report.append(f"| {DEFINITIONS[m][0]} | {lookup[ticker,2024][m]:.2%} | {lookup[ticker,2025][m]:.2%} |")
        report.extend(["",case["interpretation"],"",f"**Limit.** {case['limitation']}","",
                       " ".join(f"[{s['label']}]({s['url']})" for s in case["sources"]),""])
    if not cases:
        report.append("The available disclosures do not support the paired-year case studies at this cutoff.")
    report.extend(["## Calculation basis","","Growth uses adjacent full years and a positive revenue base. Profit, research expense and operating cash flow ratios use consolidated revenue. Net income includes noncontrolling interests. The underlying amounts retain their reporting currencies. No FX conversion is applied.",
                   "", "The machine-readable input amounts, source dates and statement captions appear in Data & Sources. The four-company sample and five-year window support descriptive comparisons only."])
    path.write_text("\n".join(report)+"\n")
