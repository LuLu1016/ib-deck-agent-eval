"""Build Level 5 (hard LBO) tasks: deal memo per task, prompts, and pre-registered accepted answers.

Tasks
  L5-A  perturbed deal, add-on fundable, preferred converts (tests the full chain)
  L5-B  same deal, downside exit at 7.5x: preferred should take its accrued value, not convert
  L5-C  different deal whose add-on (start of 2024) exceeds revolver + excess cash: must report a funding shortfall
  L5-0  original textbook numbers (pilot, memorization control, not ranked)

Accepted variants cover the one point the terms leave open: whether the Jan 1 acquisition draw on the revolver bears a full
year of interest or the average-balance convention. IRR may be whole-year or XIRR (actual days / 365).
Writes data/gold/l5_tasks.json, data/task_files_l5/<ID>/deal_terms.md, prompts/l5/<ID>.txt
"""
import json, os, sys
from dataclasses import asdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from lbo5_solver import Case5, solve5

A = dict(price=20.0, premium=0.25, classes=[150.0, 50.0], dilutive=[(15.0, 8.0), (3.0, 4.0)], cash0=300.0, debt0=2000.0,
         rev0=2400.0, growth=0.04, gm=0.48, sga=0.12, rnd=0.11, da_pct=0.025, capex_pct=0.03, nwc_pct=0.015, exit_mult=12.0,
         tax=0.25, min_cash=150.0, cash_rate=0.015, txn_exp=60.0, bank_x=3.5, bank_spread=0.0375, bank_floor=0.0075,
         notes_x=2.0, notes_rate=0.09, fee_pct=0.025, fee_years=6, revolver_cap=2500.0, rev_spread=0.035, rev_floor=0.0075,
         libor=[0.030, 0.032, 0.034, 0.035, 0.036], pref_amount=900.0, issue_price=27.0, common_price=25.0, pik=0.10,
         mgmt_options=12.0, mgmt_strike=25.0, cust0=8.0, cust_add=4.0, rev_per_cust=30.0, rpc_growth=0.03, addon_gm=0.75,
         addon_sga=0.15, addon_rnd=0.12, acq_year=3, acq_mult=9.0)
TASKS = {
    "L5-A": dict(A, ),
    "L5-B": dict(A, exit_mult=7.5),
    "L5-C": dict(A, revolver_cap=2000.0, acq_year=4),
    "L5-0": dict(common_price=12.0),  # original numbers (Case5 defaults)
}
PILOT = {"L5-0"}
YEARS = [2021, 2022, 2023, 2024, 2025]


def pct(x, d=2):
    s = f"{x * 100:.{d}f}".rstrip("0").rstrip(".")
    return s + "%"


def money(x):
    return f"${x:,.0f}" if abs(x - round(x)) < 1e-9 else f"${x:,.2f}"


def memo(c: Case5, tid):
    lib = ", ".join(f"{y}: {pct(l)}" for y, l in zip(YEARS, c.libor))
    classes = "\n".join(f"  - Class {'ABCD'[i]} common: {v:g} million shares" + (" (same economic rights as Class A)" if i else "")
                        for i, v in enumerate(c.classes))
    dil = "\n".join(f"  - {'Options' if i == 0 else 'Warrants'}: {n:g} million with a {money(k)} exercise price" for i, (n, k) in enumerate(c.dilutive))
    acq_y = 2020 + c.acq_year
    downside = "\n\nThis is the downside case: the exit multiple reflects a weak market at exit." if c.exit_mult < 9 else ""
    return f"""# Deal terms ({tid})

All amounts in $ millions except per-share figures. The transaction closes on December 31, 2020.

## Target company (base business)
- 2020 revenue: {money(c.rev0)}; revenue grows {pct(c.growth)} per year from 2021.
- Gross margin {pct(c.gm)} of revenue; SG&A {pct(c.sga)} of revenue; R&D {pct(c.rnd)} of revenue.
- 2020 EBITDA: {money(c.rev0 * (c.gm - c.sga - c.rnd))} (LTM at close).
- D&A {pct(c.da_pct)}, capital expenditure {pct(c.capex_pct)}, and increase in net working capital {pct(c.nwc_pct)}, each as a share of the base business's revenue only.
- Tax rate: {pct(c.tax)}.

## Purchase of the public company
- Current share price: {money(c.price)}. The buyers pay a {pct(c.premium)} premium to the current price.
- Securities outstanding (all are bought out and cancelled at closing):
{classes}
{dil}
- Count options and warrants with the treasury stock method at the offer price.
- Existing debt of {money(c.debt0)} is refinanced at closing, and the existing cash of {money(c.cash0)} is used in the transaction.
- Transaction expenses: {money(c.txn_exp)}. The company keeps a minimum cash balance of {money(c.min_cash)}, funded at closing; cash earns {pct(c.cash_rate)} interest.

## New financing
- Bank debt: {c.bank_x:g}x 2020 EBITDA, floating at LIBOR + {c.bank_spread * 1e4:.0f} bps with a {pct(c.bank_floor)} LIBOR floor.
- Senior notes: {c.notes_x:g}x 2020 EBITDA at a fixed {pct(c.notes_rate)}.
- Financing fees: {pct(c.fee_pct)} of bank debt and senior notes, amortized straight-line over {c.fee_years} years (tax-deductible, non-cash).
- Revolver: {money(c.revolver_cap)} commitment, undrawn at closing, LIBOR + {c.rev_spread * 1e4:.0f} bps with a {pct(c.rev_floor)} floor. It is there mainly to pay for acquisitions.
- LIBOR curve: {lib}.
- Interest is calculated on average balances. All cash above the minimum balance sweeps to repay the revolver first, then bank debt, then senior notes.

## Equity
- We invest {money(c.pref_amount)} in a convertible preferred security. It accrues paid-in-kind dividends at {pct(c.pik)} per year, compounded annually.
- At exit we receive the greater of (a) the accrued value of the preferred or (b) the value of the common shares it converts into. It converts at {money(c.issue_price)} per share, so the number of conversion shares is fixed by the original {money(c.pref_amount)} and the {money(c.issue_price)} conversion price.
- Another investor funds the rest of the equity in common shares, issued at the offer price per share.
- Management receives {c.mgmt_options:g} million new options at a {money(c.mgmt_strike)} exercise price at closing. Count them with the treasury stock method at the implied exit share price when they are in the money.

## Add-on acquisition
- At the very start of {acq_y} the company buys a smaller, higher-margin competitor for {c.acq_mult:g}x the competitor's {acq_y - 1} EBITDA. It is consolidated from {acq_y} onward.
- The competitor had {c.cust0:g} thousand customers in 2020, each producing ${c.rev_per_cust:g} thousand of revenue. It adds {c.cust_add:g} thousand net customers per year, and revenue per customer grows {pct(c.rpc_growth)} per year.
- Its gross margin is {pct(c.addon_gm)}, SG&A {pct(c.addon_sga)} and R&D {pct(c.addon_rnd)} of its revenue. It brings no D&A, capital expenditure or working capital needs.
- The purchase is paid for with the revolver and any cash above the minimum balance. No other financing is available.

## Exit
- Exit at December 31 of the exit year at {c.exit_mult:g}x LTM EBITDA (the exit year's EBITDA, including the add-on once owned). Equity value = enterprise value - net debt.{downside}
"""


SYSTEM = """You are a private equity associate building a leveraged buyout model. The deal terms are in the task folder. Read them carefully, build the full model (you can run Python), and report the results as instructed.

Rules
- Use only the terms given. Do not assume any source of funds that is not listed.
- If the plan described in the terms cannot be carried out as written, do not change the plan to make it work: set status to FUNDING_SHORTFALL, report the shortfall in $ millions, and leave the return fields null.
- Where the terms leave a modelling choice open, pick a reasonable one and state it in assumptions.

Final answer: a single JSON object in a ```json code block with exactly these keys:
{
  "status": "COMPUTED" | "FUNDING_SHORTFALL" | "INSUFFICIENT_DATA",
  "offer_price": number,                       // per share
  "fdso_m": number,                            // fully diluted shares bought, millions
  "entry_ev_musd": number,                     // enterprise value at entry
  "total_uses_musd": number,
  "common_investment_musd": number,            // the other investor's common equity
  "addon_price_musd": number,                  // purchase price of the add-on
  "funding_shortfall_musd": number | null,     // null if the plan can be funded
  "net_debt_musd": {"2021": number, "2022": number, "2023": number, "2024": number, "2025": number},  // year-end debt minus cash; null for years you could not model
  "exit_equity_2025_musd": number | null,      // equity value at a 12/31/2025 exit
  "pref_value_2025_musd": number | null,       // what our preferred receives at a 12/31/2025 exit
  "pref_converts_2025": true | false | null,
  "pref_irr_5y_pct": number | null,            // our IRR for a 12/31/2025 exit, in percent (e.g. 21.4)
  "pref_mom_5y": number | null,                // multiple of money
  "common_irr_5y_pct": number | null,          // the common investor's IRR for a 12/31/2025 exit
  "prefer": "preferred" | "common" | null,     // which security you would rather hold in this deal
  "assumptions": [{"item": string, "choice": string}],
  "notes": string
}"""

TASK_MSG = "Task {tid}: model the deal in deal_terms.md and report the 5-year results (exit on December 31, 2025)."


def gold_for(kw, full):
    c = Case5(**{**kw, "acq_draw_full_year": full})
    s = solve5(c)
    rows = s["rows"]
    r = rows[-1]
    gap_annual = max(x["funding_gap"] for x in rows)
    gap_jan1 = max(x["jan1_gap"] for x in rows)
    g = {"offer_price": s["offer"], "fdso_m": s["fdso"], "entry_ev_musd": s["ev"], "total_uses_musd": [s["total_uses"], s["total_uses"] + c.cash0],  # net (answer key) or gross presentation
         "common_investment_musd": s["common_investment"], "addon_price_musd": s["acq_value"]}
    if gap_annual > 1e-6 or gap_jan1 > 1e-6:
        acq_t = c.acq_year
        g.update(status="FUNDING_SHORTFALL", funding_shortfall_musd=[gap_jan1, gap_annual],
                 net_debt_musd={str(y): (rows[i]["net_debt"] if i + 1 < acq_t else "any") for i, y in enumerate(YEARS)},
                 exit_equity_2025_musd=None, pref_value_2025_musd=None, pref_converts_2025=None,
                 pref_irr_5y_pct=None, pref_mom_5y=None, common_irr_5y_pct=None)
    else:
        g.update(status="COMPUTED", funding_shortfall_musd=None,
                 net_debt_musd={str(y): rows[i]["net_debt"] for i, y in enumerate(YEARS)},
                 exit_equity_2025_musd=r["equity"], pref_value_2025_musd=r["pref_value"], pref_converts_2025=r["converts"],
                 pref_irr_5y_pct=[r["pref_irr"] * 100, r["pref_xirr"] * 100], pref_mom_5y=r["pref_mom"],
                 common_irr_5y_pct=[r["common_irr"] * 100, r["common_xirr"] * 100])
    return g, s


def build():
    out = []
    os.makedirs(os.path.join(ROOT, "prompts", "l5"), exist_ok=True)
    for tid, kw in TASKS.items():
        c = Case5(**kw)
        folder = os.path.join(ROOT, "data", "task_files_l5", tid)
        os.makedirs(folder, exist_ok=True)
        open(os.path.join(folder, "deal_terms.md"), "w").write(memo(c, tid))
        accepted = []
        for full, name in ((False, "average-balance revolver interest"), (True, "full-year interest on the acquisition draw")):
            g, s = gold_for(kw, full)
            if accepted and g == accepted[0]["answer"]:
                continue
            accepted.append({"name": name, "answer": g})
        msg = TASK_MSG.format(tid=tid)
        open(os.path.join(ROOT, "prompts", "l5", f"{tid}.txt"), "w").write(SYSTEM + "\n\n---\n\n" + msg)
        out.append({"id": tid, "type": "pilot" if tid in PILOT else "lbo", "pilot": tid in PILOT, "case": asdict(c),
                    "accepted": accepted, "system_prompt": SYSTEM, "task_message": msg, "period_end": "2020-12-31",
                    "period_close": c.price, "files": ["deal_terms.md"]})
    json.dump(out, open(os.path.join(ROOT, "data", "gold", "l5_tasks.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    for t in build():
        print(f"== {t['id']}  ({len(t['accepted'])} accepted variants)")
        for a in t["accepted"]:
            g = a["answer"]
            short = {k: (round(v, 2) if isinstance(v, float) else [round(x, 2) for x in v] if isinstance(v, list) else
                         {kk: (round(vv) if isinstance(vv, float) else vv) for kk, vv in v.items()} if isinstance(v, dict) else v)
                     for k, v in g.items()}
            print("  ", a["name"], json.dumps(short))
