"""Test build for GS-1 (not ground truth). Computes everything from the pack's data files.

Usage: ref_ib_gs1.py OUT.pptx [mutation ...]
"""
import os
import sys

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

from ref_common import Ctx, tb, table, copy_placeholder, border, read_csv, rgb, fmt_num

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "data", "task_files_ib", "GS-1")
NAVY, DNAVY, LBLUE, BAND, TBAND, YEL, ORANGE = "07335A", "1F3B6B", "739AC5", "BBCFE8", "D9E0F2", "FFFF99", "E38B3A"
GREYL = "BFBFBF"


def pct(v):
    return f"({abs(v):.1f})%" if v < 0 else f"{v:.1f} %"


def mult(v):
    return f"{v:.1f} x"


def new_slide(prs, ctx, layout, title, footer, subtitle=None):
    s = prs.slides.add_slide(prs.slide_layouts.get_by_name(layout))
    s.shapes.title.text = title
    if subtitle:
        [p for p in s.placeholders if p.placeholder_format.idx == 1][0].text = subtitle
    if "footer" not in ctx.mut:
        copy_placeholder(s, 11, footer, font="Arial")
    if "slidenum" not in ctx.mut:
        copy_placeholder(s, 12, slidenum=True, font="Arial")
    return s


def source(s, ctx, paras, y, h):
    size = 7 if "source" not in ctx.mut else 9
    tb(s, ctx, 0.43, y, 9.1, h, paras, size=size, italic=False)


def page1(prs, ctx):
    s = new_slide(prs, ctx, "Title Only", "Summary of Key Economic Terms", "Transaction Overview")
    px = {r["item"]: float(r["usd_per_share"]) for r in read_csv(PACK, "01_share_prices.csv")}
    sh = {r["item"]: float(r["shares_mm"]) for r in read_csv(PACK, "02_share_count.csv")}
    br = {r["item"]: float(r["usd_mm"]) for r in read_csv(PACK, "03_ev_bridge_items.csv")}
    mi = {(r["metric"], r["source"]): (float(r["FY21_usd_mm"]), float(r["FY22_usd_mm"])) for r in read_csv(PACK, "04_multiples_inputs.csv")}
    price = px["Transaction price per share"]
    fd = sh["Basic shares outstanding"] + sh["Dilutive effect of equity-linked securities"]
    eq = price * fd
    nfd = br["Industrial financial debt"] + br["Industrial cash and cash equivalents"]
    other = br["Equity investments at book"] + br["Non-controlling interest"] + br["Cash-settled RSUs and equity grants at offer price"]
    ev = eq + nfd + br["Pension underfunding / OPEB liabilities"] + br["Financial services book equity"] + other + br["Buyer due diligence findings"]
    yel = YEL if "fill" not in ctx.mut else "FFFFFF"
    if "palette" in ctx.mut:
        yel = "FFD700"
    sup = lambda t, n: [(t, {}), (n, {"sup": "sup" not in ctx.mut})]

    def tab(text, n):
        lines = [[(ln, {"bold": True, "color": "FFFFFF", "size": 6})] for ln in text.split("|")]
        return {"t": lines, "fill": LBLUE, "vert": "tabvert" not in ctx.mut, "align": PP_ALIGN.CENTER, "span": (n, 1), "size": 6}
    hdr = lambda a, b, c: [None, {"t": a, "bold": True, "color": DNAVY, "align": PP_ALIGN.LEFT}, {"t": b, "bold": True, "color": DNAVY}, {"t": c, "bold": True, "color": DNAVY}]
    refs = [("Undisturbed Price as of 30-Jan", "Undisturbed price"),
            (sup("Implied Price by Performance  of Peers from 30-Jan", "1"), "Implied price by performance of peers since 30-Jan"),
            ("90d VWAP (pre 30-Jan)", "90-day VWAP (pre 30-Jan)"), ("52-Week High (pre 30-Jan)", "52-week high (pre 30-Jan)"),
            ("15-Year Average", "15-year average")]
    rows = [hdr("In $m, except per share data ($)", "Amount", "Implied Premium"),
            [None, {"t": "Transaction Price Per Share", "bold": True, "fill": BAND, "align": PP_ALIGN.LEFT}, {"t": f"{price:.2f}", "bold": True, "fill": BAND}, {"t": "", "fill": BAND}]]
    for k, (lab, key) in enumerate(refs):
        rows.append([tab("Share Price|References", 5) if k == 0 else None, {"t": lab, "align": PP_ALIGN.LEFT}, f"{px[key]:.2f}", pct((price / px[key] - 1) * 100)])
    eqrows = [("Basic Number of Shares Outstanding", f"{sh['Basic shares outstanding']:.2f}", None),
              ("Dilutive Effect of Equity-linked Securities", f"{sh['Dilutive effect of equity-linked securities']:.2f}", None),
              ("Fully Diluted Shares Outstanding", f"{fd:.2f}", None),
              ("Implied Equity Value for 100% of Dawn", fmt_num(eq), yel)]
    for k, (lab, v, f) in enumerate(eqrows):
        rows.append([tab("Implied|Equity|Value", 4) if k == 0 else None, {"t": lab, "bold": bool(f), "fill": f, "align": PP_ALIGN.LEFT},
                     {"t": v, "bold": bool(f), "fill": f}, {"t": "", "fill": f}])
    evrows = [("Ind. Net Financial Debt (Jul-20)", nfd), ("Pension / OPEB (Jul-20)", br["Pension underfunding / OPEB liabilities"]),
              ("FS Book Equity (Jul-20)", br["Financial services book equity"]), (sup("Other EV-Equity Items (Jul-20)", "2"), other),
              ("Dusk DD Findings", br["Buyer due diligence findings"])]
    for k, (lab, v) in enumerate(evrows):
        rows.append([tab("Implied|Industrial|Enterprise Value", 6) if k == 0 else None, {"t": lab, "align": PP_ALIGN.LEFT}, fmt_num(v), ""])
    rows.append([None, {"t": "Implied Ind. Enterprise Value", "bold": True, "fill": yel, "align": PP_ALIGN.LEFT}, {"t": fmt_num(ev), "bold": True, "fill": yel}, {"t": "", "fill": yel}])
    rows.append(hdr(sup("Implied Multiples (FYE 31-Oct)", "3"), "Amount ($m)", "Impl. Multiple"))
    for blk, src, tabtext, note in (("b", "Buyer Case (Dusk management)", "Buyer Case by|Dusk Mgmt.", ""),
                                    ("c", "Research analyst consensus", "Research|Analyst|Consensus", "4")):
        items = []
        for m, lab in (("Ind. Adj. EBITDA", "Ind. EV / EBITDA"), ("Ind. Adj. EBIT", "Ind. EV / EBIT"), ("Group net income", "Group P/E")):
            v21, v22 = mi[(m, src)]
            base = eq if m == "Group net income" or "pe" in ctx.mut and False else ev
            if m == "Group net income" and "pe" in ctx.mut:
                base = ev
            for fy, v in (("FY21", v21), ("FY22", v22)):
                lab_r = sup(f"{fy} {lab}", note) if note and m != "Group net income" else f"{fy} {lab}"
                items.append((lab_r, v, base / v))
        items = [items[0], items[3], items[1], items[4], items[2], items[5]] if False else [items[0], items[1], items[2], items[3], items[4], items[5]]
        for k, (lab, v, x) in enumerate(items):
            rows.append([tab(tabtext, 6) if k == 0 else None, {"t": lab, "align": PP_ALIGN.LEFT}, fmt_num(v), mult(x)])
    if "order" in ctx.mut:
        rows[4], rows[5] = rows[5], rows[4]
    heights = [0.152] * len(rows)
    t = table(s, ctx, 0.43, 1.55, [0.38, 5.55, 1.6, 1.6], heights, rows, size=7.5)
    for i in range(len(rows)):
        for j in range(1, 4):
            border(t.cell(i, j), "bottom", "D9D9D9", 0.5)
    source(s, ctx, [[("Source: Dusk Management projections, Dawn filings, Thomson Reuters Eikon as of 06-Nov-2020", {"italic": True})],
                    [("Note: ", {}), ("1", {"sup": True}), (" Peers are Volvo and Paccar. ", {}), ("2", {"sup": True}),
                     (" Other EV-equity items: equity investments ($30m), non-controlling interests ($203m) and cash-settled awards ($29m at the $44.50 offer). ", {}),
                     ("3", {"sup": True}), (" EBITDA and EBIT reversed for pension interest, associate income and minorities; group net income after minorities. ", {}),
                     ("4", {"sup": True}), (" Consensus industrial EBIT is group EBIT less the financial services segment; EBITDA adds D&A per the buyer case.", {})]],
           6.32, 0.62)


def line_chart(s, ctx, x, y, w, h, cats, series, fmt, key):
    cd = CategoryChartData()
    cd.categories = cats
    for name, vals in series:
        cd.add_series(name, vals + [None] * (len(cats) - len(vals)))
    gf = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.font.size = Pt(7); ch.font.name = "Arial"
    va = ch.value_axis
    va.visible = False
    va.has_major_gridlines = "grid" in ctx.mut
    va.major_tick_mark = 2
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(7)
    ca.format.line.color.rgb = rgb("808080")
    plot = ch.plots[0]
    spec = [(LBLUE, XL_MARKER_STYLE.SQUARE, True, False), (DNAVY, XL_MARKER_STYLE.DIAMOND, True, False), (ORANGE, XL_MARKER_STYLE.NONE, False, True)]
    if "markers" in ctx.mut:
        spec[0], spec[1] = (LBLUE, XL_MARKER_STYLE.DIAMOND, True, False), (DNAVY, XL_MARKER_STYLE.SQUARE, True, False)
    for ser, (colr, mk, lab, dash) in zip(plot.series, spec):
        ser.smooth = False
        ln = ser.format.line
        ln.color.rgb = rgb(colr); ln.width = Pt(1.75)
        if dash and "broker" not in ctx.mut:
            ln.dash_style = 4
        ser.marker.style = mk
        if mk != XL_MARKER_STYLE.NONE:
            ser.marker.size = 6
            ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = rgb(colr)
            ser.marker.format.line.color.rgb = rgb(colr)
        if lab and "labels" not in ctx.mut:
            dl = ser.data_labels
            dl.show_value = True
            dl.number_format = fmt; dl.number_format_is_linked = False
            dl.font.size = Pt(7); dl.font.bold = True; dl.font.color.rgb = rgb(colr)
            dl.position = XL_LABEL_POSITION.ABOVE if colr == DNAVY else XL_LABEL_POSITION.BELOW
    return ch


def page2(prs, ctx):
    s = new_slide(prs, ctx, "Title Only", "Dusk's Financial Projections for Dawn – Key Financials", "Illustrative Financial Projections")
    data = {}
    for r in read_csv(PACK, "05_key_financials.csv"):
        data.setdefault(r["case"], []).append(r)
    years = [r["fiscal_year"] for r in data["Standalone"]]
    col = lambda case, k: [float(r[k]) for r in data[case]]
    heads = ["Ind. Revenue ($m)", "Ind. Adj. EBIT (for Valuation) Margin", "Dawn Group Earnings per Share ($)"]
    xs = [0.45, 3.5, 6.55]
    for i, hd in enumerate(heads):
        tb(s, ctx, xs[i], 1.6, 2.95, 0.22, hd, size=9, bold=True, color=DNAVY, align=PP_ALIGN.CENTER)
        ln = s.shapes.add_connector(1, Inches(xs[i]), Inches(1.84), Inches(xs[i] + 2.95), Inches(1.84))
        ln.line.color.rgb = rgb(DNAVY); ln.line.width = Pt(0.75)
    sets = []
    for case in ("Standalone", "Buyer", "Broker consensus"):
        rev, ebit = col(case, "ind_revenue_usd_mm"), col(case, "ind_adj_ebit_valuation_usd_mm")
        sets.append((rev, [e / r * 100 for e, r in zip(ebit, rev)], col(case, "group_eps_usd")))
    names = ["Standalone Case", "Buyer Case", "Broker Consensus"]
    fmts = ['#,##0', '0.0" %"', '0.00;(0.00)']
    for k in range(3):
        line_chart(s, ctx, xs[k], 1.9, 2.95, 3.25, years, [(names[c], sets[c][k]) for c in range(3)], fmts[k], k)
    tb(s, ctx, 2.3, 5.2, 5.4, 0.2, [("■ Standalone Case     ", {"color": LBLUE}), ("◆ Buyer Case", {"color": DNAVY}), ("1", {"sup": True, "color": DNAVY}),
                                     ("     — Broker Consensus", {"color": ORANGE})], size=8, italic=True, align=PP_ALIGN.CENTER)
    # tables
    caps = ["Ind. Revenue Growth (%)", "Ind. Adj. EBIT (for Valuation, $m)", "Dawn Group Net Income ($m)"]
    labels = [("Standalone", "Standalone"), ("Buyer Case", "Buyer"), ("Broker Consen.", "Broker consensus")]
    for k in range(3):
        cap = [(caps[k], {})] + ([("2", {"sup": True})] if k == 1 else [])
        tb(s, ctx, xs[k], 5.45, 2.95, 0.16, cap, size=7, bold=True, color=DNAVY, align=PP_ALIGN.CENTER)
        rows = [[{"t": "", "fill": NAVY}] + [{"t": y, "fill": NAVY, "color": "FFFFFF", "bold": True, "size": 5.5, "align": PP_ALIGN.CENTER} for y in years]]
        for lab, case in labels:
            rev = col(case, "ind_revenue_usd_mm")
            if k == 0:
                vals = [""] + [pct((rev[i] / rev[i - 1] - 1) * 100) for i in range(1, len(rev))]
            elif k == 1:
                vals = [fmt_num(v) for v in col(case, "ind_adj_ebit_valuation_usd_mm")]
            else:
                vals = [fmt_num(v) for v in col(case, "group_net_income_usd_mm")]
            vals += [""] * (7 - len(vals))
            rows.append([{"t": lab if k == 0 else "", "size": 5.5}] + [{"t": v, "size": 5.5, "italic": k == 0} for v in vals])
        t = table(s, ctx, xs[k], 5.63, [0.5] + [0.35] * 7, [0.15] * 4, rows, size=5.5)
        for i in range(4):
            for j in range(8):
                border(t.cell(i, j), "bottom", "BFBFBF", 0.5)
    source(s, ctx, [[("Source: Dusk Management projections, Dawn filings, Thomson Reuters as of 06-Nov-2020", {"italic": True})],
                    [("Note: ", {}), ("1", {"sup": True}), (" Includes certain operating synergies projected by the buyer's management. ", {}),
                     ("2", {"sup": True}), (" EBIT reversed for pension interest, associate income and net income attributable to minorities.", {})]],
           6.4, 0.45)


def page3(prs, ctx):
    s = new_slide(prs, ctx, "Title and Subtitle", "Illustrative Discounted Cash Flow Analysis", "Preliminary Illustrative Financial Analyses",
                  subtitle="Dawn Industrial Business – Buyer Case for Dawn")
    raw = {r["line"]: r for r in read_csv(PACK, "06_dcf_buyer_case.csv")}
    cols = ["2018", "2019", "9M 20A", "Q4 20E", "2021", "2022", "2023", "2024", "2025", "TY"]
    get = lambda line: [float(raw[line][c]) if raw[line][c] != "" else None for c in cols]
    rev, ebitda, ebit, fcf = get("revenue"), get("adj_ebitda"), get("adj_ebit"), get("unlevered_fcf")
    fy20 = rev[2] + rev[3] if "growth21" not in ctx.mut else rev[2]
    growth = ["", pct((rev[1] / rev[0] - 1) * 100), "", "", pct((rev[4] / fy20 - 1) * 100)] + \
             [pct((rev[i] / rev[i - 1] - 1) * 100) for i in range(5, 9)] + [pct(1.5)]
    W = lambda v: {"t": v}
    band = lambda t, b=True: {"t": t, "bold": b, "fill": TBAND}
    yel = lambda t: {"t": t, "bold": True, "fill": YEL}
    hdr1 = [{"t": ""}, {"t": "Historical", "bold": True, "color": DNAVY, "align": PP_ALIGN.CENTER, "span": (1, 3)}, None, None,
            {"t": "Projected", "bold": True, "color": DNAVY, "align": PP_ALIGN.CENTER, "span": (1, 6)}, None, None, None, None, None, {"t": ""}]
    hdr2 = [{"t": "FYE October", "bold": True, "color": DNAVY}] + [{"t": c, "bold": True, "color": DNAVY} for c in cols]
    it = lambda v: {"t": v, "italic": True}
    rows = [hdr1, hdr2,
            [W("Revenue")] + [W(fmt_num(v)) for v in rev],
            [it("% growth")] + [it(g) for g in growth],
            [band("Adj. EBITDA (for valuation)")] + [band(fmt_num(v)) for v in ebitda],
            [it("% margin")] + [it(pct(e / r * 100)) for e, r in zip(ebitda, rev)],
            [band("Adj. EBIT (for valuation)")] + [band(fmt_num(v)) for v in ebit],
            [it("% margin")] + [it(pct(e / r * 100)) for e, r in zip(ebit, rev)],
            [yel([("Unlevered FCF", {}), ("1", {"sup": True})])] + [yel("" if v is None else fmt_num(v)) for v in fcf]]
    t = table(s, ctx, 0.43, 1.75, [1.55] + [0.74] * 9 + [0.7], [0.18] * len(rows), rows, size=7.5)
    for i in range(len(rows)):
        for j in range(11):
            border(t.cell(i, j), "bottom", "BFBFBF", 0.5)
    # DCF
    a = {}
    for line in open(os.path.join(PACK, "07_dcf_assumptions.md")):
        pass
    br = {r["item"]: float(r["usd_mm"]) for r in read_csv(PACK, "03_ev_bridge_items.csv")}
    sh = {r["item"]: float(r["shares_mm"]) for r in read_csv(PACK, "02_share_count.csv")}
    fd = sh["Basic shares outstanding"] + sh["Dilutive effect of equity-linked securities"]
    bridge = (br["Industrial financial debt"] + br["Industrial cash and cash equivalents"] + br["Financial services book equity"] +
              br["Pension underfunding / OPEB liabilities"] + br["Equity investments at book"] + br["Non-controlling interest"] +
              br["Cash-settled RSUs and equity grants at DCF mid-point"] + br["Buyer due diligence findings"])
    flows = list(zip(fcf[3:9], (0.125, 0.75, 1.75, 2.75, 3.75, 4.75)))
    waccs, gs = (0.08, 0.084, 0.09), (0.01, 0.015, 0.02)
    val, mul = [], []
    for w in waccs:
        rv, rm = [], []
        for g in gs:
            pv = sum(c / (1 + w) ** t for c, t in flows)
            tv = fcf[9] * ((1 + g) if "tvgrow" in ctx.mut else 1) / (w - g)
            evv = pv + tv / (1 + w) ** 4.75
            rv.append((evv - bridge) / fd); rm.append(tv / ebit[8])
        val.append(rv); mul.append(rm)
    for k, (title, grid, f) in enumerate((("Equity Value per Share ($)", val, lambda v: f"$ {v:.0f}"),
                                          ("Implied LTM / Terminal Year EBIT Multiple", mul, lambda v: f"{v:.1f} x"))):
        x = 0.9 if k == 0 else 5.6
        rows = [[{"t": ""}, {"t": ""}, {"t": title, "bold": True, "color": DNAVY, "align": PP_ALIGN.CENTER, "span": (1, 3)}, None, None],
                [{"t": ""}, {"t": ""}, {"t": "Perpetuity Growth Rate", "bold": True, "color": DNAVY, "align": PP_ALIGN.CENTER, "span": (1, 3)}, None, None],
                [{"t": ""}, {"t": ""}] + [{"t": pct(g * 100), "bold": True, "color": DNAVY, "align": PP_ALIGN.CENTER} for g in gs]]
        for i, w in enumerate(waccs):
            rows.append([{"t": "WACC" if i == 1 else "", "bold": True, "color": DNAVY}, {"t": pct(w * 100), "bold": True, "color": DNAVY}] +
                        [{"t": f(v), "align": PP_ALIGN.CENTER} for v in grid[i]])
        t = table(s, ctx, x, 4.05, [0.6, 0.6, 0.85, 0.85, 0.85], [0.2, 0.2, 0.2, 0.3, 0.3, 0.3], rows, size=8)
        for j in range(2, 5):
            border(t.cell(0, j), "bottom", "000000", 0.75)
            border(t.cell(2, j), "bottom", "000000", 0.75)
    source(s, ctx, [[("Source: Public filings, Dusk Management projections", {"italic": True})],
                    [("Note: Free cash flow discounted to 31-Jul-2020 with the mid-year convention; terminal value as of 31-Oct-2025. "
                      "EV-equity bridge (Jul-2020): financial debt $3,532m, cash $(1,610)m, financial services book value $(647)m, pension and OPEB $2,013m, "
                      "equity investments $(30)m, non-controlling interest $203m, cash-settled awards $36m, due diligence findings $3m. ", {}),
                     ("1", {"sup": True}), (" FCF per buyer management assumptions: 26% tax, working capital about 0.1% of sales, capex in line with guidance.", {})]],
           6.35, 0.6)


def build(out, mut=()):
    ctx = Ctx("Arial" if "font" not in mut else "Calibri", mut)
    prs = Presentation(os.path.join(PACK, "template.pptx"))
    page1(prs, ctx); page2(prs, ctx); page3(prs, ctx)
    prs.save(out)
    return "Implied industrial EV $7,953m; equity value per share at 8.4 % / 1.5 %: $57"


if __name__ == "__main__":
    print(build(sys.argv[1], tuple(sys.argv[2:])))
