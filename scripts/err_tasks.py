"""Error-hunt tasks: an LBO workbook (formulas only) built to a written spec, with planted bugs.
The agent must find every bug (cell address), and give the corrected sponsor IRR / MOIC.

Writes data/task_files_err/<ID>/{lbo_model.xlsx, 01_model_spec.md}, data/gold/err_tasks.json.
Gold: the clean workbook evaluated with the `formulas` package, cross-checked against a plain-Python mirror.
"""
import json, os, re, shutil, tempfile
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = list(range(2026, 2033))            # projection years, columns C..I on annual sheets
YC = {y: L(3 + i) for i, y in enumerate(YEARS)}
PREV = {y: L(2 + i) for i, y in enumerate(YEARS)}  # previous column (B = 2025 / closing)

A = dict(ebitda0=250, mult=11.0, fee=0.02, tlb_x=4.5, tlb_r=0.08, amort=0.01, notes_x=1.5, notes_r=0.10, tax=0.25,
         da=0.04, capex=0.05, nwc=0.10, min_cash=50, cash0=50, exit_mult=11.0, exit_year=2030,
         seg0={"Payments": 600, "Lending": 400, "Advisory": 250},
         growth={"Payments": [.09, .08, .08, .07, .07, .06, .06], "Lending": [.05, .05, .04, .04, .04, .03, .03],
                 "Advisory": [.03, .03, .02, .02, .02, .02, .02]},
         margin=[.200, .205, .210, .215, .220, .220, .220], season=[.22, .24, .25, .29])
SEGS = list(A["seg0"])
BLUE = Font(color="0000FF")
HDR = Font(bold=True)
FILL = PatternFill("solid", fgColor="DDEBF7")


def qcol(y, q):  # quarterly sheet column for year y, quarter q (1..4): C.. for 2026Q1
    return L(3 + 4 * (y - 2026) + (q - 1))


def build(bugs=()):
    """Return an openpyxl Workbook. `bugs` is a set of bug ids applied while writing formulas."""
    b = set(bugs)
    wb = Workbook()
    a = wb.active
    a.title = "Assumptions"
    rows = [("Entry LTM EBITDA (FY2025)", A["ebitda0"]), ("Entry EV / EBITDA multiple", A["mult"]),
            ("Transaction fees, % of entry EV", A["fee"]), ("Term Loan B, x entry EBITDA", A["tlb_x"]),
            ("Term Loan B interest rate", A["tlb_r"]), ("TLB mandatory amortization, % of original principal per year", A["amort"]),
            ("Senior Notes, x entry EBITDA", A["notes_x"]), ("Senior Notes interest rate", A["notes_r"]),
            ("Cash tax rate", A["tax"]), ("D&A, % of revenue", A["da"]), ("Capex, % of revenue", A["capex"]),
            ("Net working capital investment, % of revenue increase", A["nwc"]), ("Minimum cash balance", A["min_cash"]),
            ("Opening cash at close", A["cash0"]), ("Exit EV / EBITDA multiple", A["exit_mult"]), ("Exit year (Dec 31)", A["exit_year"])]
    a["A1"], a["A1"].font = "Halyard Payments LBO: assumptions ($ millions)", HDR
    for i, (lab, v) in enumerate(rows, start=3):
        a[f"A{i}"], a[f"B{i}"] = lab, v
        a[f"B{i}"].font = BLUE
    # B3 ebitda0 B4 mult B5 fee B6 tlb_x B7 tlb_r B8 amort B9 notes_x B10 notes_r B11 tax B12 da B13 capex B14 nwc
    # B15 min_cash B16 cash0 B17 exit_mult B18 exit_year
    a["A20"], a["A20"].font = "Segment revenue FY2025 and annual growth", HDR
    for j, y in enumerate(YEARS):
        a[f"{YC[y]}20"] = y
    for k, s in enumerate(SEGS):
        r = 21 + k
        a[f"A{r}"], a[f"B{r}"] = s, A["seg0"][s]
        a[f"B{r}"].font = BLUE
        for j, y in enumerate(YEARS):
            a[f"{YC[y]}{r}"] = A["growth"][s][j]
            a[f"{YC[y]}{r}"].font = BLUE
    a["A25"] = "EBITDA margin"
    for j, y in enumerate(YEARS):
        a[f"{YC[y]}25"] = A["margin"][j]
        a[f"{YC[y]}25"].font = BLUE
    a["A27"] = "Quarterly seasonality (share of annual revenue), Q1..Q4"
    season = list(A["season"])
    if "season_sum" in b:
        season[3] = 0.31
    for q in range(4):
        a[f"{L(2 + q)}27"] = season[q]
        a[f"{L(2 + q)}27"].font = BLUE

    # Sources and uses
    su = wb.create_sheet("Sources_Uses")
    su["A1"], su["A1"].font = "Sources and uses at close, Dec 31, 2025", HDR
    su["A3"], su["B3"] = "Entry enterprise value", "=Assumptions!B3*Assumptions!B4"
    su["A4"], su["B4"] = "Transaction fees", ("=(B7+B8)*Assumptions!B5" if "fee_base" in b else "=B3*Assumptions!B5")
    su["A5"], su["B5"] = "Total uses", "=B3+B4"
    su["A7"], su["B7"] = "Term Loan B", "=Assumptions!B3*Assumptions!B6"
    su["A8"], su["B8"] = "Senior Notes", "=Assumptions!B3*Assumptions!B9"
    su["A9"], su["B9"] = "Sponsor equity", "=B5-B7-B8"
    su["A10"], su["B10"] = "Total sources", "=SUM(B7:B9)"

    # Quarterly revenue build
    rq = wb.create_sheet("Revenue_Q")
    rq["A1"], rq["A1"].font = "Quarterly revenue and EBITDA build", HDR
    rq["A2"], rq["A3"] = "Fiscal year", "Quarter"
    for y in YEARS:
        for q in range(1, 5):
            c = qcol(y, q)
            rq[f"{c}2"], rq[f"{c}3"] = y, f"Q{q}"
    for k, s in enumerate(SEGS):
        r = 5 + k
        rq[f"A{r}"] = f"{s} revenue"
        for y in YEARS:
            for q in range(1, 5):
                season_cell = f"Assumptions!${L(1 + q)}$27"
                rq[f"{qcol(y, q)}{r}"] = f"=Operating!{YC[y]}{4 + k}*{season_cell}"
    rq["A8"] = "Total revenue"
    rq["A10"] = "EBITDA"
    for y in YEARS:
        for q in range(1, 5):
            c = qcol(y, q)
            rq[f"{c}8"] = f"=SUM({c}5:{c}7)"
            my = y + 1 if ("q_margin" in b and y == 2028 and q == 3) else y
            rq[f"{c}10"] = f"={c}8*Assumptions!{YC[my]}$25"

    # Operating model (annual)
    op = wb.create_sheet("Operating")
    op["A1"], op["A1"].font = "Annual operating model and free cash flow", HDR
    op["B2"] = 2025
    for y in YEARS:
        op[f"{YC[y]}2"] = y
    labels = {4: "Payments revenue", 5: "Lending revenue", 6: "Advisory revenue", 7: "Total revenue", 8: "EBITDA",
              9: "D&A", 10: "EBIT", 11: "Interest expense", 12: "Pre-tax income", 13: "Cash taxes", 14: "Net income",
              16: "Capex", 17: "Investment in net working capital", 18: "Free cash flow before debt repayment"}
    for r, lab in labels.items():
        op[f"A{r}"] = lab
    for k in range(3):
        op[f"B{4 + k}"] = f"=Assumptions!B{21 + k}"
    op["B7"], op["B8"] = "=SUM(B4:B6)", "=Assumptions!B3"
    for y in YEARS:
        c, p = YC[y], PREV[y]
        for k in range(3):
            op[f"{c}{4 + k}"] = f"={p}{4 + k}*(1+Assumptions!{c}{21 + k})"
        q1, q4 = qcol(y, 1), qcol(y, 4)
        q3 = qcol(y, 3)
        op[f"{c}7"] = f"=SUM(Revenue_Q!{q1}8:{q3 if ('sum_range' in b and y == 2030) else q4}8)"
        op[f"{c}8"] = f"=SUM(Revenue_Q!{q1}10:{q4}10)"
        op[f"{c}9"] = f"={c}7*Assumptions!$B$12"
        op[f"{c}10"] = f"={c}8-{c}9"
        op[f"{c}11"] = f"=Debt!{c}8+Debt!{c}12"
        op[f"{c}12"] = f"={c}10-{c}11"
        op[f"{c}13"] = (f"=MAX(0,{c}10*Assumptions!$B$11)" if ("tax_ebit" in b and y == 2028)
                        else f"=MAX(0,{c}12*Assumptions!$B$11)")
        op[f"{c}14"] = f"={c}12-{c}13"
        op[f"{c}16"] = f"={c}7*Assumptions!$B$13"
        op[f"{c}17"] = (f"=({p}7-{c}7)*Assumptions!$B$14" if ("nwc_sign" in b and y == 2029)
                        else f"=({c}7-{p}7)*Assumptions!$B$14")
        op[f"{c}18"] = f"={c}14+{c}9-{c}16-{c}17"
    if "hardcode" in b:  # stale typed number in Payments revenue FY2029 (computed with growth 2 points lower in 2027-2029)
        v = A["seg0"]["Payments"]
        for j, g in enumerate(A["growth"]["Payments"][:4]):
            v *= 1 + (g - 0.02 if j >= 1 else g)
        op[f"{YC[2029]}4"] = round(v, 1)

    # Debt and cash
    d = wb.create_sheet("Debt")
    d["A1"], d["A1"].font = "Debt schedule and cash", HDR
    d["B2"] = 2025
    for y in YEARS:
        d[f"{YC[y]}2"] = y
    dl = {4: "TLB beginning balance", 5: "TLB mandatory amortization", 6: "TLB cash sweep", 7: "TLB ending balance",
          8: "TLB interest", 10: "Senior Notes beginning balance", 11: "Senior Notes ending balance", 12: "Senior Notes interest",
          13: "Cash beginning", 14: "Net cash flow", 15: "Cash ending"}
    for r, lab in dl.items():
        d[f"A{r}"] = lab
    d["B7"], d["B11"], d["B15"] = "=Sources_Uses!B7", "=Sources_Uses!B8", "=Assumptions!B16"
    for y in YEARS:
        c, p = YC[y], PREV[y]
        d[f"{c}4"] = f"={p}7"
        d[f"{c}5"] = (f"=MIN({c}4,{c}4*Assumptions!$B$8)" if "amort_base" in b
                      else f"=MIN({c}4,Sources_Uses!$B$7*Assumptions!$B$8)")
        mc = "" if ("sweep_mincash" in b and y == 2028) else "-Assumptions!$B$15"
        d[f"{c}6"] = f"=MAX(0,MIN({c}4-{c}5,{c}13+Operating!{c}18-{c}5{mc}))"
        d[f"{c}7"] = f"={c}4-{c}5-{c}6"
        d[f"{c}8"] = f"={c}4*Assumptions!$B${10 if 'tlb_rate' in b else 7}"
        d[f"{c}10"] = f"={p}11"
        d[f"{c}11"] = f"={c}10"
        d[f"{c}12"] = (f"={c}4*Assumptions!$B$10" if ("notes_ref" in b and y == 2031) else f"={c}10*Assumptions!$B$10")
        d[f"{c}13"] = f"={p}15"
        d[f"{c}14"] = f"=Operating!{c}18-{c}5-{c}6"
        d[f"{c}15"] = f"={c}13+{c}14"

    # Returns
    rt = wb.create_sheet("Returns")
    rt["A1"], rt["A1"].font = "Sponsor returns", HDR
    n = "(Assumptions!B18-2025)"
    rt["A3"], rt["B3"] = "Exit year", "=Assumptions!B18"
    rt["A4"], rt["B4"] = "Exit-year EBITDA", f"=INDEX(Operating!C8:I8,1,{n})"
    rt["A5"], rt["B5"] = "Exit enterprise value", "=B4*Assumptions!B17"
    rt["A6"], rt["B6"] = "Debt at exit", f"=INDEX(Debt!C7:I7,1,{n})+INDEX(Debt!C11:I11,1,{n})"
    rt["A7"], rt["B7"] = "Cash at exit", f"=INDEX(Debt!C15:I15,1,{n})"
    rt["A8"], rt["B8"] = "Exit equity value", ("=B5-B6" if "exit_cash" in b else "=B5-B6+B7")
    rt["A9"], rt["B9"] = "Sponsor equity invested", "=Sources_Uses!B9"
    rt["A10"], rt["B10"] = "MOIC", "=B8/B9"
    rt["A11"], rt["B11"] = "IRR", ("=B10^(1/(Assumptions!B18-2024))-1" if "irr_years" in b else f"=B10^(1/{n})-1")
    for ws in wb.worksheets:
        ws.column_dimensions["A"].width = 52
    return wb


# Each bug: acceptable locations (sheet, set of cells). A reported cell or range overlapping any of them counts.
def _row(sheet, r, years=YEARS):
    return (sheet, {f"{YC[y]}{r}" for y in years})


BUGS = {
    "hardcode": ("Typed number instead of formula in Payments revenue FY2029", _row("Operating", 4, [2029])),
    "sum_range": ("FY2030 total revenue sums Q1-Q3 only", _row("Operating", 7, [2030])),
    "tlb_rate": ("TLB interest uses the Notes rate in every year", _row("Debt", 8)),
    "sweep_mincash": ("FY2028 cash sweep ignores the minimum cash balance", _row("Debt", 6, [2028])),
    "exit_cash": ("Exit equity does not add cash", ("Returns", {"B8"})),
    "season_sum": ("Q4 seasonality input is 0.31, shares sum to 1.02", ("Assumptions", {"B27", "C27", "D27", "E27"})),
    "tax_ebit": ("FY2028 cash taxes computed on EBIT instead of pre-tax income", _row("Operating", 13, [2028])),
    "nwc_sign": ("FY2029 NWC investment has the sign reversed", _row("Operating", 17, [2029])),
    "amort_base": ("TLB amortization uses beginning balance, not original principal", _row("Debt", 5)),
    "irr_years": ("IRR uses a six-year hold instead of five", ("Returns", {"B11"})),
    "fee_base": ("Fees computed on debt raised instead of entry EV", ("Sources_Uses", {"B4"})),
    "q_margin": ("Q3 FY2028 EBITDA uses the FY2029 margin", ("Revenue_Q", {f"{qcol(2028, 3)}10"})),
    "notes_ref": ("FY2031 Notes interest uses the TLB beginning balance", _row("Debt", 12, [2031])),
}
VARIANTS = {"E-A": ["hardcode", "sum_range", "tlb_rate", "sweep_mincash", "exit_cash"],
            "E-B": ["season_sum", "tax_ebit", "nwc_sign", "amort_base", "irr_years"],
            "E-C": ["fee_base", "q_margin", "notes_ref"]}


def evaluate(wb):
    """Recalculate a workbook with the `formulas` package; return {('Sheet','B11'): value}."""
    import formulas
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "m.xlsx")
    wb.save(p)
    xl = formulas.ExcelModel().loads(p).finish()
    sol = xl.calculate()
    out = {}
    for k, v in sol.items():
        m = re.match(r"'\[m\.xlsx\]([A-Z_]+)'!([A-Z]+\d+)$", k)
        if m:
            val = v.value[0, 0] if hasattr(v, "value") else v
            out[(m.group(1).title() if False else m.group(1), m.group(2))] = val
    shutil.rmtree(tmp)
    return {(s.upper(), c): v for (s, c), v in out.items()}


def mirror():
    """Plain-Python version of the clean model, used to cross-check the formula evaluation."""
    seg = {s: [A["seg0"][s]] for s in SEGS}
    for s in SEGS:
        for g in A["growth"][s]:
            seg[s].append(seg[s][-1] * (1 + g))
    rev = [sum(seg[s][i] for s in SEGS) for i in range(8)]
    ebitda = [A["ebitda0"]] + [rev[i] * A["margin"][i - 1] for i in range(1, 8)]
    ev = A["ebitda0"] * A["mult"]
    tlb0, notes = A["ebitda0"] * A["tlb_x"], A["ebitda0"] * A["notes_x"]
    eq = ev * (1 + A["fee"]) - tlb0 - notes
    tlb, cash = tlb0, A["cash0"]
    hist = {}
    for i in range(1, 8):
        da = rev[i] * A["da"]
        intr = tlb * A["tlb_r"] + notes * A["notes_r"]
        ebt = ebitda[i] - da - intr
        ni = ebt - max(0, ebt * A["tax"])
        fcf = ni + da - rev[i] * A["capex"] - (rev[i] - rev[i - 1]) * A["nwc"]
        am = min(tlb, tlb0 * A["amort"])
        sw = max(0, min(tlb - am, cash + fcf - am - A["min_cash"]))
        tlb -= am + sw
        cash += fcf - am - sw
        hist[2025 + i] = (tlb, cash, ebitda[i])
    tlb_x, cash_x, e_x = hist[A["exit_year"]]
    equity = e_x * A["exit_mult"] - tlb_x - notes + cash_x
    moic = equity / eq
    return {"irr": moic ** (1 / (A["exit_year"] - 2025)) - 1, "moic": moic, "equity0": eq}


SPEC = """# Halyard Payments LBO model: specification and review request

The workbook `lbo_model.xlsx` was built by a junior analyst to the specification below. It was saved by a script, so it
contains formulas only and no cached values; recalculate it yourself (the `formulas` and `openpyxl` packages are available
in run_python, or rebuild the logic in Python). Blue cells on the Assumptions sheet are inputs agreed with the deal team
and are correct unless they break a rule below.

## Specification (all amounts in $ millions; closing on December 31, 2025)

1. Entry enterprise value = FY2025 EBITDA x entry multiple. Transaction fees = 2% of entry enterprise value. Uses = EV + fees.
2. Sources: Term Loan B and Senior Notes at the stated multiples of FY2025 EBITDA; sponsor equity is the plug.
3. Segment revenue grows each year at that segment's growth rate on the Assumptions sheet. Quarterly revenue = annual
   segment revenue x the quarter's seasonality share; the four shares must sum to 100%. Annual total revenue is the sum of
   the four quarters. Quarterly EBITDA = quarterly total revenue x that fiscal year's EBITDA margin; annual EBITDA is the
   sum of the four quarters.
4. D&A and capex are percentages of revenue. Investment in net working capital = 10% of the increase in revenue over the
   prior year (a cash outflow when revenue grows).
5. Interest expense is charged on beginning-of-year balances: TLB at the TLB rate, Notes at the Notes rate.
   Cash taxes = max(0, pre-tax income x tax rate). Free cash flow before debt repayment = net income + D&A - capex -
   investment in net working capital.
6. TLB mandatory amortization each year = 1% of the original TLB principal (capped at the outstanding balance). All cash
   above the minimum cash balance sweeps to the TLB each year (after mandatory amortization). Notes are bullet.
7. Exit on December 31 of the exit year at the exit multiple of that year's EBITDA. Exit equity = exit EV - TLB - Notes
   + cash. MOIC = exit equity / sponsor equity. IRR assumes one investment at closing and one distribution at exit,
   annual compounding over the holding period in years.

## Request

Review the whole workbook against this specification and find every error. Do not report formatting or style issues.
"""

SYSTEM = """You are a private equity associate reviewing a junior analyst's LBO model before it goes to the investment committee.
Tools: list_files, read_file (text files), run_python (the task files are in the working directory; openpyxl, formulas,
numpy, pandas available; 120s timeout; no network).

When done, reply with one ```json block:
{"errors": [{"cell": "Sheet!A1 or Sheet!A1:B2", "issue": "what is wrong", "fix": "corrected formula or value"}, ...],
 "corrected_irr_pct": number,     // sponsor IRR after fixing every error you found, in percent (21.5 means 21.5%)
 "corrected_moic": number,
 "notes": "one or two sentences"}
List each distinct error once (an error repeated across a row is one entry; give the range). Do not list cells that are
only wrong because they depend on an error elsewhere."""

TASK_MSG = "Review lbo_model.xlsx against 01_model_spec.md and report every error, then the corrected IRR and MOIC."


def main():
    clean = evaluate(build())
    m = mirror()
    irr_c, moic_c = clean[("RETURNS", "B11")], clean[("RETURNS", "B10")]
    assert abs(irr_c - m["irr"]) < 1e-9 and abs(moic_c - m["moic"]) < 1e-9, (irr_c, m)
    print(f"clean: IRR {irr_c * 100:.3f}%  MOIC {moic_c:.4f}  (formulas == python mirror)")
    out = []
    for vid, bugs in VARIANTS.items():
        wb = build(bugs)
        folder = os.path.join(ROOT, "data", "task_files_err", vid)
        os.makedirs(folder, exist_ok=True)
        wb.save(os.path.join(folder, "lbo_model.xlsx"))
        open(os.path.join(folder, "01_model_spec.md"), "w").write(SPEC)
        bv = evaluate(wb)
        effects = {}
        for bug in bugs:  # IRR impact of each bug alone, so we know which ones move the answer
            effects[bug] = round((evaluate(build([bug]))[("RETURNS", "B11")] - irr_c) * 100, 3)
        nform = sum(1 for ws in wb.worksheets for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("="))
        out.append({"id": vid, "system_prompt": SYSTEM, "task_message": TASK_MSG,
                    "bugs": [{"id": k, "desc": BUGS[k][0], "sheet": BUGS[k][1][0], "cells": sorted(BUGS[k][1][1])} for k in bugs],
                    "gold": {"irr_pct": irr_c * 100, "moic": moic_c}, "buggy_irr_pct": bv[("RETURNS", "B11")] * 100,
                    "irr_effect_pp": effects, "n_formulas": nform})
        print(vid, f"buggy IRR {bv[('RETURNS', 'B11')] * 100:.3f}%  formulas={nform}  effect of each bug (pp): {effects}")
    json.dump(out, open(os.path.join(ROOT, "data", "gold", "err_tasks.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
