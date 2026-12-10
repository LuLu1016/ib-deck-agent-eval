"""Build a clean, frozen financial dataset from SEC XBRL companyfacts.

Output: data/clean/financials.json
  per ticker:
    quarters: list of {end, fiscal_label, revenue, operating_income, net_income,
                       operating_cash_flow, depreciation_amortization, ebitda}
    annual:   same fields, by fiscal year
    balance:  latest cash, total_debt, shares_outstanding (+ as-of dates, source tags)
    ltm:      sum of last 4 quarters for each flow metric

Definitions used throughout the eval (stated to the models in the system prompt):
  EBITDA = operating income + depreciation & amortization
  EV     = market cap + total debt - cash and cash equivalents
  LTM    = sum of the four most recent fiscal quarters
"""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "clean"

COMPANIES = {
    "software": ["ASAN", "BOX", "DOCU", "FRSH", "FIVN"],
    "semiconductors": ["CRUS", "SYNA", "MTSI", "RMBS", "SLAB"],
}

FLOW_TAGS = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
                "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "operating_income": ["OperatingIncomeLoss"],
    "net_income": ["NetIncomeLoss"],
    "operating_cash_flow": ["NetCashProvidedByUsedInOperatingActivities"],
}
DA_COMBINED = ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization",
               "DepreciationAmortizationAndAccretionNet"]
DA_PARTS = (["Depreciation"], ["AmortizationOfIntangibleAssets"])
CASH_TAGS = ["CashAndCashEquivalentsAtCarryingValue"]
DEBT_TAGS = ["LongTermDebtNoncurrent", "LongTermDebtCurrent", "ConvertibleDebtNoncurrent",
             "ConvertibleNotesPayable", "ConvertibleNotesPayableCurrent", "ConvertibleDebtCurrent"]
DEBT_TOTAL_TAGS = ["LongTermDebt"]  # already includes current portion when present


def days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def facts(g, tag):
    """All USD facts for a tag from 10-Q/10-K, de-duplicated by (start, end), latest filing wins."""
    if tag not in g:
        return {}
    best = {}
    for unit, rows in g[tag]["units"].items():
        if unit != "USD":
            continue
        for f in rows:
            if f.get("form") not in ("10-Q", "10-K", "10-Q/A", "10-K/A"):
                continue
            key = (f.get("start"), f["end"])
            if key not in best or f["filed"] > best[key]["filed"]:
                best[key] = f
    return best


def quarterly_series(g, tags):
    """Derive 3-month values per quarter end, differencing YTD figures when needed."""
    merged = {}
    for t in tags:  # earlier tags take priority
        for k, f in facts(g, t).items():
            merged.setdefault(k, f)
    durations = {}
    for (start, end), f in merged.items():
        if start is None:
            continue
        durations[(start, end)] = (days(start, end), f["val"])
    q = {}
    # direct 3-month facts
    for (start, end), (d, v) in durations.items():
        if 80 <= d <= 100:
            q[end] = v
    # differencing: YTD(end) - YTD(previous quarter end) with same start
    by_start = {}
    for (start, end), (d, v) in durations.items():
        if d >= 80:
            by_start.setdefault(start, []).append((end, d, v))
    for start, rows in by_start.items():
        rows.sort()
        for i in range(1, len(rows)):
            end, d, v = rows[i]
            pend, pd, pv = rows[i - 1]
            if end not in q and 80 <= d - pd <= 100:
                q[end] = v - pv
    return q


def annual_series(g, tags):
    out = {}
    for t in tags:
        for (start, end), f in facts(g, t).items():
            if start and 350 <= days(start, end) <= 380 and f.get("fp") == "FY":
                out.setdefault(end, f["val"])
    return out


def latest_instant(g, tags):
    best = None
    for t in tags:
        for (start, end), f in facts(g, t).items():
            if start is None and (best is None or end > best[0]):
                best = (end, f["val"], t)
    return best


def instant_on(g, tag, end):
    for (start, e), f in facts(g, tag).items():
        if start is None and e == end:
            return f["val"]
    return None


def build(tk):
    d = json.loads((RAW / f"{tk}.json").read_text())
    g = d["facts"]["us-gaap"]
    dei = d["facts"].get("dei", {})
    notes = []

    series = {k: quarterly_series(g, tags) for k, tags in FLOW_TAGS.items()}
    combined = quarterly_series(g, DA_COMBINED)
    dep = quarterly_series(g, DA_PARTS[0])
    amo = quarterly_series(g, DA_PARTS[1])
    da, used_parts = {}, []
    for e in set(combined) | set(dep):
        if e in combined:
            da[e] = combined[e]
        else:
            da[e] = dep[e] + amo.get(e, 0)
            used_parts.append(e)
    series["depreciation_amortization"] = da
    recent_parts = sorted(e for e in used_parts if e >= "2025-06-01")
    notes.append("D&A source: " + ("combined tag" if not recent_parts else
                 f"Depreciation + AmortizationOfIntangibleAssets for {len(recent_parts)} recent quarters"))

    ends = sorted(set(series["revenue"]) & set(series["operating_income"]))
    ends = [e for e in ends if e >= "2023-01-01"]
    quarters = []
    for e in ends:
        row = {"period_end": e}
        for k in series:
            row[k] = series[k].get(e)
        if row["operating_income"] is not None and row["depreciation_amortization"] is not None:
            row["ebitda"] = row["operating_income"] + row["depreciation_amortization"]
        else:
            row["ebitda"] = None
        quarters.append(row)
    quarters = quarters[-8:]

    annual = []
    ann = {k: annual_series(g, tags) for k, tags in FLOW_TAGS.items()}
    for e in sorted(ann["revenue"])[-3:]:
        row = {"fiscal_year_end": e}
        for k in ann:
            row[k] = ann[k].get(e)
        annual.append(row)

    last4 = quarters[-4:]
    ltm = {"periods": [q["period_end"] for q in last4]}
    for k in ["revenue", "operating_income", "net_income", "operating_cash_flow",
              "depreciation_amortization", "ebitda"]:
        vals = [q[k] for q in last4]
        ltm[k] = sum(vals) if all(v is not None for v in vals) and len(vals) == 4 else None
        if ltm[k] is None:
            notes.append(f"LTM {k} incomplete")

    cash = latest_instant(g, CASH_TAGS)
    bal_date = cash[0]
    total_debt = instant_on(g, DEBT_TOTAL_TAGS[0], bal_date)
    debt_src = "LongTermDebt"
    if total_debt is None:
        parts = {t: instant_on(g, t, bal_date) for t in DEBT_TAGS}
        parts = {t: v for t, v in parts.items() if v is not None}
        total_debt = sum(parts.values())
        debt_src = "+".join(parts) if parts else "none reported (0)"
    notes.append(f"Debt source: {debt_src}")

    sh = None
    if "EntityCommonStockSharesOutstanding" in dei:
        rows = [f for u in dei["EntityCommonStockSharesOutstanding"]["units"].values() for f in u]
        latest = max(rows, key=lambda f: (f["end"], f["filed"]))
        sh = (latest["end"], latest["val"], "dei:EntityCommonStockSharesOutstanding")
    if sh is None or sh[0] < "2026-06-01":
        w = g.get("WeightedAverageNumberOfDilutedSharesOutstanding")
        rows = [f for u in w["units"].values() for f in u if f.get("start")
                and 80 <= days(f["start"], f["end"]) <= 100]
        latest = max(rows, key=lambda f: (f["end"], f["filed"]))
        sh = (latest["end"], latest["val"], "WeightedAverageNumberOfDilutedSharesOutstanding (latest quarter)")
        notes.append("Shares: fallback to diluted weighted average (multi-class or no cover-page count)")

    return {
        "ticker": tk,
        "name": d["entityName"],
        "quarters": quarters,
        "annual": annual,
        "ltm": ltm,
        "balance": {
            "as_of": bal_date,
            "cash_and_equivalents": cash[1],
            "total_debt": total_debt,
            "shares_outstanding": sh[1],
            "shares_as_of": sh[0],
            "shares_source": sh[2],
        },
        "notes": notes,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = {"definitions": __doc__.split("Definitions used")[1].strip(), "companies": {}}
    for ind, tks in COMPANIES.items():
        for tk in tks:
            c = build(tk)
            c["industry"] = ind
            result["companies"][tk] = c
    (OUT / "financials.json").write_text(json.dumps(result, indent=1))
    for tk, c in result["companies"].items():
        l = c["ltm"]
        b = c["balance"]
        fmt = lambda v: "None" if v is None else f"{v/1e6:,.0f}"
        print(f"{tk:5} LTM thru {l['periods'][-1]} rev {fmt(l['revenue'])} ebitda {fmt(l['ebitda'])} "
              f"ni {fmt(l['net_income'])} | cash {fmt(b['cash_and_equivalents'])} debt {fmt(b['total_debt'])} "
              f"sh {b['shares_outstanding']/1e6:,.1f}M | {'; '.join(c['notes'])}")


if __name__ == "__main__":
    sys.exit(main())
