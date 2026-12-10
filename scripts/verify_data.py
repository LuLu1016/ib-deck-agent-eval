"""Automatic data checks + a short manual spot-check sheet.

1. Self-consistency: for each completed fiscal year inside the quarterly window, the four
   derived quarters must sum to the reported annual figure (tests the YTD differencing).
2. Writes data/clean/spot_check.csv: a few numbers per company with a direct link to the
   SEC filing, for a quick human glance.
"""
import csv
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
fin = json.loads((ROOT / "data" / "clean" / "financials.json").read_text())
tickers = json.loads((ROOT / "data" / "raw" / "tickers.json").read_text())


def near(a, b, days_tol=10):
    return abs((date.fromisoformat(a) - date.fromisoformat(b)).days) <= days_tol


fails, checks = [], 0
for tk, c in fin["companies"].items():
    qs = c["quarters"]
    for fy in c["annual"]:
        end = fy["fiscal_year_end"]
        idx = [i for i, q in enumerate(qs) if near(q["period_end"], end)]
        if not idx or idx[0] < 3:
            continue
        four = qs[idx[0] - 3: idx[0] + 1]
        for k in ["revenue", "operating_income", "net_income", "operating_cash_flow"]:
            if fy[k] is None or any(q[k] is None for q in four):
                continue
            checks += 1
            s = sum(q[k] for q in four)
            if abs(s - fy[k]) > max(1e6, abs(fy[k]) * 0.001):
                fails.append(f"{tk} FY{end} {k}: quarters {s/1e6:.1f} vs annual {fy[k]/1e6:.1f}")
print(f"Self-consistency: {checks} checks, {len(fails)} failures")
for f in fails:
    print("  FAIL", f)

# manual spot-check sheet: latest-quarter revenue, D&A, debt, shares per company
raw_dir = ROOT / "data" / "raw"
rows = []
for tk, c in fin["companies"].items():
    raw = json.loads((raw_dir / f"{tk}.json").read_text())["facts"]["us-gaap"]
    q = c["quarters"][-1]
    # find accession of the latest 10-Q/10-K that reported revenue for this period
    accn = None
    for tag in ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"]:
        for u in raw.get(tag, {}).get("units", {}).values():
            for f in u:
                if f["end"] == q["period_end"]:
                    accn = f["accn"]
        if accn:
            break
    cik = tickers[tk]
    link = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/" if accn else ""
    b = c["balance"]
    for label, val, where in [
        (f"Revenue, quarter ending {q['period_end']}", q["revenue"], "Income statement, 3 months column"),
        (f"D&A, quarter ending {q['period_end']}", q["depreciation_amortization"],
         "Cash flow statement (YTD minus prior YTD) or D&A note"),
        (f"Total debt as of {b['as_of']}", b["total_debt"], "Balance sheet, current + long-term debt"),
        (f"Shares outstanding ({b['shares_as_of']})", b["shares_outstanding"], "Cover page, or EPS note if multi-class"),
    ]:
        rows.append({"ticker": tk, "item": label, "value_millions": round(val / 1e6, 1),
                     "where_to_look": where, "filing_link": link, "ok? (y/n)": ""})

out = ROOT / "data" / "clean" / "spot_check.csv"
with out.open("w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"Spot-check sheet: {len(rows)} rows -> {out.relative_to(ROOT)}")
