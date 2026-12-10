"""Error-hunt v2 (harder): quarterly customer-cohort revenue build for 4 segments, NOL with usage cap, PIK toggle notes,
leverage-based excess cash flow sweep, management option pool, plus legitimate irregular formulas (decoys) that the
spec explains. ~1,000 formulas. Bugs mix single-cell anomalies, row-consistent spec violations and silent bugs.

Writes data/task_files_err2/<ID>/{lbo_model.xlsx, 01_model_spec.md}, data/gold/err2_tasks.json.
"""
import json, os, re, shutil, tempfile
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = list(range(2026, 2033))
YC = {y: L(3 + i) for i, y in enumerate(YEARS)}
PREV = {y: L(2 + i) for i, y in enumerate(YEARS)}
BLUE, HDR = Font(color="0000FF"), Font(bold=True)

A = dict(ebitda0=250, mult=11.0, fee=0.02, tlb_x=4.5, tlb_r=0.08, amort=0.01, notes_x=1.5, notes_cash=0.10, notes_pik=0.11,
         pik_last=2027, tax=0.25, nol0=120, nol_cap=0.80, da=0.04, capex=0.05, nwc=0.10, sweep_hi=0.75, sweep_lo=0.50,
         sweep_x=4.0, cash0=50, exit_mult=11.0, exit_year=2030, mip=0.06, integ_capex=15, oneoff=5,
         margin=[.200, .205, .210, .215, .220, .220, .220])
SEG = {  # opening customers, quarterly gross adds by year, quarterly churn of beginning customers, ARPU per quarter in 2026 ($), ARPU growth/yr
    "Payments": (40000, [2600, 2700, 2800, 2950, 3000, 3050, 3100], 0.030, 3600, 0.04),
    "Lending": (25000, [1200, 1250, 1250, 1300, 1300, 1350, 1350], 0.040, 4000, 0.03),
    "Advisory": (3000, [120, 125, 130, 130, 135, 135, 140], 0.035, 20000, 0.02),
    "Data": (10000, [900, 950, 1000, 1050, 1100, 1150, 1200], 0.050, 1500, 0.06),
}
SEGS = list(SEG)
# Assumptions layout
AR = {k: 3 + i for i, k in enumerate(["ebitda0", "mult", "fee", "tlb_x", "tlb_r", "amort", "notes_x", "notes_cash", "notes_pik",
                                       "pik_last", "tax", "nol0", "nol_cap", "da", "capex", "nwc", "sweep_hi", "sweep_lo",
                                       "sweep_x", "cash0", "exit_mult", "exit_year", "mip", "integ_capex", "oneoff"])}
LABEL = {"ebitda0": "Entry LTM EBITDA (FY2025)", "mult": "Entry EV / EBITDA multiple", "fee": "Transaction fees, % of entry EV",
         "tlb_x": "Term Loan B, x entry EBITDA", "tlb_r": "TLB interest rate (cash)", "amort": "TLB mandatory amortization, % of original principal per year",
         "notes_x": "Senior Notes, x entry EBITDA", "notes_cash": "Notes cash interest rate", "notes_pik": "Notes PIK interest rate",
         "pik_last": "Last fiscal year in which Notes interest is paid in kind", "tax": "Cash tax rate", "nol0": "NOL carryforward at close",
         "nol_cap": "NOL usage cap, % of pre-tax income", "da": "D&A, % of revenue", "capex": "Maintenance capex, % of revenue",
         "nwc": "NWC investment, % of revenue increase", "sweep_hi": "ECF sweep % if prior year-end net leverage > threshold",
         "sweep_lo": "ECF sweep % otherwise", "sweep_x": "ECF sweep leverage threshold (x)", "cash0": "Opening cash at close",
         "exit_mult": "Exit EV / EBITDA multiple", "exit_year": "Exit year (Dec 31)", "mip": "Management option pool, % of exit equity",
         "integ_capex": "One-time integration capex, FY2026", "oneoff": "One-time Advisory contract revenue, Q4 FY2027"}
SEG_ROW0 = 31          # Assumptions: segment block rows 31.. (5 rows per segment)
MARGIN_ROW = 29


def ac(k):
    return f"Assumptions!$B${AR[k]}"


def qcol(y, q):
    return L(3 + 4 * (y - 2026) + (q - 1))


def seg_rows(k):  # Revenue_Q rows for segment k: beg, adds, churn, end, arpu, revenue
    base = 5 + 7 * k
    return dict(beg=base, adds=base + 1, churn=base + 2, end=base + 3, arpu=base + 4, rev=base + 5)


REVQ_TOTAL, REVQ_EBITDA = 5 + 7 * 4, 5 + 7 * 4 + 2   # 33, 35


def build(bugs=()):
    b = set(bugs)
    wb = Workbook()
    a = wb.active
    a.title = "Assumptions"
    a["A1"], a["A1"].font = "Halyard Payments LBO: assumptions ($ millions unless stated)", HDR
    for k, r in AR.items():
        a[f"A{r}"], a[f"B{r}"] = LABEL[k], A[k]
        a[f"B{r}"].font = BLUE
    a[f"A{MARGIN_ROW}"] = "EBITDA margin"
    for i, y in enumerate(YEARS):
        a[f"{YC[y]}{MARGIN_ROW - 1}"] = y
        a[f"{YC[y]}{MARGIN_ROW}"] = A["margin"][i]
        a[f"{YC[y]}{MARGIN_ROW}"].font = BLUE
    for k, s in enumerate(SEGS):
        o, adds, ch, arpu, g = SEG[s]
        r = SEG_ROW0 + 5 * k
        a[f"A{r}"], a[f"A{r}"].font = s, HDR
        a[f"A{r + 1}"], a[f"B{r + 1}"] = "Customers at close", o
        a[f"A{r + 2}"] = "Gross adds per quarter, by fiscal year"
        for i, y in enumerate(YEARS):
            a[f"{YC[y]}{r + 2}"] = adds[i]
            a[f"{YC[y]}{r + 2}"].font = BLUE
        a[f"A{r + 3}"], a[f"B{r + 3}"] = "Churn per quarter, % of beginning customers", ch
        a[f"A{r + 4}"], a[f"B{r + 4}"] = "ARPU per quarter in FY2026 ($); grows annually at the rate in column C", arpu
        a[f"C{r + 4}"] = g
        for c in (f"B{r + 1}", f"B{r + 3}", f"B{r + 4}", f"C{r + 4}"):
            a[c].font = BLUE

    su = wb.create_sheet("Sources_Uses")
    su["A1"], su["A1"].font = "Sources and uses at close, Dec 31, 2025", HDR
    su["A3"], su["B3"] = "Entry enterprise value", f"={ac('ebitda0')}*{ac('mult')}"
    su["A4"], su["B4"] = "Transaction fees", f"=B3*{ac('fee')}"
    su["A5"], su["B5"] = "Total uses", "=B3+B4"
    su["A7"], su["B7"] = "Term Loan B", f"={ac('ebitda0')}*{ac('tlb_x')}"
    su["A8"], su["B8"] = "Senior Notes", f"={ac('ebitda0')}*{ac('notes_x')}"
    su["A9"], su["B9"] = "Sponsor equity", "=B5-B7-B8"
    su["A10"], su["B10"] = "Total sources", "=SUM(B7:B9)"

    rq = wb.create_sheet("Revenue_Q")
    rq["A1"], rq["A1"].font = "Quarterly customer and revenue build ($ millions; customers in units; ARPU in $ per quarter)", HDR
    rq["A2"], rq["A3"] = "Fiscal year", "Quarter"
    cols = [(y, q, qcol(y, q)) for y in YEARS for q in range(1, 5)]
    for y, q, c in cols:
        rq[f"{c}2"], rq[f"{c}3"] = y, q
    for k, s in enumerate(SEGS):
        R, r0 = seg_rows(k), SEG_ROW0 + 5 * k
        rq[f"A{R['beg'] - 1}"], rq[f"A{R['beg'] - 1}"].font = s, HDR
        for lab, key in [("Beginning customers", "beg"), ("Gross adds", "adds"), ("Churned customers", "churn"),
                         ("Ending customers", "end"), ("ARPU ($ per quarter)", "arpu"), ("Revenue", "rev")]:
            rq[f"A{R[key]}"] = lab
        for idx, (y, q, c) in enumerate(cols):
            prev = L(2 + idx)
            rq[f"{c}{R['beg']}"] = f"=Assumptions!$B${r0 + 1}" if idx == 0 else f"={prev}{R['end']}"
            ay = y + 1 if ("adds_shift" in b and s == "Payments" and y == 2028) else y
            rq[f"{c}{R['adds']}"] = f"=Assumptions!{YC[ay]}${r0 + 2}"
            base = f"({c}{R['beg']}+{c}{R['adds']})" if ("churn_base" in b and s == "Lending") else f"{c}{R['beg']}"
            rq[f"{c}{R['churn']}"] = f"={base}*Assumptions!$B${r0 + 3}"
            rq[f"{c}{R['end']}"] = f"={c}{R['beg']}+{c}{R['adds']}-{c}{R['churn']}"
            rq[f"{c}{R['arpu']}"] = f"=Assumptions!$B${r0 + 4}*(1+Assumptions!$C${r0 + 4})^({c}$2-2026)"
            arpu_ref = f"{c}{seg_rows(1)['arpu']}" if ("arpu_seg" in b and s == "Data" and (y, q) == (2029, 2)) else f"{c}{R['arpu']}"
            f = f"=({c}{R['beg']}+{c}{R['end']})/2*{arpu_ref}/1000000"
            if s == "Advisory" and (y, q) == (2027, 4):
                f += f"+{ac('oneoff')}"           # decoy: one-time contract, per spec
            rq[f"{c}{R['rev']}"] = f
    rq[f"A{REVQ_TOTAL}"], rq[f"A{REVQ_EBITDA}"] = "Total revenue", "EBITDA"
    for y, q, c in cols:
        rq[f"{c}{REVQ_TOTAL}"] = "=" + "+".join(f"{c}{seg_rows(k)['rev']}" for k in range(4))
        mcol = "$C" if "margin_lock" in b else YC[y]
        rq[f"{c}{REVQ_EBITDA}"] = f"={c}{REVQ_TOTAL}*Assumptions!{mcol}${MARGIN_ROW}"

    op = wb.create_sheet("Operating")
    op["A1"], op["A1"].font = "Annual operating model, taxes and free cash flow", HDR
    op["B2"] = 2025
    lab = {4: "Revenue", 5: "EBITDA", 6: "D&A", 7: "EBIT", 8: "TLB cash interest", 9: "Notes cash interest",
           10: "Notes PIK interest (non-cash)", 11: "Pre-tax income", 13: "NOL beginning", 14: "NOL used", 15: "NOL ending",
           16: "Taxable income", 17: "Cash taxes", 18: "Net income", 20: "Capex", 21: "Investment in NWC",
           22: "Free cash flow before debt repayment"}
    for r, t in lab.items():
        op[f"A{r}"] = t
    op["B4"] = "=" + "+".join(f"Assumptions!$B${SEG_ROW0 + 5 * k + 1}*Assumptions!$B${SEG_ROW0 + 5 * k + 4}*4/1000000" for k in range(4))
    op["A3"] = "(FY2025 revenue = customers at close x FY2026 ARPU x 4, used only as the base for FY2026 NWC)"
    op["B5"], op["B15"] = f"={ac('ebitda0')}", f"={ac('nol0')}"
    for y in YEARS:
        c, p = YC[y], PREV[y]
        q1, q4 = qcol(y, 1), qcol(y, 4)
        op[f"{c}2"] = y
        op[f"{c}4"] = f"=SUM(Revenue_Q!{q1}{REVQ_TOTAL}:{q4}{REVQ_TOTAL})"
        op[f"{c}5"] = f"=SUM(Revenue_Q!{q1}{REVQ_EBITDA}:{q4}{REVQ_EBITDA})"
        op[f"{c}6"] = (f"={c}5*{ac('da')}" if ("da_ebitda" in b and y == 2031) else f"={c}4*{ac('da')}")
        op[f"{c}7"] = f"={c}5-{c}6"
        op[f"{c}8"] = f"=Debt!{c}4*{ac('tlb_r')}"
        op[f"{c}9"] = f"=Debt!{c}11"
        op[f"{c}10"] = f"=Debt!{c}10"
        op[f"{c}11"] = f"={c}7-{c}8-{c}9-{c}10"
        op[f"{c}13"] = f"={p}15"
        op[f"{c}14"] = (f"=MIN({c}13*{ac('nol_cap')},MAX(0,{c}11))" if "nol_cap" in b
                        else f"=MIN({c}13,MAX(0,{c}11)*{ac('nol_cap')})")
        op[f"{c}15"] = f"={c}13-{c}14"
        op[f"{c}16"] = (f"=MAX(0,{c}11)" if ("tax_nol" in b and y == 2029) else f"=MAX(0,{c}11)-{c}14")
        op[f"{c}17"] = f"={c}16*{ac('tax')}"
        op[f"{c}18"] = f"={c}11-{c}17"
        capex = f"={c}4*{ac('capex')}"
        if y == 2026 or ("integ_twice" in b and y == 2027):
            capex += f"+{ac('integ_capex')}"       # decoy in 2026 (per spec); bug if repeated in 2027
        op[f"{c}20"] = capex
        op[f"{c}21"] = f"=({c}4-{p}4)*{ac('nwc')}"
        pik_add = "" if ("pik_addback" in b and y == 2027) else f"+{c}10"
        op[f"{c}22"] = f"={c}18+{c}6{pik_add}-{c}20-{c}21"

    d = wb.create_sheet("Debt")
    d["A1"], d["A1"].font = "Debt schedule, sweep and cash", HDR
    d["B2"] = 2025
    dl = {4: "TLB beginning", 5: "TLB mandatory amortization", 6: "Excess cash flow sweep %", 7: "TLB ECF sweep",
          8: "TLB ending", 9: "Notes beginning", 10: "Notes PIK accrual", 11: "Notes cash interest", 12: "Notes ending",
          13: "Cash beginning", 14: "Cash ending", 15: "Net leverage at year end (x)"}
    for r, t in dl.items():
        d[f"A{r}"] = t
    d["B8"], d["B12"], d["B14"] = "=Sources_Uses!B7", "=Sources_Uses!B8", f"={ac('cash0')}"
    d["B15"] = "=(B8+B12-B14)/Operating!B5"
    for y in YEARS:
        c, p = YC[y], PREV[y]
        d[f"{c}2"] = y
        d[f"{c}4"] = f"={p}8"
        d[f"{c}5"] = f"=MIN({c}4,Sources_Uses!$B$7*{ac('amort')})"
        hi, lo = (ac("sweep_lo"), ac("sweep_hi")) if "sweep_swap" in b else (ac("sweep_hi"), ac("sweep_lo"))
        d[f"{c}6"] = f"=IF({p}15>{ac('sweep_x')},{hi},{lo})"
        d[f"{c}7"] = f"=MIN({c}4-{c}5,MAX(0,Operating!{c}22-{c}5)*{c}6)"
        d[f"{c}8"] = f"={c}4-{c}5-{c}7"
        d[f"{c}9"] = f"={p}12"
        op_ = "<" if "pik_years" in b else "<="
        d[f"{c}10"] = f"=IF({c}$2{op_}{ac('pik_last')},{c}9*{ac('notes_pik')},0)"
        d[f"{c}11"] = f"=IF({c}$2{op_}{ac('pik_last')},0,{c}9*{ac('notes_cash')})"
        d[f"{c}12"] = f"={c}9+{c}10"
        d[f"{c}13"] = f"={p}14"
        d[f"{c}14"] = f"={c}13+Operating!{c}22-{c}5-{c}7"
        d[f"{c}15"] = f"=({c}8+{c}12-{c}14)/Operating!{c}5"

    rt = wb.create_sheet("Returns")
    rt["A1"], rt["A1"].font = "Sponsor returns", HDR
    n = f"({ac('exit_year')}-2025)"
    rt["A3"], rt["B3"] = "Exit-year EBITDA", f"=INDEX(Operating!C5:I5,1,{n})"
    rt["A4"], rt["B4"] = "Exit enterprise value", f"=B3*{ac('exit_mult')}"
    rt["A5"], rt["B5"] = "TLB at exit", f"=INDEX(Debt!C8:I8,1,{n})"
    rt["A6"], rt["B6"] = "Notes at exit (including PIK)", ("=Sources_Uses!B8" if "notes_orig" in b else f"=INDEX(Debt!C12:I12,1,{n})")
    rt["A7"], rt["B7"] = "Cash at exit", f"=INDEX(Debt!C14:I14,1,{n})"
    rt["A8"], rt["B8"] = "Exit equity value", "=B4-B5-B6+B7"
    rt["A9"], rt["B9"] = "Management option pool", ("=B4*" if "mip_ev" in b else "=B8*") + ac("mip")
    rt["A10"], rt["B10"] = "Sponsor exit proceeds", "=B8-B9"
    rt["A11"], rt["B11"] = "Sponsor equity invested", "=Sources_Uses!B9"
    rt["A12"], rt["B12"] = "MOIC", "=B10/B11"
    rt["A13"], rt["B13"] = "IRR", f"=B12^(1/{n})-1"
    for ws in wb.worksheets:
        ws.column_dimensions["A"].width = 60
    return wb


def _cells(sheet, cells):
    return (sheet, set(cells))


def _yrow(sheet, r, years=YEARS):
    return (sheet, {f"{YC[y]}{r}" for y in years})


def _qrow(r, years=YEARS, quarters=(1, 2, 3, 4)):
    return ("Revenue_Q", {f"{qcol(y, q)}{r}" for y in years for q in quarters})


BUGS = {
    "margin_lock": ("Quarterly EBITDA uses the FY2026 margin ($C lock) in every quarter", _qrow(REVQ_EBITDA)),
    "arpu_seg": ("Data revenue in Q2 FY2029 uses Lending ARPU", _qrow(seg_rows(3)["rev"], [2029], [2])),
    "nol_cap": ("NOL usage caps 80% of the NOL balance instead of 80% of pre-tax income", _yrow("Operating", 14)),
    "pik_addback": ("FY2027 free cash flow does not add back non-cash PIK interest", _yrow("Operating", 22, [2027])),
    "mip_ev": ("Management option pool applied to exit EV instead of exit equity", _cells("Returns", ["B9"])),
    "tax_nol": ("FY2029 taxable income ignores NOL usage (silent: NOL exhausted)", _yrow("Operating", 16, [2029])),
    "churn_base": ("Lending churn applied to beginning customers plus adds", _qrow(seg_rows(1)["churn"])),
    "adds_shift": ("Payments gross adds in FY2028 use the FY2029 input", _qrow(seg_rows(0)["adds"], [2028])),
    "pik_years": ("PIK test uses < so PIK stops after FY2026 instead of FY2027", ("Debt", {f"{YC[y]}{r}" for y in YEARS for r in (10, 11)})),
    "sweep_swap": ("Sweep percentages swapped (50% when levered above 4.0x)", _yrow("Debt", 6)),
    "notes_orig": ("Notes at exit use original principal, ignoring accrued PIK", _cells("Returns", ["B6"])),
    "da_ebitda": ("FY2031 D&A computed on EBITDA instead of revenue (silent: after exit)", _yrow("Operating", 6, [2031])),
    "integ_twice": ("Integration capex charged again in FY2027", _yrow("Operating", 20, [2027])),
}
VARIANTS = {"E2-A": ["margin_lock", "arpu_seg", "nol_cap", "pik_addback", "mip_ev", "tax_nol"],
            "E2-B": ["churn_base", "adds_shift", "pik_years", "sweep_swap", "notes_orig", "da_ebitda"],
            "E2-C": ["integ_twice", "nol_cap", "notes_orig", "tax_nol"]}
DECOYS = {"Advisory one-off revenue": ("Revenue_Q", f"{qcol(2027, 4)}{seg_rows(2)['rev']}"),
          "FY2026 integration capex": ("Operating", f"{YC[2026]}20"), "FY2025 revenue base": ("Operating", "B4")}


def evaluate(wb):
    import formulas
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "m.xlsx")
    wb.save(p)
    sol = formulas.ExcelModel().loads(p).finish().calculate()
    out = {}
    for k, v in sol.items():
        m = re.match(r"'\[m\.xlsx\]([A-Z_]+)'!([A-Z]+\d+)$", k)
        if m:
            out[(m.group(1), m.group(2))] = v.value[0, 0] if hasattr(v, "value") else v
    shutil.rmtree(tmp)
    return out


def mirror():
    """Independent plain-Python version of the clean spec."""
    rev = {y: 0.0 for y in YEARS}
    ebitda = {y: 0.0 for y in YEARS}
    for s in SEGS:
        cust, adds, ch, arpu0, g = SEG[s]
        for i, y in enumerate(YEARS):
            arpu = arpu0 * (1 + g) ** i
            for q in range(1, 5):
                beg = cust
                end = beg + adds[i] - beg * ch
                r = (beg + end) / 2 * arpu / 1e6 + (A["oneoff"] if (s == "Advisory" and (y, q) == (2027, 4)) else 0)
                rev[y] += r
                ebitda[y] += r * A["margin"][i]
                cust = end
    rev0 = sum(SEG[s][0] * SEG[s][3] * 4 / 1e6 for s in SEGS)
    tlb0, notes = A["ebitda0"] * A["tlb_x"], A["ebitda0"] * A["notes_x"]
    eq0 = A["ebitda0"] * A["mult"] * (1 + A["fee"]) - tlb0 - notes
    tlb, cash, nol, prev_rev = tlb0, A["cash0"], A["nol0"], rev0
    lev = (tlb + notes - cash) / A["ebitda0"]
    st = {}
    for i, y in enumerate(YEARS):
        pik = notes * A["notes_pik"] if y <= A["pik_last"] else 0
        cint = 0 if y <= A["pik_last"] else notes * A["notes_cash"]
        da = rev[y] * A["da"]
        ebt = ebitda[y] - da - tlb * A["tlb_r"] - cint - pik
        used = min(nol, max(0, ebt) * A["nol_cap"])
        nol -= used
        taxes = (max(0, ebt) - used) * A["tax"]
        capex = rev[y] * A["capex"] + (A["integ_capex"] if y == 2026 else 0)
        fcf = ebt - taxes + da + pik - capex - (rev[y] - prev_rev) * A["nwc"]
        am = min(tlb, tlb0 * A["amort"])
        pct = A["sweep_hi"] if lev > A["sweep_x"] else A["sweep_lo"]
        sw = min(tlb - am, max(0, fcf - am) * pct)
        tlb -= am + sw
        notes += pik
        cash += fcf - am - sw
        lev = (tlb + notes - cash) / ebitda[y]
        prev_rev = rev[y]
        st[y] = (tlb, notes, cash, ebitda[y], nol)
    tlb_x, notes_x, cash_x, e_x, _ = st[A["exit_year"]]
    eqx = e_x * A["exit_mult"] - tlb_x - notes_x + cash_x
    moic = eqx * (1 - A["mip"]) / eq0
    return {"irr": moic ** (1 / (A["exit_year"] - 2025)) - 1, "moic": moic, "nol_by_year": {y: round(st[y][4], 2) for y in YEARS}}


SPEC = """# Halyard Payments LBO model: specification and review request

`lbo_model.xlsx` was built by a junior analyst to the specification below. It was saved by a script, so it holds formulas
only and no cached values; recalculate it yourself (`formulas` and `openpyxl` are available in run_python, or rebuild the
logic in Python). Blue cells on the Assumptions sheet are inputs agreed with the deal team; treat them as correct.
Closing is December 31, 2025. Amounts in $ millions unless stated.

## Specification

1. Uses = entry EV (FY2025 EBITDA x entry multiple) + fees (2% of entry EV). Sources: TLB and Notes at the stated multiples
   of FY2025 EBITDA; sponsor equity is the plug. The $50 million opening cash comes with the business (it is part of the
   acquired enterprise) and is not a separate use or source.
2. Revenue is built quarterly for each of the four segments. Beginning customers = prior quarter's ending customers (Q1 FY2026
   starts from customers at close). Each quarter adds that fiscal year's gross adds for the segment. Churned customers =
   beginning customers x the segment's quarterly churn rate. Ending = beginning + adds - churned. ARPU is constant within a
   fiscal year and equals FY2026 ARPU grown at the segment's annual rate for each year after FY2026. Segment revenue =
   average of beginning and ending customers x that segment's ARPU / 1,000,000.
3. Exception: Advisory revenue in Q4 FY2027 also includes a one-time $5 million contract (Assumptions input).
4. Quarterly EBITDA = quarterly total revenue x that fiscal year's EBITDA margin. Annual figures are sums of the four quarters.
5. D&A = 4% of revenue. Capex = 5% of revenue, plus one-time integration capex of $15 million in FY2026 only.
   NWC investment = 10% of the revenue increase over the prior year (FY2025 base revenue is defined on the Operating sheet).
6. Interest on beginning-of-year balances. TLB pays cash interest. Notes interest is paid in kind (added to principal) at
   the PIK rate through the last PIK year (FY2027 inclusive) and in cash at the cash rate afterwards.
7. Taxes: the NOL carryforward can offset at most 80% of pre-tax income in any year (never more than the remaining NOL
   balance). Taxable income = max(0, pre-tax income) - NOL used. Cash taxes = taxable income x tax rate.
8. Free cash flow before debt repayment = net income + D&A + non-cash PIK interest - capex - NWC investment.
9. TLB mandatory amortization = 1% of original principal per year. Excess cash flow sweep = sweep % x max(0, free cash flow
   - mandatory amortization), capped at the remaining TLB balance. Sweep % is 75% if net leverage at the prior year end
   (TLB + Notes - cash, over that year's EBITDA; at close use FY2025 EBITDA) exceeds 4.0x, otherwise 50%. Cash not swept
   stays on the balance sheet.
10. Exit on December 31 of the exit year at the exit multiple of that year's EBITDA. Exit equity = exit EV - TLB - Notes
   (including accrued PIK) + cash. Management receives 6% of exit equity; the sponsor receives the rest.
   MOIC = sponsor proceeds / sponsor equity; IRR assumes one investment at close and one distribution at exit, annual compounding.

## Request

Review the entire workbook against this specification and find every error. Do not report formatting or style issues,
and do not report items the specification explicitly allows.
"""

SYSTEM = """You are a private equity associate reviewing a junior analyst's LBO model before it goes to the investment committee.
Tools: list_files, read_file (text files), run_python (the task files are in the working directory; openpyxl, formulas,
numpy, pandas available; 120s timeout; no network).

When done, reply with one ```json block:
{"errors": [{"cell": "Sheet!A1 or Sheet!A1:B2", "issue": "what is wrong", "fix": "corrected formula or value"}, ...],
 "corrected_irr_pct": number,     // sponsor IRR after fixing every error you found, in percent (21.5 means 21.5%)
 "corrected_moic": number,
 "notes": "one or two sentences"}
List each distinct error once (an error repeated across a row or block is one entry; give the range). Do not list cells
that are only wrong because they depend on an error elsewhere. False positives count against you."""

TASK_MSG = "Review lbo_model.xlsx against 01_model_spec.md and report every error, then the corrected IRR and MOIC."


def main():
    clean = evaluate(build())
    m = mirror()
    irr_c, moic_c = clean[("RETURNS", "B13")], clean[("RETURNS", "B12")]
    assert abs(irr_c - m["irr"]) < 1e-9 and abs(moic_c - m["moic"]) < 1e-9, (irr_c, m)
    print(f"clean: IRR {irr_c * 100:.3f}%  MOIC {moic_c:.4f}  (formulas == python mirror); NOL by year {m['nol_by_year']}")
    print("  revenue", {y: round(clean[('OPERATING', YC[y] + '4')], 1) for y in YEARS})
    print("  ebitda ", {y: round(clean[('OPERATING', YC[y] + '5')], 1) for y in YEARS},
          "lev", {y: round(clean[('DEBT', YC[y] + '15')], 2) for y in YEARS}, "sweep%", {y: clean[('DEBT', YC[y] + '6')] for y in YEARS})
    out = []
    for vid, bugs in VARIANTS.items():
        wb = build(bugs)
        folder = os.path.join(ROOT, "data", "task_files_err2", vid)
        os.makedirs(folder, exist_ok=True)
        wb.save(os.path.join(folder, "lbo_model.xlsx"))
        open(os.path.join(folder, "01_model_spec.md"), "w").write(SPEC)
        clean_wb = build()
        for bug in bugs:  # each bug must change at least one formula
            w1 = build([bug])
            diff = [(ws.title, c.coordinate) for ws in w1.worksheets for row in ws.iter_rows() for c in row
                    if c.value != clean_wb[ws.title][c.coordinate].value]
            assert diff, bug
            got = {(s.upper(), cc) for s, cc in diff}
            want = {(BUGS[bug][1][0].upper(), cc) for cc in BUGS[bug][1][1]}
            assert got <= want, (bug, sorted(got - want)[:5])
        bv = evaluate(wb)
        eff = {bug: round((evaluate(build([bug]))[("RETURNS", "B13")] - irr_c) * 100, 3) for bug in bugs}
        nform = sum(1 for ws in wb.worksheets for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("="))
        out.append({"id": vid, "system_prompt": SYSTEM, "task_message": TASK_MSG,
                    "bugs": [{"id": k, "desc": BUGS[k][0], "sheet": BUGS[k][1][0], "cells": sorted(BUGS[k][1][1])} for k in bugs],
                    "decoys": DECOYS, "gold": {"irr_pct": irr_c * 100, "moic": moic_c}, "buggy_irr_pct": bv[("RETURNS", "B13")] * 100,
                    "irr_effect_pp": eff, "n_formulas": nform})
        print(vid, f"buggy IRR {bv[('RETURNS', 'B13')] * 100:.3f}%  formulas={nform}  effects(pp) {eff}")
    json.dump(out, open(os.path.join(ROOT, "data", "gold", "err2_tasks.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
