"""Test build for BOFA-1 (not ground truth). Computes everything from the pack's data files.

Usage: ref_ib_bofa1.py OUT.pptx [mutation ...]
"""
import os
import statistics
import sys

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

from ref_common import Ctx, tb, table, copy_placeholder, border, read_csv, rgb, fmt_num

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "data", "task_files_ib", "BOFA-1")
NAVY, STEEL, BROWN, GREEN, MBLUE, RED = "012169", "81A1B6", "857464", "007749", "355482", "D21F3F"
C, L, R_ = PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.RIGHT


def new_slide(prs, ctx, title):
    s = prs.slides.add_slide(prs.slide_layouts.get_by_name("Title Only"))
    s.shapes.title.text = title
    if "slidenum" not in ctx.mut:
        copy_placeholder(s, 12, slidenum=True, font="Calibri")
    return s


def source(s, ctx, paras, y, h, x=0.35, w=9.3):
    size = 6 if "source" not in ctx.mut else 8
    tb(s, ctx, x, y, w, h, paras, size=size, italic=True)


def x1(v):
    return f"({abs(v):.1f}x)" if v < 0 else f"{v:.1f}x"


def p1(v):
    return f"({abs(v):.1f}%)" if v < 0 else f"{v:.1f}%"


def page1(prs, ctx, medians):
    s = new_slide(prs, ctx, "Transaction Summary")
    px = {r["item"]: float(r["usd_per_share"]) for r in read_csv(PACK, "01_offer_and_prices.csv")}
    sec = {r["security"]: float(r["number_mm"]) for r in read_csv(PACK, "02_dilutive_securities.csv")}
    br = [(r["item"], float(r["usd_mm"])) for r in read_csv(PACK, "03_ev_bridge.csv")]
    eb = read_csv(PACK, "04_pension_adj_ebitda.csv")
    offer = px["Offer price per share (all cash)"]
    opts = sec["Options"]
    strike = 34.15
    opt_net = opts - opts * strike / offer if offer > strike else 0
    if "tsm" in ctx.mut:
        opt_net = opts
    fd = sec["Basic shares outstanding"] + opt_net + sec["RSUs"] + sec["DSUs"] + sec["Series D convertible preference stock"] * 0.3125 + sec["Director deferred shares"]
    eq = offer * fd
    main_items = br[:9]
    ref_items = br[9:]
    ev = eq + sum(v for _, v in main_items)
    ev2 = ev + sum(v for _, v in ref_items)
    labels = {"Industrial financial debt": "Plus: Industrial Financial Debt", "Non-controlling interest": "Plus: Non-Controlling Interest",
              "Industrial cash and cash equivalents": "Less: Industrial Cash and Cash Equivalents",
              "Financial services book equity": "Less: Financial Services Book Equity", "Equity investments": "Less: Equity Investments",
              "Pension underfunding / OPEB liabilities": "Plus: Pension Underfunding / OPEB Liabilities",
              "Utilization of pension-related tax benefits": "Less: Utilization of Pension-Related Tax Benefits",
              "Cash-settled RSUs": "Plus: Cash-Settled RSUs", "2021E cash-settled grants": "Plus: 2021E Cash-Settled Grants",
              "Illustrative present value of U.S. NOLs": "Less: Illustrative Present Value of U.S. NOLs",
              "Buyer management due diligence findings": "Plus: Dusk Management Due Diligence Findings"}
    notes = {"Utilization of pension-related tax benefits": "(2)", "Illustrative present value of U.S. NOLs": "(6)"}
    sup = (lambda: {"sup": True}) if "sup" not in ctx.mut else (lambda: {})
    lab = lambda k: [(labels[k], {})] + ([(notes[k], sup())] if k in notes else [])
    hdr_fill = NAVY if "palette" not in ctx.mut else "1F4E79"
    rows = [[{"t": "Offer Price per Share (All-Cash)", "bold": True, "color": "FFFFFF", "fill": hdr_fill},
             {"t": f"${offer:.2f}", "bold": True, "color": "FFFFFF", "fill": hdr_fill}],
            [{"t": [("Premium / (Discount) to:", {"underline": True})], "bold": True}, ""]]
    for text, key in (("One-Day Prior to Initial Offer ($24.07) (1/30/2020)", "Close one day prior to initial offer"),
                      ("30-Day VWAP ($28.14) as of 1/30/2020", "30-day VWAP"), ("52-Week High ($39.15) as of 1/30/2020", "52-week high")):
        rows.append([{"t": text, "italic": True}, {"t": f"{(offer / px[key] - 1) * 100:.0f}%", "italic": True}])
    rows.append([{"t": [("Diluted Shares Outstanding (mm) ", {}), ("(1)", sup())], "align": PP_ALIGN.CENTER}, f"{fd:.3f}"])
    rows.append([{"t": "Implied Equity Value", "bold": True}, {"t": f"${eq:,.0f}", "bold": True}])
    for k, v in main_items:
        rows.append([{"t": lab(k)}, fmt_num(v)])
    rows.append([{"t": "Implied Pension Adj. Enterprise Value", "bold": True}, {"t": f"${ev:,.0f}", "bold": True}])
    rows.append([{"t": ""}, ""])
    rows.append([{"t": [("For Reference: Additional Adjustments (Included for Discounted Cash Flow Analysis Only)", {"underline": True})], "bold": True, "size": 7.5}, ""])
    for k, v in ref_items:
        rows.append([{"t": lab(k)}, fmt_num(v)])
    rows.append([{"t": "Implied Due Diligence Adj. Enterprise Value", "bold": True}, {"t": f"${ev2:,.0f}", "bold": True}])
    heights = [0.2] * len(rows)
    heights[-5] = 0.12
    t = table(s, ctx, 0.35, 1.15, [3.75, 0.95], heights, rows, size=8)
    for i in (6, 16):
        for j in range(2):
            border(t.cell(i, j), "top", "000000", 0.75)
    border(t.cell(len(rows) - 1, 0), "top", "000000", 0.75); border(t.cell(len(rows) - 1, 1), "top", "000000", 0.75)
    ytop = 1.15 + sum(heights[:-4]) - 0.03
    box = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.3), Inches(ytop), Inches(4.8), Inches(sum(heights[-4:]) + 0.06))
    box.fill.background(); box.line.color.rgb = rgb(RED); box.line.width = Pt(1)
    if "dash" not in ctx.mut:
        box.line.dash_style = 4
    # right: EBITDA multiples
    y = 1.15
    for case, title, note in (("Standalone", "Dusk Management Industrial Business Standalone Case for Dawn", "(3)"),
                              ("Management", "Dusk Management Industrial Business Management Case for Dawn", "(4)")):
        rr = [[{"t": title, "bold": True, "size": 7.5}, {"t": [("Pension Adj. EBITDA ", {}), (note, sup())], "bold": True, "align": C, "size": 7.5}, ""]]
        for r in eb:
            if r["case"] == case:
                v = float(r["industrial_pension_adj_ebitda_usd_mm"])
                rr.append([r["fiscal_year"], {"t": f"${v:,.0f}" if r["fiscal_year"] == "FY 2019A" else f"{v:,.0f}", "align": C}, x1(ev / v)])
        tt = table(s, ctx, 5.3, y, [2.6, 1.0, 0.75], [0.36] + [0.2] * 4, rr, size=8)
        for i in range(5):
            for j in range(3):
                border(tt.cell(i, j), "bottom", "BFBFBF", 0.5)
        y += 1.3
    # medians
    mm = [[{"t": ""}, {"t": [("Median of ", {}), ("(5)", sup())], "bold": True, "align": C, "span": (1, 2)}, None],
          [{"t": ""}, {"t": "Selected Publicly Traded Companies", "bold": True, "align": C}, {"t": "Selected Precedent Transactions", "bold": True, "align": C}],
          ["LTM", "", {"t": x1(medians["prec"]), "align": C}],
          ["FY 2021E", {"t": x1(medians["21"]), "align": C}, ""],
          ["FY 2022E", {"t": x1(medians["22"]), "align": C}, ""]]
    tm = table(s, ctx, 6.3, 3.9, [0.95, 1.2, 1.2], [0.2, 0.5, 0.22, 0.22, 0.22], mm, size=8)
    for j in range(3):
        border(tm.cell(1, j), "bottom", "000000", 0.75)
    frame = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.28), Inches(3.88), Inches(3.39), Inches(1.4))
    frame.fill.background(); frame.line.color.rgb = rgb("808080"); frame.line.width = Pt(0.75)
    source(s, ctx, [[("Source: Dusk Management, Dawn Filings, Bloomberg, FactSet and Wall Street Research as of November 6, 2020.", {})],
                    [("Note: USD in millions, except per share amounts.", {})],
                    [("(1) Treasury stock method at the offer price: 99.576mm basic shares, 1.015mm options (weighted average strike $34.15), 0.307mm RSUs, "
                      "0.060mm DSUs, 0.070mm Series D preferred at 0.3125, and 0.024mm director deferred shares.", {})],
                    [("(2) Pension-related tax benefits per buyer management, at an 8% discount rate. (3) and (4) Multiples use EBITDA already adjusted for "
                      "pension / OPEB: EV adjustment $1,791mm; EBITDA adjustments $6mm (FY2019A), ($48mm), ($47mm), ($67mm). (5) As presented on pages 2 and 3. "
                      "(6) U.S. NOLs of $2,247mm, Section 382 limit, 25% tax, 8% discount rate.", {})]], 6.35, 0.65)


def page2(prs, ctx):
    s = new_slide(prs, ctx, "Selected Publicly Traded Companies")
    comps = read_csv(PACK, "05_trading_comps.csv")
    keys = ["ev_pen_adj_ebitda_2021E_x", "ev_pen_adj_ebitda_2022E_x", "rev_cagr_2019_2021E_pct", "ebitda_cagr_2019_2021E_pct",
            "ebitda_margin_2021E_pct", "ebit_margin_2021E_pct", "net_debt_to_2020E_ebitda_x"]
    kinds = ["x", "x", "%", "%", "%", "%", "x"]
    f = lambda v, k: x1(v) if k == "x" else p1(v)
    h = {"bold": True, "align": C, "size": 7}
    rows = [[{"t": "", **h}, {"t": "Price as of", **h}, {"t": "% of", **h}, {"t": "Market", **h}, {"t": [("Adj. Enterprise", {})], **h},
             {"t": [("EV / Pen. Adj. EBITDA ", {}), ("(1)", {"sup": True})], **h, "span": (1, 2)}, None,
             {"t": "2019 - 2021E CAGR", **h, "span": (1, 2)}, None, {"t": "2021E", **h, "span": (1, 2)}, None, {"t": "Net Debt /", **h}],
            [{"t": "Company", **h}, {"t": "11/06/2020", **h}, {"t": "52-Wk High", **h}, {"t": "Value", **h},
             {"t": [("Value ", {}), ("(1)", {"sup": True})], **h}, {"t": "2021E", **h}, {"t": "2022E", **h}, {"t": "Rev.", **h},
             {"t": "EBITDA", **h}, {"t": "EBITDA %", **h}, {"t": "EBIT %", **h}, {"t": "'20E EBITDA", **h}]]
    groups = [("Truck OEMs", "Truck OEMS", STEEL), ("Capital Goods", "Capital Goods", BROWN), ("CV Suppliers", "CV Suppliers", GREEN)]
    fills = []
    peers = []
    for g, label, colr in groups:
        if "groupfill" in ctx.mut and g == "Capital Goods":
            colr = STEEL
        rows.append([{"t": label, "bold": True, "color": "FFFFFF", "fill": colr}] + [{"t": "", "fill": colr}] * 11)
        members = [c for c in comps if c["group"] == g]
        for n, c in enumerate(members):
            peers.append(c)
            d = n == 0
            rows.append([{"t": c["company"]}, f"${float(c['price_11_06_2020']):.2f}" if d else f"{float(c['price_11_06_2020']):.2f}",
                         f"{float(c['pct_of_52wk_high']):.0f}%", f"${float(c['market_value_usd_mm']):,.0f}" if d else f"{float(c['market_value_usd_mm']):,.0f}",
                         f"${float(c['adj_ev_usd_mm']):,.0f}" if d else f"{float(c['adj_ev_usd_mm']):,.0f}"] +
                        [f(float(c[k]), kd) for k, kd in zip(keys, kinds)])
        med = [statistics.median(float(c[k]) for c in members) for k in keys]
        rows.append([{"t": ""}, "", "", "", {"t": "Median:", "bold": True, "color": "FFFFFF", "fill": colr}] +
                    [{"t": f(v, kd), "bold": True, "color": "FFFFFF", "fill": colr} for v, kd in zip(med, kinds)])
    pool = peers if "dawnmed" not in ctx.mut else peers + [c for c in comps if c["group"] == "Dawn"]
    med_all = [statistics.median(float(c[k]) for c in pool) for k in keys]
    rows.append([{"t": ""}, "", "", "", {"t": "Median of All:", "bold": True, "color": "FFFFFF", "fill": MBLUE}] +
                [{"t": f(v, kd), "bold": True, "color": "FFFFFF", "fill": MBLUE} for v, kd in zip(med_all, kinds)])
    rows.append([{"t": ""}] + [""] * 11)
    dawn_rows = []
    for c, note in zip([c for c in comps if c["group"] == "Dawn"], ("(2)", "(2)(3)")):
        dawn_rows.append(len(rows))
        rows.append([{"t": [(c["company"], {"bold": True}), (note, {"sup": True})]}, f"${float(c['price_11_06_2020']):.2f}",
                     f"{float(c['pct_of_52wk_high']):.0f}%", f"${float(c['market_value_usd_mm']):,.0f}", f"${float(c['adj_ev_usd_mm']):,.0f}"] +
                    [f(float(c[k]), kd) for k, kd in zip(keys, kinds)])
    heights = [0.17, 0.17] + [0.205] * (len(rows) - 2)
    t = table(s, ctx, 0.2, 0.95, [1.55] + [0.68] * 11, heights, rows, size=7)
    for j in range(12):
        border(t.cell(1, j), "bottom", "000000", 0.75)
        for i in dawn_rows:
            border(t.cell(i, j), "top", "000000", 0.75); border(t.cell(i, j), "bottom", "000000", 0.75)
    for i in dawn_rows:
        border(t.cell(i, 0), "left", "000000", 0.75); border(t.cell(i, 11), "right", "000000", 0.75)
    source(s, ctx, [[("Source: Dusk Management, Dawn filings, Dusk filings, other public filings and FactSet as of November 6, 2020.", {})],
                    [("Note: USD in millions, except per share data. All items fiscalised to Dawn's 31 October year end. Revenue, EBIT and EBITDA are industrial "
                      "only, adjusted for pension costs and IFRS capitalised development costs.", {})],
                    [("(1) Industrial adj. enterprise value: equity value less industrial cash, plus industrial debt, preferred and minorities, less unconsolidated "
                      "investments; adjusted for pension / OPEB and financial services book value. (2) Market price as of January 30, 2020. (3) Buyer management "
                      "standalone case.", {})]], 6.4, 0.6)
    return statistics.median(float(c[keys[0]]) for c in pool), statistics.median(float(c[keys[1]]) for c in pool)


def page3(prs, ctx):
    s = new_slide(prs, ctx, "Selected Precedent Transactions")
    deals = read_csv(PACK, "06_precedent_transactions.csv")
    h = {"bold": True, "color": "FFFFFF", "fill": NAVY, "align": C, "anchor": MSO_ANCHOR.BOTTOM}
    rows = [[{"t": [[("Announcement", {})], [("Date", {})]], **h}, {"t": "Acquiror", **h}, {"t": "Target", **h},
             {"t": [[("Industrial Pen. Adj.", {})], [("EV (€bn)", {})]], **h},
             {"t": [[("Industrial", {})], [("Pen. Adj. EV", {})], [("/ LTM EBITDA", {})]], **h}]]
    seq = deals if "order" not in ctx.mut else [deals[1], deals[0]] + deals[2:]
    for n, d in enumerate(seq):
        ev = float(d["industrial_pen_adj_ev_eur_bn"])
        rows.append([{"t": d["announcement"], "align": C}, {"t": d["acquiror"], "align": C}, {"t": d["target"], "align": C},
                     {"t": f"€ {ev:.1f}" if n == 0 else f"{ev:.1f}", "align": C}, {"t": f"{float(d['ev_ltm_ebitda_x']):.1f}x", "align": C}])
    m = [float(d["ev_ltm_ebitda_x"]) for d in deals]
    band = {"bold": True, "color": "FFFFFF", "fill": NAVY}
    rows.append([{"t": "", "fill": NAVY}, {"t": "", "fill": NAVY}, {"t": "", "fill": NAVY}, {"t": "Mean:", **band, "align": R_},
                 {"t": f"{statistics.mean(m):.1f}x", **band, "align": C}])
    rows.append([{"t": "", "fill": NAVY}, {"t": "", "fill": NAVY}, {"t": "", "fill": NAVY}, {"t": "Median:", **band, "align": R_},
                 {"t": f"{statistics.median(m):.1f}x", **band, "align": C}])
    t = table(s, ctx, 1.15, 1.5, [1.35, 1.6, 2.2, 1.35, 1.35], [0.62] + [0.78] * 4 + [0.22, 0.22], rows, size=9)
    for i in range(1, 5):
        for j in range(5):
            border(t.cell(i, j), "bottom", "BFBFBF", 0.5)
    source(s, ctx, [[("Source: Public filings, Wall Street Research, FactSet, Mergermarket and other publicly available sources.", {})],
                    [("Note: EUR in billions.", {})]], 6.75, 0.3)
    return statistics.median(m)


def build(out, mut=()):
    ctx = Ctx("Calibri" if "font" not in mut else "Arial", mut)
    prs = Presentation(os.path.join(PACK, "template.pptx"))
    tmp = Presentation(os.path.join(PACK, "template.pptx"))
    m21, m22 = page2(tmp, ctx)
    prec = page3(tmp, ctx)
    page1(prs, ctx, {"21": m21, "22": m22, "prec": prec})
    page2(prs, ctx)
    page3(prs, ctx)
    prs.save(out)
    return "Diluted shares 100.225mm; implied pension adj. enterprise value $7,745mm"


if __name__ == "__main__":
    print(build(sys.argv[1], tuple(sys.argv[2:])))
