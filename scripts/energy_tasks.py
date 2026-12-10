"""Long-horizon task: initiation report on a fictional energy company.
Ten source files with planted traps, ten hand-computed tables, a 20-slide English deck in a strict bank house style, and a workbook.
Writes data/task_files_energy/<case>/ (S01..S10 + 00_brief.md) and data/gold/energy_tasks.json.
"""
import csv, json, math, os, random, statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS, MCF_PER_BOE, MMBTU_PER_MCF = 365, 6, 1.037
FY = ["FY2025", "FY2026"]
QUARTERS = ["2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3"]
FYQ = {"FY2025": QUARTERS[0:4], "FY2026": QUARTERS[4:8]}
MONTHS = [f"{y}-{m:02d}" for y, m in [(2024 + (6 + k) // 12, (6 + k) % 12 + 1) for k in range(29)]]  # 2024-07 .. 2026-11
FY26_MONTHS = MONTHS[12:24]

CASES = [
    dict(id="E-A", seed=101, name="Northvale Energy", ticker="NVE", ga_renew=0.30, oil_v=12.00, gas_v=0.60, ren_v=1.10, upside=0.28,
         peers=["Halden Petroleum", "Stoneriver Resources", "Kestrel Basin Corp", "Lumen Offshore", "Brightwater Energy", "Corrib Hydrocarbons"],
         ccy=["USD", "CAD", "USD", "EUR", "CAD", "USD"], delisted=2),
    dict(id="E-B", seed=202, name="Ridgeline Energy", ticker="RGE", ga_renew=0.25, oil_v=11.50, gas_v=0.55, ren_v=1.20, upside=0.05,
         peers=["Arden Oil & Gas", "Northfork Resources", "Pellham Energy", "Saltire Offshore", "Westmark Petroleum", "Tamsin Energy"],
         ccy=["CAD", "USD", "EUR", "USD", "USD", "CAD"], delisted=4),
]

# ---------------------------------------------------------------- table specs (labels are exact; fmt per column)
# fmt kinds: n0/n1/n2 numbers, p1 percent with 1 decimal, x1/x2 multiples
TABLES = {
    "T01": dict(slide=5, head=["Product", "FY2025A (kboe/d)", "FY2026A (kboe/d)", "YoY (%)"], rows=["Oil", "Natural gas", "Total"],
                fmt=["n1", "n1", "p1"], totals=["Total"], src=["S01"]),
    "T02": dict(slide=6, head=["Product", "Benchmark", "Realized", "Spread", "Spread (%)"], rows=["Oil ($/bbl)", "Natural gas ($/MMBtu)"],
                fmt=["n2", "n2", "n2", "p1"], totals=[], src=["S03", "S04"]),
    "T03": dict(slide=7, head=["$/boe", "FY2025A", "FY2026A"], rows=["Lease operating expense", "Transportation", "Production taxes", "Upstream G&A",
                                                                   "Cash cost", "DD&A", "Total cost"],
                fmt=["n2", "n2"], totals=["Cash cost", "Total cost"], src=["S01"]),
    "T04": dict(slide=8, head=["Item", "US$m"], rows=["FY2025A EBITDA", "Volume", "Price", "Upstream costs", "Renewables", "FY2026A EBITDA"],
                fmt=["n1"], totals=["FY2025A EBITDA", "FY2026A EBITDA"], src=["S01", "S04"]),
    "T05": dict(slide=9, head=["Product", "1P reserves", "FY2026A production", "R/P (years)"], rows=["Oil (MMbbl)", "Natural gas (Bcf)", "Total (MMboe)"],
                fmt=["n1", "n1", "n1"], totals=["Total (MMboe)"], src=["S01", "S07"]),
    "T06": dict(slide=10, head=["US$m", "Original guidance", "Revised guidance", "Actual", "Variance", "Variance (%)"], rows=["Upstream", "Renewables", "Total"],
                fmt=["n1", "n1", "n1", "n1", "p1"], totals=["Total"], src=["S01", "S06"]),
    "T07": dict(slide=12, head=["Company", "Market cap", "Net debt", "EV", "EBITDA", "EV/EBITDA (x)"], rows=None,
                fmt=["n1", "n1", "n1", "n1", "x1"], totals=["Peer median"], src=["S01", "S04", "S08", "S09"]),
    "T08": dict(slide=13, head=["Item", "Value"], rows=["Oil reserves value ($m)", "Gas reserves value ($m)", "Renewables value ($m)", "Gross asset value ($m)",
                                                     "Less: net debt ($m)", "Net asset value ($m)", "Shares outstanding (m)", "NAV per share ($)"],
                fmt=["n1"], row_fmt={"NAV per share ($)": "n2"}, totals=["Gross asset value ($m)", "Net asset value ($m)", "NAV per share ($)"], src=["S01", "S07"]),
    "T09": dict(slide=15, head=["Product", "Emissions (ktCO2e)", "Intensity (kgCO2e/boe)", "Carbon cost ($m)", "Unit cost ($/boe)"], rows=["Oil", "Natural gas", "Total"],
                fmt=["n1", "n1", "n1", "n2"], totals=["Total"], src=["S01", "S09"]),
    "T10": dict(slide=16, head=["US$m", "EBITDA", "Interest and tax", "Capex", "FCF", "Dividends", "Cover (x)"], rows=["FY2025A", "FY2026A"],
                fmt=["n1", "n1", "n1", "n1", "n1", "x2"], totals=[], src=["S01", "S02", "S04"]),
}
CHART1_CATS = TABLES["T04"]["rows"]
CHART2_CATS = ["FY2024A", "FY2025A", "FY2026A"]
CHART2_SERIES = "Operating capacity (MW)"
FF_CATS = ["52-week trading range", "Peer EV/EBITDA (low to high)", "NAV (asset values +/-10%)"]
FF_SERIES = ["Low", "Range"]
SOURCE_SLIDES = {5: ["S01"], 6: ["S03", "S04"], 7: ["S01"], 8: ["S01", "S04"], 9: ["S01", "S07"], 10: ["S01", "S06"], 11: ["S01"],
                 12: ["S01", "S04", "S08", "S09"], 13: ["S01", "S07"], 14: ["S01", "S04", "S07", "S08", "S09"], 15: ["S01", "S09"], 16: ["S01", "S02", "S04"]}
FIXED_TITLES = {2: "Table of contents", 3: "Investment summary", 4: "Company overview", 17: "Key risks", 18: "Appendix: data sources",
                19: "Appendix: key assumptions", 20: "Analyst certification and disclosures"}
TOC = [("Investment summary", 3), ("Company overview", 4), ("Production and pricing", 5), ("Costs and earnings", 7), ("Reserves and capital", 9),
       ("Renewables", 11), ("Peers and valuation", 12), ("Carbon and shareholder returns", 15), ("Risks", 17), ("Appendix", 18)]


def section_of(i):
    """Section tracker text for page i (2..20)."""
    if i == 2:
        return "CONTENTS"
    name = [a for a, p in TOC if p <= i][-1]
    return name.upper()


UNITS = {5: "Production by product, kboe/d unless noted; fiscal years end 30 June", 6: "FY2026A realized versus benchmark prices",
         7: "Unit costs, US$ per boe", 8: "FY2025A to FY2026A EBITDA bridge, US$ in millions",
         9: "Proved (1P) reserves at 30 June 2026 and reserve life", 10: "FY2026A capital expenditure versus guidance, US$ in millions",
         11: "Renewables operating capacity at fiscal year end, MW", 12: "Trading comparables, US$ in millions unless noted",
         13: "Net asset value, US$ in millions unless noted", 14: "Implied value per share, US$",
         15: "FY2026A Scope 1 emissions and carbon cost", 16: "Free cash flow and dividend cover, US$ in millions"}
# key result cell per table (row, value column), shaded and repeated in the page title
HIGHLIGHT = {"T01": (2, 1), "T02": (0, 3), "T03": (4, 1), "T04": (5, 0), "T05": (2, 2), "T06": (2, 4), "T07": (0, 4), "T08": (7, 0),
             "T09": (2, 2), "T10": (1, 5)}
SIGN_COLORED = {"T01": [2], "T02": [3], "T06": [4]}   # value columns coloured by sign
SECTION_BAR = "Active peers"                          # T07: merged navy row between the company and its peers
FOOTNOTES = {"T02": ("Natural gas ($/MMBtu)", "(1) Realized gas price converted from $/Mcf at 1.037 MMBtu per Mcf."),
             "T07": (None, "(1) Market capitalization at the 30 June 2026 close; EBITDA for FY2026A."),
             "T08": ("NAV per share ($)", "(1) Based on ordinary shares outstanding at 30 June 2026.")}
FIRM = "Ashgrove Research"
CONFIDENTIAL = "Confidential \u2013 Preliminary Draft"
FOOTER = "See the disclosures on page 20."
DISCLAIMER = ["Analyst certification: The views in this report reflect the analyst's independent judgment based on the sources listed in the appendix.",
              "Disclosures: This report is a training exercise. All companies named are fictional, and nothing in it is investment advice."]
NO_STYLE = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"   # PowerPoint table style "No Style, No Grid"
LATIN = "Arial"
SIZES = {28, 22, 14, 12, 10, 9, 8}
BLACK, NAVY, GRAY, WHITE, RED, GREEN = "000000", "0B2D5B", "595959", "FFFFFF", "C00000", "00843D"
COLORS = {BLACK, NAVY, GRAY, WHITE, RED, GREEN}
PALE, RULE_BLUE, RULE_GRAY = "DCE6F1", "4A7EBB", "A6A6A6"
BUL1, BUL2 = "\u25aa", "\u2013"   # level-1 small square, level-2 en dash
RATINGS = ("Overweight", "Equal-weight", "Underweight")


def rd(x, n=1):
    return round(x, n)


def fmt(v, kind):
    """Gold display string: thousands separators, parentheses for negatives."""
    if v is None:
        return "–"
    d = int(kind[1])
    if kind[0] == "p":
        s = f"{abs(v) * 100:,.{d}f}%"
    elif kind[0] == "x":
        s = f"{abs(v):,.{d}f}x"
    else:
        s = f"{abs(v):,.{d}f}"
    return f"({s})" if v < 0 and float(s.strip("%x").replace(",", "")) != 0 else s


# ---------------------------------------------------------------- facts
def gen(c):
    r = random.Random(c["seed"])
    u = r.uniform
    f = {"name": c["name"], "ticker": c["ticker"]}
    oil, gas = {}, {}
    oil["FY2025"] = rd(u(85, 115)); oil["FY2026"] = rd(oil["FY2025"] * (1 + u(-0.03, 0.08)))
    gas["FY2025"] = rd(u(300, 480)); gas["FY2026"] = rd(gas["FY2025"] * (1 + u(-0.05, 0.10)))
    po = {"FY2025": rd(u(72, 80), 2), "FY2026": rd(u(63, 71), 2)}
    pg = {"FY2025": rd(u(2.4, 3.2), 2), "FY2026": rd(u(2.9, 3.7), 2)}
    f.update(oil=oil, gas=gas, p_oil=po, p_gas=pg)
    cap = {"FY2024": round(u(500, 700) / 10) * 10}
    cap["FY2025"] = cap["FY2024"] + round(u(150, 250) / 10) * 10
    cap["FY2026"] = cap["FY2025"] + round(u(200, 350) / 10) * 10
    f["cap"] = cap
    L = {k: {} for k in ["loe", "tr", "tax", "dda", "up_rev", "rr", "ro", "ga"]}
    for y in FY:
        kboe = oil[y] + gas[y] / MCF_PER_BOE
        L["up_rev"][y] = oil[y] * DAYS * po[y] / 1000 + gas[y] * DAYS * pg[y] / 1000
        L["loe"][y] = rd(kboe * DAYS * u(9, 12) / 1000)
        L["tr"][y] = rd(kboe * DAYS * u(2, 3.5) / 1000)
        L["tax"][y] = rd(L["up_rev"][y] * u(0.05, 0.07))
        L["dda"][y] = rd(kboe * DAYS * u(14, 18) / 1000)
        L["ga"][y] = rd(u(110, 160))
    L["rr"]["FY2025"] = rd(u(90, 130))
    L["rr"]["FY2026"] = rd(L["rr"]["FY2025"] * cap["FY2026"] / cap["FY2025"] * u(0.95, 1.05))
    for y in FY:
        L["ro"][y] = rd(L["rr"][y] * u(0.32, 0.38))
    f["pl"] = L
    s = c["ga_renew"]
    eb = {y: L["up_rev"][y] - L["loe"][y] - L["tr"][y] - L["tax"][y] - L["ga"][y] + L["rr"][y] - L["ro"][y] for y in FY}
    f["capex"] = {y: {"up": rd(eb[y] * u(0.38, 0.46)), "ren": rd(eb[y] * u(0.08, 0.12))} for y in FY}
    a26 = f["capex"]["FY2026"]
    f["guid"] = {"orig_up": round(a26["up"] * (1 + u(0.04, 0.12)) / 5) * 5, "rev_up": round(a26["up"] * (1 + u(-0.04, 0.04)) / 5) * 5,
                 "ren": round(a26["ren"] * (1 + u(-0.08, 0.06)) / 5) * 5, "fy27_up": round(a26["up"] * u(1.05, 1.2) / 5) * 5}
    f["div"] = {y: rd(eb[y] * u(0.14, 0.18)) for y in FY}
    # quarterly cash interest and taxes, with a restated quarter in FY2026
    it = {}
    for y in FY:
        tot = eb[y] * u(0.13, 0.17)
        w = [u(0.8, 1.2) for _ in range(4)]
        for q, wi in zip(FYQ[y], w):
            it[q] = {"int": rd(tot * wi / sum(w) * 0.4), "tax": rd(tot * wi / sum(w) * 0.6)}
    it["2026Q3"] = {"int": rd(it["2026Q2"]["int"] * 1.03), "tax": rd(it["2026Q2"]["tax"] * 0.95)}
    f["it"] = it
    f["it_original_2026Q1_tax"] = rd(it["2026Q1"]["tax"] * u(0.85, 0.92))
    f["debt"], f["cash"] = rd(u(1500, 2500)), rd(u(300, 700))
    f["shares"] = rd(u(150, 250))
    f["shares_wavg"] = rd(f["shares"] * u(1.01, 1.03))
    f["res"] = {"1P": {"oil_mmbbl": rd(oil["FY2026"] * DAYS / 1000 * u(8, 12)), "gas_bcf": rd(gas["FY2026"] * DAYS / 1000 * u(7, 11))}}
    f["res"]["2P"] = {k: rd(v * u(1.3, 1.5)) for k, v in f["res"]["1P"].items()}
    f["res"]["prior_1P"] = {k: rd(v * u(0.95, 1.03)) for k, v in f["res"]["1P"].items()}
    f["em"] = {"oil": rd(oil["FY2026"] * DAYS * u(18, 25) / 1000), "gas": rd(gas["FY2026"] / MCF_PER_BOE * DAYS * u(10, 15) / 1000),
               "scope2": rd(u(150, 300))}
    # markets
    f["fx"] = {q: {"eur_avg": rd(u(1.07, 1.16), 4), "eur_end": rd(u(1.07, 1.16), 4), "cad_avg": rd(u(1.33, 1.40), 4),
                   "cad_end": rd(u(1.33, 1.40), 4), "eua": rd(u(60, 85), 2)} for q in QUARTERS}
    f["brent"] = {m: rd(po["FY2026"] + u(2, 6) if m in FY26_MONTHS else u(70, 85), 2) for m in MONTHS}
    hh_mid = pg["FY2026"] / MMBTU_PER_MCF
    f["hh"] = {m: rd(hh_mid + u(0.15, 0.6) if m in FY26_MONTHS else u(2.2, 3.5), 3) for m in MONTHS}
    f["brent_prelim_jun"], f["hh_prelim_jun"] = rd(f["brent"]["2026-06"] + 1.4, 2), rd(f["hh"]["2026-06"] - 0.12, 3)
    peers = []
    for k, (nm, cc) in enumerate(zip(c["peers"], c["ccy"])):
        e = rd(u(500, 2500))
        ev = e * u(3.2, 5.8)
        nd = rd(ev * u(0.15, 0.35))
        sh = rd(u(100, 400))
        px = rd((ev - nd) / sh, 2)
        peers.append({"company": nm, "status": "Delisted (acquired 2026-03)" if k == c["delisted"] else "Active", "currency": cc,
                      "share_price_local": px, "shares_out_m": sh, "net_debt_local_m": nd, "ebitda_ltm_jun2026_local_m": e})
    f["peers"] = peers
    f["nav_assump"] = {"oil_v": c["oil_v"], "gas_v": c["gas_v"], "ren_v": c["ren_v"]}
    return f, eb


# ---------------------------------------------------------------- gold
def solve(c, f):
    o, g, L, s = f["oil"], f["gas"], f["pl"], c["ga_renew"]
    kboe = {y: o[y] + g[y] / MCF_PER_BOE for y in FY}
    T = {}
    gk = {y: g[y] / MCF_PER_BOE for y in FY}
    T["T01"] = [[o["FY2025"], o["FY2026"], o["FY2026"] / o["FY2025"] - 1], [gk["FY2025"], gk["FY2026"], gk["FY2026"] / gk["FY2025"] - 1],
                [kboe["FY2025"], kboe["FY2026"], kboe["FY2026"] / kboe["FY2025"] - 1]]
    brent = statistics.mean(f["brent"][m] for m in FY26_MONTHS)
    hh = statistics.mean(f["hh"][m] for m in FY26_MONTHS)
    ro_, rg_ = f["p_oil"]["FY2026"], f["p_gas"]["FY2026"] / MMBTU_PER_MCF
    T["T02"] = [[brent, ro_, ro_ - brent, ro_ / brent - 1], [hh, rg_, rg_ - hh, rg_ / hh - 1]]
    pb = lambda m, y: m * 1000 / (kboe[y] * DAYS)
    rows = []
    for y in FY:
        a = [pb(L["loe"][y], y), pb(L["tr"][y], y), pb(L["tax"][y], y), pb(L["ga"][y] * (1 - s), y)]
        cash = sum(a)
        d = pb(L["dda"][y], y)
        rows.append(a + [cash, d, cash + d])
    T["T03"] = [[rows[0][i], rows[1][i]] for i in range(7)]
    up_cost = {y: L["loe"][y] + L["tr"][y] + L["tax"][y] + L["ga"][y] * (1 - s) for y in FY}
    ren = {y: L["rr"][y] - L["ro"][y] - L["ga"][y] * s for y in FY}
    eb = {y: L["up_rev"][y] - up_cost[y] + ren[y] for y in FY}
    po, pg = f["p_oil"], f["p_gas"]
    vol = ((o["FY2026"] - o["FY2025"]) * po["FY2025"] + (g["FY2026"] - g["FY2025"]) * pg["FY2025"]) * DAYS / 1000
    price = ((po["FY2026"] - po["FY2025"]) * o["FY2026"] + (pg["FY2026"] - pg["FY2025"]) * g["FY2026"]) * DAYS / 1000
    bridge = [eb["FY2025"], vol, price, -(up_cost["FY2026"] - up_cost["FY2025"]), ren["FY2026"] - ren["FY2025"], eb["FY2026"]]
    assert abs(sum(bridge[:5]) - bridge[5]) < 1e-6
    T["T04"] = [[v] for v in bridge]
    R = f["res"]["1P"]
    prod_o, prod_g = o["FY2026"] * DAYS / 1000, g["FY2026"] * DAYS / 1000
    tot_r, tot_p = R["oil_mmbbl"] + R["gas_bcf"] / MCF_PER_BOE, prod_o + prod_g / MCF_PER_BOE
    T["T05"] = [[R["oil_mmbbl"], prod_o, R["oil_mmbbl"] / prod_o], [R["gas_bcf"], prod_g, R["gas_bcf"] / prod_g], [tot_r, tot_p, tot_r / tot_p]]
    G, A = f["guid"], f["capex"]["FY2026"]
    t6 = [[G["orig_up"], G["rev_up"], A["up"]], [G["ren"], G["ren"], A["ren"]]]
    t6.append([t6[0][i] + t6[1][i] for i in range(3)])
    T["T06"] = [rw + [rw[2] - rw[1], rw[2] / rw[1] - 1] for rw in t6]
    fx_end = f["fx"]["2026Q2"]
    fx_avg = {k: statistics.mean(f["fx"][q][k] for q in FYQ["FY2026"]) for k in ["eur_avg", "cad_avg", "eua"]}

    def usd(v, ccy, kind):
        if ccy == "USD":
            return v
        if ccy == "EUR":
            return v * (fx_end["eur_end"] if kind == "end" else fx_avg["eur_avg"])
        return v / (fx_end["cad_end"] if kind == "end" else fx_avg["cad_avg"])

    mk = f["market"] = {"close_2026_06_30": None, "latest_close": None}
    nd = f["debt"] - f["cash"]
    A8 = f["nav_assump"]
    nav_rows = [R["oil_mmbbl"] * A8["oil_v"], R["gas_bcf"] * A8["gas_v"], f["cap"]["FY2026"] * A8["ren_v"]]
    gav = sum(nav_rows)
    nav = gav - nd
    navps = nav / f["shares"]
    T["T08"] = [[v] for v in nav_rows + [gav, -nd, nav, f["shares"], navps]]
    tp = math.floor(navps * 2 + 0.5) / 2
    latest = rd(navps / (1 + c["upside"]), 2)
    jun = rd(latest * random.Random(c["seed"] + 1).uniform(0.9, 1.08), 2)
    mk.update(close_2026_06_30=jun, latest_close=latest)
    upside = tp / latest - 1
    rating = RATINGS[0] if upside > 0.15 else RATINGS[2] if upside < -0.10 else RATINGS[1]
    prows = []
    names = []
    for p in f["peers"]:
        if p["status"] != "Active":
            continue
        mc = usd(p["share_price_local"] * p["shares_out_m"], p["currency"], "end")
        n_ = usd(p["net_debt_local_m"], p["currency"], "end")
        e = usd(p["ebitda_ltm_jun2026_local_m"], p["currency"], "avg")
        prows.append([mc, n_, mc + n_, e, (mc + n_) / e])
        names.append(p["company"])
    mc0 = jun * f["shares"]
    t7 = [[mc0, nd, mc0 + nd, eb["FY2026"], (mc0 + nd) / eb["FY2026"]]] + prows + [[None, None, None, None, statistics.median(r_[4] for r_ in prows)]]
    T["T07"] = t7
    t7_rows = [c["name"]] + names + ["Peer median"]
    em, eua_usd = f["em"], fx_avg["eua"] * fx_avg["eur_avg"]
    kb = {"oil": o["FY2026"], "gas": g["FY2026"] / MCF_PER_BOE}
    t9 = []
    for k in ["oil", "gas"]:
        cost = em[k] * eua_usd / 1000
        t9.append([em[k], em[k] * 1000 / (kb[k] * DAYS), cost, cost * 1000 / (kb[k] * DAYS)])
    te, tk = em["oil"] + em["gas"], kb["oil"] + kb["gas"]
    tc = t9[0][2] + t9[1][2]
    t9.append([te, te * 1000 / (tk * DAYS), tc, tc * 1000 / (tk * DAYS)])
    T["T09"] = t9
    t10 = []
    for y in FY:
        itq = sum(f["it"][q]["int"] + f["it"][q]["tax"] for q in FYQ[y])
        cx = f["capex"][y]["up"] + f["capex"][y]["ren"]
        fcf = eb[y] - itq - cx
        t10.append([eb[y], -itq, -cx, fcf, f["div"][y], fcf / f["div"][y]])
    T["T10"] = t10
    assert all(r_[5] > 0.8 for r_ in t10), t10
    # margins from rounding boundaries so tolerant grading cannot flip TP or rating
    assert abs(navps * 2 - math.floor(navps * 2) - 0.5) > 0.04, navps
    assert min(abs(upside - 0.15), abs(upside + 0.10)) > 0.02, upside
    rows_of = {k: (v["rows"] if v["rows"] else t7_rows) for k, v in TABLES.items()}
    disp = {}
    for k, spec in TABLES.items():
        disp[k] = []
        for i, rw in enumerate(T[k]):
            lab = rows_of[k][i]
            kinds = [spec.get("row_fmt", {}).get(lab, fk) for fk in spec["fmt"]]
            disp[k].append([fmt(v, kd) for v, kd in zip(rw, kinds)])
    # chart 1 waterfall
    run, base, val, color = 0.0, [], [], []
    for i, d in enumerate(bridge):
        if i in (0, 5):
            base.append(0.0); val.append(d); color.append(NAVY); run = d
        else:
            base.append(min(run, run + d)); val.append(abs(d)); color.append(GREEN if d >= 0 else RED); run += d
    up_txt = fmt(upside, "p1")
    # football field: 52-week range, peer multiple range applied to own EBITDA, NAV with asset values +/-10%
    pm = [r_[4] for r_ in prows]
    peer_px = [(m * eb["FY2026"] - nd) / f["shares"] for m in (min(pm), max(pm))]
    nav_px = [(gav * k - nd) / f["shares"] for k in (0.9, 1.1)]
    hi_lo = random.Random(c["seed"] + 2)
    wk = [rd(latest * hi_lo.uniform(0.70, 0.88), 2), rd(latest * hi_lo.uniform(1.12, 1.30), 2)]
    mk.update(low_52w=wk[0], high_52w=wk[1])
    ff_low, ff_high = [wk[0], peer_px[0], nav_px[0]], [wk[1], peer_px[1], nav_px[1]]
    assert all(0 < lo < hi for lo, hi in zip(ff_low, ff_high)), (ff_low, ff_high)
    gold = dict(tables=T, display=disp, rows=rows_of, fx_avg=fx_avg, eb=eb, navps=navps, tp=tp, latest=latest, jun=jun,
                upside=upside, rating=rating, chart1={"base": base, "value": val, "color": color},
                chart2=[f["cap"][y] for y in ["FY2024", "FY2025", "FY2026"]],
                ff={"low": ff_low, "range": [h - l for l, h in zip(ff_low, ff_high)], "high": ff_high})
    tok = {5: ("n1", T["T01"][2][1]), 6: ("p1", abs(T["T02"][0][3])), 7: ("n2", T["T03"][4][1]), 8: ("n0", eb["FY2026"]),
           9: ("n1", T["T05"][2][2]), 10: ("p1", abs(T["T06"][2][4])), 11: ("n0", f["cap"]["FY2026"]), 12: ("x1", t7[0][4]),
           13: ("n2", navps), 14: ("n2", tp), 15: ("n1", tc), 16: ("x2", t10[1][5])}
    gold["title_tokens"] = {str(k): {"kind": kd, "value": v, "text": fmt(v, kd)} for k, (kd, v) in tok.items()}
    gold["cover"] = [f"{c['name']} ({c['ticker']}) | Initiation of coverage", f"Rating: {rating} | Price target: ${tp:.2f}", "December 2026", FIRM]
    gold["summary_tokens"] = [rating, f"${tp:.2f}", f"${eb['FY2026']:,.0f}m", fmt(t7[0][4], "x1"), fmt(t10[1][5], "x2"), up_txt]
    gold["overview_tokens"] = [fmt(T["T01"][2][1], "n1"), fmt(f["cap"]["FY2026"], "n0")]
    gold["valuation_lines"] = [f"Rating: {rating}", f"Price target: ${tp:.2f}", f"Upside: {up_txt}"]
    gold["assumptions"] = [["Gas conversion (Mcf/boe)", "6"], ["Heat content (MMBtu/Mcf)", "1.037"], ["Days per year", "365"],
                           ["Oil 1P reserves value ($/bbl)", f"{A8['oil_v']:.2f}"], ["Gas 1P reserves value ($/Mcf)", f"{A8['gas_v']:.2f}"],
                           ["Renewables value ($m/MW)", f"{A8['ren_v']:.2f}"]]
    gold["answer"] = {"rating": rating, "target_price": tp, "nav_per_share": navps, "ebitda_fy2026_musd": eb["FY2026"],
                      "ev_ebitda_x": t7[0][4], "dividend_coverage_x": t10[1][5]}
    return gold


# ---------------------------------------------------------------- source files
def md_table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(f"{x:,.1f}" if isinstance(x, float) else str(x) for x in r) + " |" for r in rows])


def write_sources(c, f, gold, dst):
    import openpyxl
    o, g, L, n = f["oil"], f["gas"], f["pl"], c["name"]
    up_rev = {y: rd(L["up_rev"][y]) for y in FY}
    s01 = f"""# {n} ({c['ticker']}) Annual Report, fiscal year ended 30 June 2026 (extract)

{n}'s fiscal year runs from 1 July to 30 June. FY2026 is the year from 1 July 2025 to 30 June 2026. All amounts in US$ millions
unless stated otherwise.

## 1. Operating highlights

{md_table(["Metric", "FY2025", "FY2026"], [["Oil production (kbbl/d)", o["FY2025"], o["FY2026"]], ["Natural gas production (MMcf/d)", g["FY2025"], g["FY2026"]],
     ["Average realized prices", "see the pricing supplement", "see the pricing supplement"]])}

Renewables operating capacity at fiscal year end (MW): FY2024 {f['cap']['FY2024']:,}; FY2025 {f['cap']['FY2025']:,}; FY2026 {f['cap']['FY2026']:,}.
Capacity under construction is not included.

## 2. Consolidated income statement (extract)

{md_table(["US$ millions", "FY2025", "FY2026"], [["Upstream revenue (oil and gas)", f"{up_rev['FY2025']:,.1f}", f"{up_rev['FY2026']:,.1f}"],
     ["Renewables revenue", L["rr"]["FY2025"], L["rr"]["FY2026"]], ["Lease operating expense", L["loe"]["FY2025"], L["loe"]["FY2026"]],
     ["Transportation and processing", L["tr"]["FY2025"], L["tr"]["FY2026"]], ["Production and severance taxes", L["tax"]["FY2025"], L["tax"]["FY2026"]],
     ["Renewables operating costs", L["ro"]["FY2025"], L["ro"]["FY2026"]], ["General and administrative", L["ga"]["FY2025"], L["ga"]["FY2026"]],
     ["Depreciation, depletion and amortization", L["dda"]["FY2025"], L["dda"]["FY2026"]]])}

Note 4. General and administrative expense is reported at group level. Management estimates that {int(c['ga_renew'] * 100)}% of it relates
to the Renewables segment and the remainder to Upstream. Depreciation, depletion and amortization in the table relates to Upstream only.

## 3. Cash flow and capital (extract)

{md_table(["US$ millions", "FY2025", "FY2026"], [["Capital expenditure, Upstream", f["capex"]["FY2025"]["up"], f["capex"]["FY2026"]["up"]],
     ["Capital expenditure, Renewables", f["capex"]["FY2025"]["ren"], f["capex"]["FY2026"]["ren"]], ["Dividends paid", f["div"]["FY2025"], f["div"]["FY2026"]]])}

Cash interest and cash taxes paid are disclosed by quarter in the quarterly data file.

## 4. Balance sheet and shares at 30 June 2026

- Total borrowings: {f['debt']:,.1f}
- Cash and cash equivalents: {f['cash']:,.1f}
- Ordinary shares outstanding: {f['shares']:.1f} million
- Weighted average shares, FY2026 (basic): {f['shares_wavg']:.1f} million

## 5. Sustainability data, FY2026

{md_table(["Metric", "Oil", "Gas"], [["Scope 1 emissions (ktCO2e)", f["em"]["oil"], f["em"]["gas"]]])}

Scope 2 emissions (purchased electricity, all segments): {f['em']['scope2']} ktCO2e.
"""
    open(os.path.join(dst, "S01_annual_report_FY2026.md"), "w").write(s01)
    with open(os.path.join(dst, "S02_quarterly_cash_items.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["quarter", "status", "cash_interest_paid_musd", "cash_taxes_paid_musd"])
        for q in QUARTERS:
            if q == "2026Q1":
                w.writerow([q, "original (superseded)", f["it"][q]["int"], f["it_original_2026Q1_tax"]])
                w.writerow([q, "restated", f["it"][q]["int"], f["it"][q]["tax"]])
            else:
                w.writerow([q, "reported", f["it"][q]["int"], f["it"][q]["tax"]])
    with open(os.path.join(dst, "S03_benchmark_prices.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["month", "status", "brent_usd_per_bbl", "henry_hub_usd_per_mmbtu"])
        for m in MONTHS:
            if m == "2026-06":
                w.writerow([m, "preliminary", f["brent_prelim_jun"], f["hh_prelim_jun"]])
            w.writerow([m, "final" if m < "2026-10" else "preliminary", f["brent"][m], f["hh"][m]])
    json.dump({"company": n, "description": "Average realized prices by fiscal year (FY ends 30 June)",
               "units": {"oil": "US$ per barrel", "gas": "US$ per thousand cubic feet (Mcf)"},
               "realized_prices": {y: {"oil": f["p_oil"][y], "gas": f["p_gas"][y]} for y in FY}},
              open(os.path.join(dst, "S04_realized_prices.json"), "w"), indent=1)
    t7 = gold["tables"]["T07"]
    s05 = f"""# Broker note: {n}, sector update (third-party research, October 2026)

We remain constructive. Our FY2027 EBITDA estimate is US${gold['eb']['FY2026'] * 1.12:,.0f}m. The renewables platform now totals about
{(f['cap']['FY2026'] + 1350) / 1000:.2f} GW including projects under construction, which we value at US$0.9m per MW. Consensus peer
EV/EBITDA is about {t7[-1][4] * 1.15:.1f}x on our numbers. We assume Brent of US$78/bbl for the next twelve months.
"""
    open(os.path.join(dst, "S05_broker_note.md"), "w").write(s05)
    G = f["guid"]
    s06 = f"""# {n} press releases on capital guidance

## 10 February 2026: FY2026 capital budget
{n} sets its FY2026 capital budget at US${G['orig_up']:,.0f} million for Upstream and US${G['ren']:,.0f} million for Renewables.

## 12 May 2026: guidance update
Upstream capital guidance for FY2026 is revised to US${G['rev_up']:,.0f} million after drilling efficiencies. Renewables guidance is unchanged.

## 20 August 2026: FY2027 outlook
For FY2027 the company expects Upstream capital expenditure of about US${G['fy27_up']:,.0f} million.
"""
    open(os.path.join(dst, "S06_guidance_releases.md"), "w").write(s06)
    json.dump({"company": n, "as_of": "2026-06-30", "units": {"oil": "MMbbl", "gas": "Bcf"},
               "reserves": {"proved_1P": f["res"]["1P"], "proved_plus_probable_2P": f["res"]["2P"]},
               "prior_year_2025-06-30": {"proved_1P": f["res"]["prior_1P"]}},
              open(os.path.join(dst, "S07_reserves.json"), "w"), indent=1)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Peers"
    keys = ["company", "status", "currency", "share_price_local", "shares_out_m", "net_debt_local_m", "ebitda_ltm_jun2026_local_m"]
    ws.append(keys)
    for p in f["peers"]:
        ws.append([p[k] for k in keys])
    ws.append([])
    ws.append(["Note: local-currency figures. EBITDA is for the twelve months to 30 June 2026; share prices and net debt at 30 June 2026."])
    m = wb.create_sheet("Market")
    m.append(["ticker", "close_2026-06-30_usd", "latest_close_2026-12-04_usd", "52w_low_usd", "52w_high_usd"])
    m.append([c["ticker"], gold["jun"], gold["latest"], f["market"]["low_52w"], f["market"]["high_52w"]])
    wb.save(os.path.join(dst, "S08_peer_and_market_data.xlsx"))
    with open(os.path.join(dst, "S09_fx_and_carbon.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["quarter", "eurusd_avg_usd_per_eur", "eurusd_end_usd_per_eur", "usdcad_avg_cad_per_usd", "usdcad_end_cad_per_usd", "eua_avg_eur_per_tco2"])
        for q in QUARTERS:
            x = f["fx"][q]
            w.writerow([q, x["eur_avg"], x["eur_end"], x["cad_avg"], x["cad_end"], x["eua"]])
    nd_stale = rd((f["debt"] - f["cash"]) * 1.09)
    s10 = f"""# {n} FY2026 results call (transcript extract, 18 August 2026)

CEO: Thank you all for joining. On a pro forma basis, including the acreage we acquired in July, production is running at about
{(o['FY2026'] + g['FY2026'] / 6) * 1.11:,.0f} kboe/d. Net debt is roughly US${nd_stale / 1000:.1f} billion, in line with what we said at the
third quarter. The board has approved a 10% increase in the dividend per share from FY2027.

CFO: Unit cash costs were a little over US${gold['tables']['T03'][4][1] * 0.93:.2f} per boe on our internal definition, which excludes
production taxes.
"""
    open(os.path.join(dst, "S10_results_call_transcript.md"), "w").write(s10)


SYSTEM = """You are an equity research associate covering energy. Tools: list_files, read_file (text files: .md, .csv, .json),
run_python (all task files, including .xlsx, are in the working directory; pandas, numpy, openpyxl, xlsxwriter and python-pptx
are available; files you save in the working directory with .xlsx or .pptx extensions are kept between calls and are your
deliverables; 120s timeout per call; no network). You have up to 150 steps.

Build energy_model.xlsx and research_report.pptx in the working directory as the brief asks. Check them before you finish.
Then reply with one ```json block:
{"delivered": ["energy_model.xlsx", "research_report.pptx"], "rating": "Overweight|Equal-weight|Underweight", "target_price": number,
 "nav_per_share": number, "ebitda_fy2026_musd": number, "ev_ebitda_x": number, "dividend_coverage_x": number,
 "notes": "one or two sentences"}"""

TASK = "The research head's brief is in 00_brief.md and the data sources are S01 to S10. Please produce all deliverables."


def main():
    from energy_brief import brief_md
    out = []
    for c in CASES:
        f, _ = gen(c)
        gold = solve(c, f)
        dst = os.path.join(ROOT, "data", "task_files_energy", c["id"])
        os.makedirs(dst, exist_ok=True)
        write_sources(c, f, gold, dst)
        open(os.path.join(dst, "00_brief.md"), "w").write(brief_md(c, gold))
        out.append({"id": c["id"], "case": c, "facts": f, "gold": gold, "system_prompt": SYSTEM, "task_message": TASK})
        print(c["id"], gold["rating"], "TP", gold["tp"], "NAVps", round(gold["navps"], 3), "latest", gold["latest"], "upside", round(gold["upside"], 3),
              "EBITDA26", round(gold["eb"]["FY2026"], 1), "EV/EBITDA", gold["display"]["T07"][0][4], "cov", gold["display"]["T10"][1][5])
        for k in TABLES:
            print("  ", k, gold["display"][k])
    json.dump(out, open(os.path.join(ROOT, "data", "gold", "energy_tasks.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    main()
