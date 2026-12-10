"""Test build for MS-1 (not ground truth). Computes everything from the pack's data files.

Usage: ref_ib_ms1.py OUT.pptx [mutation ...]
Mutations: font palette slidenum swap labels linechart tsm endyear band order notes
"""
import os
import re
import sys

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from ref_common import Ctx, tb, table, copy_placeholder, border, read_csv, rgb, fmt_num

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "data", "task_files_ib", "MS-1")
NAVY, BLUE, GREEN, GOLD, CYAN, BAND = "0B2D6B", "1F3C99", "1F8A5B", "F2B224", "7DD0E6", "DCEBF7"
YEARS = ["2009A", "2010A", "2011E", "2012E", "2013E", "2014E"]


def pct(v, dec=1):
    s = f"{abs(v):.{dec}f}%"
    return f"({s})" if v < 0 else s


def new_slide(prs, ctx, layout, title, subtitle=None):
    s = prs.slides.add_slide(prs.slide_layouts.get_by_name(layout))
    s.shapes.title.text = title
    if subtitle:
        sub = [p for p in s.placeholders if p.placeholder_format.idx == 1][0]
        tf = sub.text_frame
        tf.text = ""
        for t, sup in subtitle:
            r = tf.paragraphs[0].add_run()
            r.text = t
            if sup:
                r.font._rPr.set("baseline", "30000")
    if "slidenum" not in ctx.mut:
        copy_placeholder(s, 12, slidenum=True, font=ctx.font)
    return s


def notes(s, ctx, items, y, h, x=0.35, w=9.3):
    if "notes" in ctx.mut:
        return
    paras = [[("Notes", {"bold": True})]] + [[(f"{i}. {t}", {})] for i, t in enumerate(items, 1)]
    tb(s, ctx, x, y, w, h, paras, size=7)


def sup(t, n):
    return [(t, {}), (n, {"sup": True})]


# ---------- page 1 ----------

def column_chart(s, ctx, x, y, w, h, series, fmt):
    cd = CategoryChartData()
    cd.categories = YEARS
    for name, vals in series:
        cd.add_series(name, vals)
    kind = XL_CHART_TYPE.LINE_MARKERS if "linechart" in ctx.mut else XL_CHART_TYPE.COLUMN_CLUSTERED
    ch = s.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_legend = False
    ch.has_title = False
    ch.font.size = Pt(6); ch.font.name = ctx.font
    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb("D9D9D9")
    va.tick_labels.font.size = Pt(6)
    va.tick_labels.number_format = fmt.replace('"$"', "") if "$" in fmt else "#,##0"
    va.tick_labels.number_format_is_linked = False
    va.format.line.fill.background()
    ch.category_axis.tick_labels.font.size = Pt(6)
    plot = ch.plots[0]
    if "linechart" not in ctx.mut:
        plot.gap_width = 60
        plot.overlap = 0
    colors = [GREEN, GOLD, CYAN]
    if "swap" in ctx.mut:
        colors = [GREEN, CYAN, GOLD]
    if "palette" in ctx.mut:
        colors[0] = "00B050"
    for ser, colr in zip(plot.series, colors):
        ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(colr)
        if "labels" not in ctx.mut:
            dl = ser.data_labels
            dl.show_value = True
            dl.number_format = fmt; dl.number_format_is_linked = False
            dl.font.size = Pt(5.5)
            dl.position = XL_LABEL_POSITION.OUTSIDE_END if "linechart" not in ctx.mut else XL_LABEL_POSITION.ABOVE
    return ch


def page1(prs, ctx):
    s = new_slide(prs, ctx, "Title, Subtitle and Sidebar", "Summary of Earth Financial Projections",
                  [("Based on Wall Street Research and Revised Management Case ", False), ("(1)", False)])
    data = {}
    for r in read_csv(PACK, "01_projections.csv"):
        data.setdefault(r["metric"], {}).setdefault(r["case"], {})[r["year"]] = float(r["value"])
    given = {(r["metric"], r["case"]): r for r in read_csv(PACK, "02_model_growth_rates.csv")}
    guide = [l.strip() for l in open(os.path.join(PACK, "03_guidance.md")) if l.startswith("- ")]
    paras = [[("2011 Management Public Guidance", {})]]
    for g in guide:
        item, rng = g[2:].split(": ")
        paras += [[("•  " + item, {})], [("     –  " + rng, {})]]
    tb(s, ctx, 0.35, 1.9, 2.3, 2.3, paras, size=10, color=BLUE)
    for k, (lab, colr) in enumerate((("Actual", GREEN), ("Street", GOLD), ("Revised Mgmt", CYAN))):
        tb(s, ctx, 0.35, 5.6 + k * 0.22, 0.14, 0.12, "", fill=colr, shape=1)
        tb(s, ctx, 0.55, 5.57 + k * 0.22, 1.6, 0.18, lab, size=8)
    specs = [
        ("Revenue ($MM)", "Revenue", "(2)", "$MM", '#,##0', "Growth", 0, 0),
        ("Adjusted EBITDA ($MM)", "Adjusted EBITDA", "(2,3)", "$MM", '#,##0', "Margin", 1, 0),
        ("Adjusted EPS ($ / share)", "Adjusted Earnings Per Share", "(2,4)", "$ / share", '"$"0.00', "Growth", 0, 1),
        ("Levered FCF ($MM)", "Levered Free Cash Flow", "(2,5)", "$MM", '#,##0', "Growth", 1, 1),
    ]
    for metric, head, mark, unit, fmt, kind, cx, cy in specs:
        d = data[metric]
        x, y = 2.95 + cx * 3.45, 1.78 + cy * 2.35
        tb(s, ctx, x, y, 2.05, 0.2, [(head + " ", {}), (mark, {"size": 6})], size=8.5, bold=True, color=BLUE)
        act = [d["Actual"].get(yr) for yr in YEARS]
        st = [d["Street"].get(yr) for yr in YEARS]
        mg = [d["Revised Management"].get(yr) for yr in YEARS]
        cagr = lambda v: ((v[5] / act[1]) ** 0.25 - 1) * 100
        tb(s, ctx, x + 2.08, y + 0.02, 1.17, 0.26, [[(f"Street 2010 – 2014E CAGR: {cagr(st):.0f}%", {})],
                                                 [(f"Mgmt 2010 – 2014E CAGR: {cagr(mg):.0f}%", {})]],
           size=5.5, line="000000", shape=1)
        tb(s, ctx, x, y + 0.2, 0.8, 0.14, unit, size=6)
        column_chart(s, ctx, x, y + 0.32, 3.25, 1.48, [("Actual", act), ("Street", st), ("Revised Mgmt", mg)], fmt)
        short = metric.split(" (")[0]
        if kind == "Growth" and (short, "Street") not in given:
            srow = ["", pct((act[1] / act[0] - 1) * 100), pct((st[2] / act[1] - 1) * 100)] + [pct((st[i] / st[i - 1] - 1) * 100) for i in (3, 4, 5)]
            mrow = ["", "", pct((mg[2] / act[1] - 1) * 100)] + [pct((mg[i] / mg[i - 1] - 1) * 100) for i in (3, 4, 5)]
        elif kind == "Growth":
            g = lambda c: [given[(short, c)][yr] for yr in ("2010A", "2011E", "2012E", "2013E", "2014E")]
            srow = [""] + [v + "%" if v and not v.startswith("(") else (v[:-1] + "%)" if v else "") for v in g("Street")]
            mrow = [""] + [v + "%" if v else "" for v in g("Mgmt")]
        else:
            srow = ["", pct(act[1] / data["Revenue ($MM)"]["Actual"]["2010A"] * 100)] + \
                   [pct(st[i] / data["Revenue ($MM)"]["Street"][YEARS[i]] * 100) for i in range(2, 6)]
            mrow = ["", ""] + [pct(mg[i] / data["Revenue ($MM)"]["Revised Management"][YEARS[i]] * 100) for i in range(2, 6)]
        rows = [[{"t": f"Street {kind}", "bold": True, "italic": True}] + [{"t": v, "italic": True, "align": PP_ALIGN.CENTER} for v in srow[1:]],
                [{"t": f"Mgmt {kind}", "bold": True, "italic": True}] + [{"t": v, "italic": True, "align": PP_ALIGN.CENTER} for v in mrow[1:]]]
        table(s, ctx, x, y + 1.82, [0.73] + [0.42] * 5, [0.14, 0.14], [[r[0]] + r[1:] for r in rows], size=6)
    notes(s, ctx, ["Street Case based on I/B/E/S consensus and Wall Street Research as of May 23, 2011; Revised Management Case based on Earth management guidance",
                   "2009A and 2010A are as reported", "Adjusted for stock based compensation",
                   "Adjustments include: non-cash interest expense, transaction related amortization and stock based compensation",
                   "2011 FCF excludes cash outflow related to $41MM cash acquisition of EquiClaim"], 6.35, 0.7, x=2.95, w=6.7)


# ---------- shared valuation inputs ----------

def capital():
    c = {r["item"]: float(r["value"]) for r in read_csv(PACK, "05_capitalization.csv")}
    return c["Basic Class A and Class B shares (mm)"], c["Options and warrants (mm)"], c["Weighted average exercise price ($)"], c


def shares_at(price, ctx):
    B, N, K, _ = capital()
    if "tsm" in ctx.mut:
        return B
    return B + max(0.0, N * (1 - K / price))


def price_from_equity(eq, ctx):
    B, N, K, _ = capital()
    if "tsm" in ctx.mut:
        return eq / B
    p = (eq + N * K) / (B + N)
    return p if p > K else eq / B


# ---------- page 2 ----------

def page2(prs, ctx):
    s = new_slide(prs, ctx, "Title Only", "Review of Mars Proposals")
    offers = read_csv(PACK, "04_offers.csv")
    m = {r["item"]: float(r["value"]) for r in read_csv(PACK, "06_metrics_and_synergies.csv")}
    _, _, _, cap = capital()
    adj = cap["Net debt and other adjustments at signing ($MM)"]
    px = [float(o["offer_price"]) for o in offers]
    eq = [p * shares_at(p, ctx) for p in px]
    av = [e + adj for e in eq]
    prem = [(p - float(o["unaffected_price_for_value_premium"])) * shares_at(p, ctx) for p, o in zip(px, offers)]
    pv_syn, run, cost = m["PV of synergies ($MM)"], m["Run-rate synergies ($MM)"], m["Cost to achieve synergies ($MM)"]
    capd = m["Capitalization multiple for synergies"] * run - cost
    e10, e11, eps = m["2010A EBITDA ($MM)"], m["2011E EBITDA, Street ($MM)"], m["2011E EPS, Street ($)"]
    C = lambda v, **k: dict({"t": v, "align": PP_ALIGN.RIGHT}, **k)
    L = lambda v, **k: dict({"t": v, "align": PP_ALIGN.LEFT}, **k)

    def line(label, metric, vals, **k):
        return [L(label, **k), C(metric, **k)] + [C(v, **k) for v in vals]
    band = BAND if "band" not in ctx.mut else None

    def section(label):
        return [L(label, bold=True, fill=band, span=(1, 8))] + [None] * 7
    dates = [o["offer_date"] for o in offers]
    rows = [[L(""), L(""), {"t": "Offer Date", "bold": True, "align": PP_ALIGN.CENTER, "span": (1, 3)}, None, None, L(""), L(""), L("")],
            [L(""), C("Metric", bold=True)] + [C(d, bold=True) for d in dates],
            line("Offer Price", "", [f"${p:.2f}" for p in px], bold=True),
            line("% increase from 3/22/2011", "", [""] + [f"{(p / px[0] - 1) * 100:.0f}%" for p in px[1:]], italic=True),
            line("Equity Value", "", [fmt_num(e) for e in eq]),
            line("Aggregate Value", "", [fmt_num(a, dollar=True) for a in av], bold=True),
            line("1-Day Premium", "", [f"{(p / float(o['one_day_ref_price']) - 1) * 100:.0f}%" for p, o in zip(px, offers)]),
            line("30-Day Premium", "", [f"{(p / float(o['thirty_day_avg_price']) - 1) * 100:.0f}%" for p, o in zip(px, offers)]),
            line("$ Value Premium", "", [fmt_num(v, dollar=True) for v in prem]),
            [L(sup("% of PV of Synergies ", "(1)")), C("")] + [C(f"{v / pv_syn * 100:.0f}%") for v in prem],
            [L(sup("% of Capitalized Synergies ", "(2)")), C("")] + [C(f"{v / capd * 100:.0f}%") for v in prem],
            line("2010A EBITDA Multiple", f"${e10:.0f}", [f"{a / e10:.1f}x" for a in av]),
            line("2011E EBITDA Multiple (Street)", f"${e11:.0f}", [f"{a / e11:.1f}x" for a in av]),
            [L(sup("2011E Post-Synergy EBITDA Multiple (Street) ", "(3)")), C(f"${e11 + run:.0f}")] +
            [C(f"{(a + cost) / (e11 + run):.1f}x") for a in av],
            line("2011E P/E Multiple (Street)", f"${eps:.2f}", [f"{p / eps:.1f}x" for p in px])]
    out = {}
    for r in read_csv(PACK, "07_bidder_model_output.csv"):
        out.setdefault(r["block"], []).append(r)
    cols = ["18.50", "19.25", "19.50", "20.00", "22.00", "24.00"]
    for blk, head in (("Accretion", "Mars Cash Accretion / Dilution with $100MM Run Rate Synergies (4)"),
                      ("ROIC", "Mars ROIC with $100MM Run Rate Synergies (5)")):
        rows.append(section(head))
        for r in out[blk]:
            rows.append(line("    " + r["case_year"], "", [r[c] + "%" for c in cols]))
    if "order" in ctx.mut:
        rows[4], rows[5] = rows[5], rows[4]
    tb(s, ctx, 0.35, 1.6, 4, 0.2, "$MM, except per share amounts", size=8, color=BLUE)
    t = table(s, ctx, 0.35, 1.85, [3.0, 0.8] + [0.95] * 6, [0.155] * len(rows), rows, size=7)
    for i in (1, 3, 5, 10, 14):
        for j in range(8):
            border(t.cell(i, j), "bottom", "000000" if i == 1 else "A6A6A6", 0.75 if i == 1 else 0.5)
    notes(s, ctx, ["Run rate synergies per management guidance. Synergies discounted at 9% WACC, 50% of run rate synergies in year 1, "
                   "100% from year 2, 0% PGR, cost to achieve equal to 100% of run rate synergies; $100MM of run rate synergies (PV of $577MM)",
                   "Synergies capitalized at 8.0x run rate of $100MM; assumes $100MM cost to achieve",
                   "Assumes $100MM run-rate synergies in 2011 included in EBITDA and $100MM cost to achieve included in AV",
                   "Excludes the impact of transaction amortization, stock-based compensation and non-cash interest expense",
                   "ROIC = [(EBITA + phased-in synergies) x (1 - tax rate)] / (transaction aggregate value + cost to achieve synergies)"],
          6.3, 0.75)
    return av


# ---------- page 3 ----------

def dcf_inputs():
    flows = [(float(r["unlevered_fcf_usd_mm"]), float(r["discount_period_years"])) for r in read_csv(PACK, "08_dcf_street_case.csv")]
    txt = open(os.path.join(PACK, "09_dcf_assumptions.md")).read()
    e16 = float(re.search(r"2016E EBITDA of \$([\d.]+)MM", txt).group(1))
    tfcf = float(re.search(r"Terminal-year FCF for implied growth \| \$([\d.]+)MM", txt).group(1))
    nd = float(re.search(r"\| Net debt \| \$([\d.]+)MM", txt).group(1))
    return flows, e16, tfcf, nd


def dcf(r, mult, ctx):
    flows, e16, tfcf, nd = dcf_inputs()
    shift = 0.5 if "endyear" in ctx.mut else 0
    pv = sum(c / (1 + r) ** (t + shift) for c, t in flows)
    tv_und = mult * e16
    tv = tv_und / (1 + r) ** 4.5
    av = pv + tv
    eq = av - nd
    return dict(pv=pv, tv=tv, av=av, nd=nd, eq=eq, pps=price_from_equity(eq, ctx),
                pgr=(tv_und * r - tfcf) / (tv_und + tfcf) * 100)


def page3(prs, ctx):
    s = new_slide(prs, ctx, "Title, Subtitle and Sidebar", "Earth Discounted Cash Flow Analysis",
                  [("Street Case ", False), ("(1)", False), (", 5-Year DCF, Exit Multiple", False)])
    tb(s, ctx, 0.35, 1.9, 2.3, 1.0, [[("•  Earth share price is $14.88 as of May 23, 2011", {})],
                                     [("•  Includes stock based compensation as a cash expense", {})]], size=9, color=BLUE)
    mults, rates = (8.0, 9.0, 10.0), (0.085, 0.09, 0.095)
    tb(s, ctx, 0.35, 3.55, 2.3, 0.2, "Discount Rate Sensitivity Analysis", size=8, bold=True, color=BLUE)
    tb(s, ctx, 0.35, 3.75, 2.3, 0.15, "$ per share", size=6)
    rows = [[{"t": ""}, {"t": "Exit Multiple", "bold": True, "align": PP_ALIGN.CENTER, "span": (1, 3)}, None, None],
            [{"t": "WACC", "bold": True, "align": PP_ALIGN.CENTER}] + [{"t": f"{m:.1f}x", "bold": True, "align": PP_ALIGN.CENTER} for m in mults]]
    for w in range(8, 15):
        rows.append([{"t": f"{w}%", "align": PP_ALIGN.CENTER}] +
                    [{"t": f"${dcf(w / 100, m, ctx)['pps']:.2f}", "align": PP_ALIGN.CENTER} for m in mults])
    t = table(s, ctx, 0.35, 3.95, [0.5, 0.6, 0.6, 0.6], [0.19] * len(rows), rows, size=7)
    for j in range(4):
        border(t.cell(1, j), "bottom", "000000", 0.75)
    tb(s, ctx, 2.95, 1.8, 6.6, 0.2, sup("Discounted Cash Flow Analysis ", "(2)"), size=9, bold=True, color=BLUE)
    tb(s, ctx, 2.95, 2.0, 6.6, 0.16, "$MM, unless otherwise noted", size=6)
    cells = [dcf(r, m, ctx) for m in mults for r in rates]
    band = BAND if "band" not in ctx.mut else None
    C = lambda v, **k: dict({"t": v, "align": PP_ALIGN.RIGHT}, **k)

    def line(label, key, f, **k):
        return [dict({"t": label, "align": PP_ALIGN.LEFT}, **k)] + [C(f(c), **k) for c in cells]

    def section(label):
        return [{"t": label, "bold": True, "fill": band, "align": PP_ALIGN.LEFT, "span": (1, 10)}] + [None] * 9
    rows = [[{"t": "Exit Multiple", "bold": True}] + sum([[{"t": f"{m:.1f}x", "bold": True, "align": PP_ALIGN.CENTER, "span": (1, 3)}, None, None] for m in mults], []),
            [{"t": "Discount Rate", "bold": True}] + [C(f"{r * 100:.1f}%", bold=True) for _ in mults for r in rates],
            section("Present Value of:"),
            line("Cash Flows", "pv", lambda c: fmt_num(c["pv"], dollar=True)),
            [{"t": sup("Terminal Value ", "(3)")}] + [C(fmt_num(c["tv"])) for c in cells],
            line("Aggregate Value", "av", lambda c: fmt_num(c["av"]), bold=True),
            [{"t": sup("Less: Net Debt ", "(4)")}] + [C(fmt_num(c["nd"])) for c in cells],
            line("Equity Value", "eq", lambda c: fmt_num(c["eq"]), bold=True),
            [{"t": sup("Equity Value / Share ", "(5)"), "bold": True}] + [C(f"${c['pps']:.2f}", bold=True) for c in cells],
            section("Terminal Value Analysis"),
            line("% Value in Cash Flows", "", lambda c: f"{c['pv'] / c['av'] * 100:.0f}%"),
            line("% Value in Terminal Value", "", lambda c: f"{c['tv'] / c['av'] * 100:.0f}%"),
            section("Implied Valuation Multiples"),
            line("AV / 2011E EBITDA", "", lambda c: f"{c['av'] / 303:.1f}x"),
            line("AV / 2012E EBITDA", "", lambda c: f"{c['av'] / 329:.1f}x"),
            line("Implied PGR", "", lambda c: pct(c["pgr"]))]
    if "order" in ctx.mut:
        rows[5], rows[7] = rows[7], rows[5]
    t = table(s, ctx, 2.95, 2.25, [1.6] + [0.56] * 9, [0.2] * len(rows), rows, size=7)
    for j in range(10):
        border(t.cell(1, j), "bottom", "000000", 0.75)
    notes(s, ctx, ["Based on Street projections which consist of median I/B/E/S consensus and Wall Street Research",
                   "Valuation date as of 6/30/2011",
                   "Based on 2016E EBITDA of $416MM, terminal FCF assumes CapEx = D&A in terminal year",
                   "Based on estimated net debt of $865MM as of 6/30/2011 and assumes minority interest accounted for by including Class B shares in basic shares calculation",
                   "All per share values based on dilution of options and warrants under the treasury stock method at each price assuming 115.82MM of basic Class A and Class B shares"],
          6.15, 0.8, x=2.95, w=6.7)
    return dcf(0.09, 9.0, ctx)["pps"]


def build(out, mut=()):
    ctx = Ctx("Arial" if "font" not in mut else "Calibri", mut)
    prs = Presentation(os.path.join(PACK, "template.pptx"))
    page1(prs, ctx)
    av = page2(prs, ctx)
    pps = page3(prs, ctx)
    prs.save(out)
    return f"Aggregate value at $22.00: ${av[4]:,.0f}mm; DCF equity value per share at 9.0x / 9.0%: ${pps:.2f}"


if __name__ == "__main__":
    print(build(sys.argv[1], tuple(sys.argv[2:])))
