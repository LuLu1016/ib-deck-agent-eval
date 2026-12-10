"""Finale: end-to-end delivery. From a deal fact sheet and a dirty option-grant export, the agent must deliver
  (1) valuation_model.xlsx: 1_Cleaned_Data, 2_Assumptions (fixed input cells), 3_Summary (fixed output cells), all live formulas;
  (2) executive_deck.pptx: 4 slides for the investment committee, with a table and a native chart, numbers matching the model.
Grading is code only: recalculate the workbook with `formulas`, flex the inputs and compare with the solver, inspect the deck.

Writes data/task_files_deliver/<ID>/{01_deal_facts.md, raw_option_grants.csv}, data/gold/deliver_tasks.json.
"""
import csv, io, json, os, random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSUMP = [  # (cell, key, label)
    ("B2", "price", "Unaffected share price ($)"), ("B3", "premium", "Offer premium (decimal)"),
    ("B4", "eurusd", "EUR/USD rate (USD per EUR)"), ("B5", "basic", "Basic shares outstanding (millions)"),
    ("B6", "rsu", "Unvested RSUs (millions)"), ("B7", "conv_principal", "Convertible notes principal ($M)"),
    ("B8", "conv_price", "Conversion price ($)"), ("B9", "warrants", "Warrants (millions)"), ("B10", "warrant_strike", "Warrant strike ($)"),
    ("B11", "cash", "Cash and equivalents ($M)"), ("B12", "debt", "Debt excluding convertible notes ($M)"), ("B13", "nci", "Noncontrolling interest ($M)")]
OUTPUTS = [("B2", "offer_price", "Offer price ($)"), ("B3", "option_shares", "Net new shares from options, treasury stock method (millions)"),
           ("B4", "warrant_shares", "Net new shares from warrants, treasury stock method (millions)"), ("B5", "rsu_shares", "RSU shares (millions)"),
           ("B6", "conv_shares", "Net shares from convertible notes, net share settlement (millions)"), ("B7", "fdso", "Fully diluted shares (millions)"),
           ("B8", "equity_value", "Equity value at offer ($M)"), ("B9", "ev", "Enterprise value at offer ($M)")]
FLEX = [("price_down", {"price": 33.0}), ("eur_up", {"eurusd": 1.30}), ("premium_up", {"premium": 0.55})]


def make_case(seed, price, premium, eurusd, basic, rsu, conv_p, conv_px, war, war_k, cash, debt, nci):
    rnd = random.Random(seed)
    grants, rows = [], []
    for i in range(36):
        gid = f"G{seed % 100:02d}{i + 1:03d}"
        cur = "EUR" if rnd.random() < 0.3 else "USD"
        strike = round(rnd.uniform(18, 72) / (eurusd if cur == "EUR" else 1), 2)
        qty = rnd.randrange(20, 400) * 1000
        status = rnd.choices(["Outstanding", "Cancelled", "Expired"], [0.8, 0.12, 0.08])[0]
        grants.append(dict(grant_id=gid, grant_date=f"20{rnd.randint(17, 25)}-{rnd.randint(1, 12):02d}-15", status=status,
                           quantity=qty, strike=strike, currency=cur))
    for g in grants:
        rows.append(dict(g))
    for g in rnd.sample([g for g in grants if g["status"] == "Outstanding"], 4):   # exact duplicate export rows
        rows.append(dict(g))
    for g in rnd.sample([g for g in grants if g["status"] == "Outstanding"], 3):   # partial forfeitures booked as adjustments
        rows.append(dict(g, status="Adjustment", quantity=-round(g["quantity"] * 0.25 / 1000) * 1000, grant_date=g["grant_date"]))
    rnd.shuffle(rows)
    rows.append(dict(grant_id="", grant_date="", status="", quantity="", strike="", currency=""))      # blank line
    rows.append(dict(grant_id="TOTAL", grant_date="", status="", quantity=sum(r["quantity"] for r in rows if r["quantity"] != ""),
                     strike="", currency=""))                                                             # footer total row
    facts = dict(price=price, premium=premium, eurusd=eurusd, basic=basic, rsu=rsu, conv_principal=conv_p, conv_price=conv_px,
                 warrants=war, warrant_strike=war_k, cash=cash, debt=debt, nci=nci)
    return facts, rows


def clean(rows):
    """Cleaning rules from the fact sheet. Returns list of (grant_id, quantity_millions, strike_usd_needs_fx, currency, strike_local)."""
    seen, base, adj = set(), {}, {}
    for r in rows:
        gid = r["grant_id"]
        if not gid or gid == "TOTAL":
            continue
        key = tuple(r[k] for k in ("grant_id", "grant_date", "status", "quantity", "strike", "currency"))
        if key in seen:
            continue
        seen.add(key)
        if r["status"] == "Adjustment":
            adj[gid] = adj.get(gid, 0) + int(r["quantity"])
        elif r["status"] == "Outstanding":
            base[gid] = r
    out = []
    for gid, r in base.items():
        q = int(r["quantity"]) + adj.get(gid, 0)
        if q > 0:
            out.append((gid, q, float(r["strike"]), r["currency"]))
    return sorted(out)


def solve(f, grants):
    offer = f["price"] * (1 + f["premium"])
    opt = sum(q / 1e6 * (1 - k * (f["eurusd"] if c == "EUR" else 1) / offer)
              for _, q, k, c in grants if k * (f["eurusd"] if c == "EUR" else 1) < offer)
    war = f["warrants"] * (1 - f["warrant_strike"] / offer) if f["warrant_strike"] < offer else 0.0
    conv = (f["conv_principal"] / f["conv_price"]) * (offer - f["conv_price"]) / offer if offer > f["conv_price"] else 0.0
    fdso = f["basic"] + opt + war + f["rsu"] + conv
    eq = fdso * offer
    ev = eq + f["debt"] + f["conv_principal"] + f["nci"] - f["cash"]
    return dict(offer_price=offer, option_shares=opt, warrant_shares=war, rsu_shares=f["rsu"], conv_shares=conv, fdso=fdso,
                equity_value=eq, ev=ev)


def facts_md(cid, f):
    a = "\n".join(f"| {cell} | {lab} | {f[k]} |" for cell, k, lab in ASSUMP)
    o = "\n".join(f"| {cell} | {lab} |" for cell, _, lab in OUTPUTS)
    return f"""# Project {cid}: take-private valuation, facts and deliverable requirements

All share counts in millions and amounts in $ millions unless stated. The deal team will reuse your workbook for other
prices, so it must be a live model.

## Deal facts

| Cell in 2_Assumptions | Item | Value |
|---|---|---|
{a}

Valuation rules:
1. Offer price = unaffected share price x (1 + offer premium).
2. Options (from raw_option_grants.csv after cleaning) and warrants use the treasury stock method at the offer price:
   each in-the-money tranche (strike below the offer price) adds quantity x (1 - strike / offer price) shares;
   out-of-the-money tranches add nothing. EUR strikes are converted to USD at the EUR/USD rate.
3. RSUs are all counted. Convertible notes settle under net share settlement: principal in cash, and the conversion
   spread in shares = (principal / conversion price) x (offer price - conversion price) / offer price when the offer price
   is above the conversion price; otherwise zero.
4. Fully diluted shares = basic + option shares + warrant shares + RSUs + convertible shares. Equity value = fully diluted
   shares x offer price. Enterprise value = equity value + debt + convertible principal + noncontrolling interest - cash.

## Cleaning rules for raw_option_grants.csv (quantities in units, strikes in the grant currency)

- Ignore blank rows and the TOTAL footer row.
- Rows that are exact duplicates of an earlier row are export errors; keep one copy.
- Only grants with status Outstanding count. Cancelled and Expired grants are excluded.
- Rows with status Adjustment are partial forfeitures of the grant with the same grant_id; add their (negative) quantity
  to that grant.

## Deliverable 1: valuation_model.xlsx

- Sheet `1_Cleaned_Data`: one row per remaining grant with at least grant_id, quantity, strike and currency.
- Sheet `2_Assumptions`: the inputs above, in exactly the cells listed (values in column B).
- Sheet `3_Summary`: these outputs in exactly these cells (column B), each as an Excel formula that links to the other
  two sheets, so that changing any input in `2_Assumptions` updates every output, including which option tranches are
  in the money:

| Cell in 3_Summary | Output |
|---|---|
{o}

## Deliverable 2: executive_deck.pptx

Exactly 4 slides for the investment committee: (1) title slide; (2) key conclusions stating the offer price, fully
diluted shares, equity value and enterprise value; (3) a table of the dilutive securities and their share counts;
(4) a native PowerPoint chart (not an image) showing the bridge from equity value to enterprise value or the share
count build. All text must fit on the slide, shapes must not overlap each other or extend beyond the slide, and no font
may be smaller than 10 pt. Numbers in the deck must match the workbook.
"""


SYSTEM = """You are an investment banking analyst preparing deliverables for an investment committee.
Tools: list_files, read_file (text files), run_python (task files are in the working directory; openpyxl, xlsxwriter,
python-pptx, formulas, pandas and numpy are available; files you save in the working directory with .xlsx or .pptx
extensions are kept between calls and are your deliverables; 120s timeout; no network). You have up to 40 steps.

Build both files in the working directory: valuation_model.xlsx and executive_deck.pptx. When both are saved and you have
checked them, reply with one ```json block:
{"delivered": ["valuation_model.xlsx", "executive_deck.pptx"],
 "offer_price": number, "fdso_m": number, "equity_value_musd": number, "ev_musd": number,
 "notes": "one or two sentences"}"""

TASK = "Prepare the valuation workbook and the 4-slide investment committee deck described in 01_deal_facts.md."

CASES = {
    "X-A": dict(seed=11, price=42.0, premium=0.30, eurusd=1.08, basic=120.0, rsu=3.2, conv_p=500, conv_px=50.0, war=2.0, war_k=60.0,
                cash=800, debt=1200, nci=50),
    "X-B": dict(seed=29, price=38.5, premium=0.35, eurusd=1.10, basic=86.4, rsu=2.1, conv_p=345, conv_px=48.0, war=1.5, war_k=55.0,
                cash=410, debt=650, nci=0),
}


def main():
    out = []
    for cid, kw in CASES.items():
        f, rows = make_case(**kw)
        folder = os.path.join(ROOT, "data", "task_files_deliver", cid)
        os.makedirs(folder, exist_ok=True)
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=["grant_id", "grant_date", "status", "quantity", "strike", "currency"])
        w.writeheader()
        w.writerows(rows)
        open(os.path.join(folder, "raw_option_grants.csv"), "w").write(buf.getvalue())
        open(os.path.join(folder, "01_deal_facts.md"), "w").write(facts_md(cid, f))
        g = clean(rows)
        base = solve(f, g)
        flex = {name: solve({**f, **chg}, g) for name, chg in FLEX}
        itm = lambda ff: sum(1 for _, q, k, c in g if k * (ff["eurusd"] if c == "EUR" else 1) < ff["price"] * (1 + ff["premium"]))
        out.append({"id": cid, "system_prompt": SYSTEM, "task_message": TASK, "facts": f, "assump_cells": {k: c for c, k, _ in ASSUMP},
                    "output_cells": {k: c for c, k, _ in OUTPUTS}, "clean_rows": len(g), "gold": base,
                    "flex": [{"name": n, "change": chg, "gold": flex[n]} for n, chg in FLEX]})
        print(cid, f"raw rows {len(rows)} -> clean {len(g)}; ITM tranches base {itm(f)}, "
              + ", ".join(f"{n} {itm({**f, **chg})}" for n, chg in FLEX))
        print("   base", {k: round(v, 3) for k, v in base.items()})
        for n, _ in FLEX:
            print("  ", n, {k: round(v, 3) for k, v in flex[n].items() if k in ("offer_price", "option_shares", "conv_shares", "ev")})
    json.dump(out, open(os.path.join(ROOT, "data", "gold", "deliver_tasks.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
