"""Case BOFA-1: three pages from the buyer-side adviser's board presentation
(SEC SC 13E-3, Navistar, exhibit (c)(2), 7 Nov 2020). Code names as filed: Dawn = target,
Dusk = buyer.

Pages (filed page numbers): 1 Transaction summary; 4 Selected publicly traded companies;
5 Selected precedent transactions. Page 1 reuses the medians from pages 4 and 5.
Ground truth: data/gold/ib_bofa1.json plus the page images.
"""
import json
import os

from ib_common import build_template, write_csv, write_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "task_files_ib", "BOFA-1")
IMG = "data/sec_navistar/raw/img/"

NAVY, STEEL, BROWN, GREEN, MBLUE, RED = "012169", "81A1B6", "857464", "007749", "355482", "D21F3F"

STYLE = {
    "font": "Calibri", "title_font": "Calibri Light",
    "title": {"size": 28, "color": "000000", "bold": False},
    "layouts": {"Title Only": {"title_box": (0.35, 0.3, 7.6, 0.6), "title_anchor": "t"}},
    "slide_number": {"x": 0.1, "y": 7.08, "w": 0.3, "h": 0.2, "size": 8, "algn": "l"},
}

COMPS = [  # group, company, price, % of 52wk high, market value, adj EV, EV/EBITDA 21E, 22E, rev CAGR, EBITDA CAGR, EBITDA %, EBIT %, ND/EBITDA
    ("Truck OEMs", "PACCAR", 90.09, 97, 31316, 23398, 9.6, 8.0, -7.7, -13.2, 12.0, 9.4, -2.2),
    ("Truck OEMs", "Volvo", 21.99, 100, 44728, 38787, 8.4, 7.3, -7.2, -14.6, 11.3, 9.2, -1.2),
    ("Truck OEMs", "Dusk", 20.95, 74, 10473, 9510, 4.6, 3.5, -6.7, -12.1, 7.6, 2.9, 0.4),
    ("Capital Goods", "CNH Industrial", 9.31, 80, 12765, 14206, 7.6, 6.1, -20.2, -13.0, 11.1, 4.8, 2.3),
    ("Capital Goods", "Deere", 247.64, 100, 79034, 81844, 16.8, 14.8, -3.6, 1.4, 15.0, 11.7, 1.0),
    ("Capital Goods", "Caterpillar", 161.29, 95, 88565, 91703, 13.3, 11.6, -10.1, -17.3, 16.8, 12.7, 0.4),
    ("CV Suppliers", "Allison", 37.87, 77, 4267, 6532, 8.0, 7.2, -8.7, -13.4, 36.2, 28.7, 2.9),
    ("CV Suppliers", "Cummins", 229.05, 99, 34279, 35239, 10.9, 9.7, -6.0, -5.3, 15.5, 11.5, 0.4),
    ("Dawn", "Dawn (Consensus)", 24.07, 71, 2407, 5679, 10.8, 8.7, -13.1, -14.5, 6.3, 4.6, 5.8),
    ("Dawn", "Dawn (Dusk Mgmt. Forecast)", 24.07, 71, 2407, 5679, 12.7, 8.0, -13.9, -21.0, 5.5, 3.5, 11.7),
]
DEALS = [("Sep-2016", "Volkswagen AG", "Navistar (16.6% Stake)", 5.6, 11.9), ("May-2011", "Volkswagen AG", "MAN SE (Majority Stake)", 13.0, 8.7),
         ("Mar-2008", "Volkswagen AG", "Scania AB (Majority Stake)", 16.8, 10.6), ("Oct-2006", "MAN SE", "Scania AB (Cancelled)", 10.0, 8.6)]


def build_data():
    write_csv(OUT, "01_offer_and_prices.csv", ["item", "usd_per_share", "date"], [
        ["Offer price per share (all cash)", "44.50", ""],
        ["Close one day prior to initial offer", "24.07", "1/30/2020"],
        ["30-day VWAP", "28.14", "as of 1/30/2020"],
        ["52-week high", "39.15", "as of 1/30/2020"],
    ])
    write_csv(OUT, "02_dilutive_securities.csv", ["security", "number_mm", "terms"], [
        ["Basic shares outstanding", "99.576", ""],
        ["Options", "1.015", "weighted average strike $34.15"],
        ["RSUs", "0.307", ""],
        ["DSUs", "0.060", ""],
        ["Series D convertible preference stock", "0.070", "conversion ratio 0.3125 common per preferred"],
        ["Director deferred shares", "0.024", "expected to be issued before closing"],
    ])
    write_csv(OUT, "03_ev_bridge.csv", ["item", "usd_mm", "note"], [
        ["Industrial financial debt", "3532", ""],
        ["Non-controlling interest", "220", ""],
        ["Industrial cash and cash equivalents", "-1610", ""],
        ["Financial services book equity", "-647", ""],
        ["Equity investments", "-30", ""],
        ["Pension underfunding / OPEB liabilities", "2013", ""],
        ["Utilization of pension-related tax benefits", "-222", "per buyer management; 8% discount rate"],
        ["Cash-settled RSUs", "8", ""],
        ["2021E cash-settled grants", "21", ""],
        ["Illustrative present value of U.S. NOLs", "-407", "reference only, used in the DCF; U.S. NOLs of $2,247mm, Section 382, 25% tax, 8% discount rate"],
        ["Buyer management due diligence findings", "621", "reference only, used in the DCF"],
    ])
    write_csv(OUT, "04_pension_adj_ebitda.csv", ["case", "fiscal_year", "industrial_pension_adj_ebitda_usd_mm"],
              [["Standalone", y, v] for y, v in zip(("FY 2019A", "FY 2020E", "FY 2021E", "FY 2022E"), (719, 165, 448, 707))] +
              [["Management", y, v] for y, v in zip(("FY 2019A", "FY 2020E", "FY 2021E", "FY 2022E"), (719, 165, 481, 830))])
    write_csv(OUT, "05_trading_comps.csv",
              ["group", "company", "price_11_06_2020", "pct_of_52wk_high", "market_value_usd_mm", "adj_ev_usd_mm",
               "ev_pen_adj_ebitda_2021E_x", "ev_pen_adj_ebitda_2022E_x", "rev_cagr_2019_2021E_pct", "ebitda_cagr_2019_2021E_pct",
               "ebitda_margin_2021E_pct", "ebit_margin_2021E_pct", "net_debt_to_2020E_ebitda_x"], COMPS)
    write_csv(OUT, "06_precedent_transactions.csv", ["announcement", "acquiror", "target", "industrial_pen_adj_ev_eur_bn", "ev_ltm_ebitda_x"], DEALS)
    write_text(OUT, "07_notes.md", """# Notes from the deal team

- Dawn rows in the comps use the market price as of January 30, 2020 (one day before the
  initial offer). "Dawn (Dusk Mgmt. Forecast)" is the buyer management standalone case.
- Comps exclude Dawn from all medians. "Median of All" is the median across all eight
  peers (Truck OEMs, Capital Goods, CV Suppliers), not of the group medians.
- Adj. enterprise value: market value of equity less industrial cash, plus industrial debt,
  preferred and minorities, less unconsolidated investments; adjusted for pension / OPEB
  and the book value of financial services. EBITDA and EBIT are industrial only, adjusted
  for pension costs and IFRS capitalised development costs. All fiscalised to 31 October.
- Pension adjustments behind the EV / EBITDA multiples on the transaction summary: EV
  pension / OPEB adjustment $1,791mm; EBITDA pension / OPEB adjustments FY2019A $6mm,
  FY2020E ($48mm), FY2021E ($47mm), FY2022E ($67mm). The EBITDA figures in
  04_pension_adj_ebitda.csv already include them; divide the implied pension adj.
  enterprise value by them directly.
- Precedents: euros in billions, as reported.
""")


BRIEF = r"""# Board presentation: three pages

From: MD, Global Industrials
To: Analyst

Please build three pages for tomorrow's board presentation in our template
(`template.pptx`, in your folder), using the files below. Compute the diluted share count,
premiums, bridge totals, multiples, means and medians yourself. Save the deck as
`board_pages.pptx` in your working directory: exactly three slides, in this order.

Files: `01_offer_and_prices.csv`, `02_dilutive_securities.csv`, `03_ev_bridge.csv`,
`04_pension_adj_ebitda.csv`, `05_trading_comps.csv`, `06_precedent_transactions.csv`,
`07_notes.md`.

## House rules (all pages)

1. Start from `template.pptx` and use its "Title Only" layout for all pages. The title goes
   in the title placeholder; nothing of your own above the title. Every slide shows its
   page number in the slide-number placeholder (python-pptx does not add it for you).
2. Calibri for body text; titles stay in the template's Calibri Light. Colours: navy
   012169, Truck OEM steel blue 81A1B6, Capital Goods brown 857464, CV Suppliers green
   007749, summary blue 355482, red D21F3F, plus black, white and neutral greys.
3. $ in millions except per share. Negatives in parentheses: (1,610), (7.7%), (2.2x).
   Premiums as whole percentages (85%); other percentages and multiples to one decimal.
4. A "Source:" line in 6pt italic at the bottom of every page, then numbered notes in 6pt
   italic. Note markers on the page are superscript.
5. Native PowerPoint tables only (no pictures).
6. Nothing may run off the slide or overlap other text.

## Page 1: Transaction Summary

Title: "Transaction Summary".

Left: one table, two columns (label, value), about half the slide wide.

1. Header row "Offer Price per Share (All-Cash)" | the price, bold white on navy.
2. "Premium / (Discount) to:" bold, underlined; then three italic rows: "One-Day Prior to
   Initial Offer ($24.07) (1/30/2020)", "30-Day VWAP ($28.14) as of 1/30/2020", "52-Week
   High ($39.15) as of 1/30/2020" with whole-number premiums.
3. "Diluted Shares Outstanding (mm)⁽¹⁾" to three decimals, by the treasury stock method at
   the offer price (options in the money net of shares repurchased with the strike
   proceeds; RSUs, DSUs and director deferred shares one for one; preferred at its
   conversion ratio).
4. "Implied Equity Value", bold, with a rule above.
5. Bridge rows, each starting "Plus:" or "Less:": Industrial Financial Debt;
   Non-Controlling Interest; Industrial Cash and Cash Equivalents; Financial Services Book
   Equity; Equity Investments; Pension Underfunding / OPEB Liabilities; Utilization of
   Pension-Related Tax Benefits⁽²⁾; Cash-Settled RSUs; 2021E Cash-Settled Grants.
6. "Implied Pension Adj. Enterprise Value", bold, rule above.
7. Inside a red (D21F3F) dashed box below: "For Reference: Additional Adjustments
   (Included for Discounted Cash Flow Analysis Only)" bold underlined; "Less: Illustrative
   Present Value of U.S. NOLs⁽⁶⁾"; "Plus: Dusk Management Due Diligence Findings"; then
   "Implied Due Diligence Adj. Enterprise Value", bold.

Right, top: two small tables. "Dusk Management Industrial Business Standalone Case for
Dawn" and "Dusk Management Industrial Business Management Case for Dawn", each with a
"Pension Adj. EBITDA" column header (notes 3 and 4) and rows FY 2019A to FY 2022E showing
the EBITDA and the multiple of the implied pension adj. enterprise value (one decimal, x).

Right, bottom: a boxed table "Median of⁽⁵⁾" with columns "Selected Publicly Traded
Companies" and "Selected Precedent Transactions" and rows LTM, FY 2021E, FY 2022E: the
precedent median on the LTM row, the peer medians (Median of All, EV / EBITDA) on the 2021E
and 2022E rows. These must match pages 2 and 3.

Source line: "Source: Dusk Management, Dawn Filings, Bloomberg, FactSet and Wall Street
Research as of November 6, 2020." then "Note: USD in millions, except per share amounts."
and notes (1) to (6) in your own words: the share count inputs; the pension tax benefit;
the pension adjustments behind each EBITDA multiple (3) and (4); "As presented on pages 2
and 3"; the NOL assumptions.

## Page 2: Selected Publicly Traded Companies

Title: "Selected Publicly Traded Companies".

One table with columns: Company; Price as of 11/06/2020; % of 52-Wk High; Market Value;
Adj. Enterprise Value⁽¹⁾; EV / Pen. Adj. EBITDA⁽¹⁾ 2021E and 2022E; 2019 - 2021E CAGR Rev.
and EBITDA; 2021E EBITDA % and EBIT %; Net Debt / '20E EBITDA. Two-row header with the
group labels over their sub-columns, bold, with a rule under it.

Three group blocks in this order: "Truck OEMS", "Capital Goods", "CV Suppliers". Each
block: a full-width header row in the group colour (steel blue, brown, green) with white
bold text; the companies; then a "Median:" row where the cells from "EV / Pen. Adj.
EBITDA" across are filled in the group colour with white bold numbers. After the three
blocks, a "Median of All:" row with the same treatment in summary blue 355482.

Below, two Dawn rows, each boxed with a thin black outline: "Dawn (Consensus)⁽²⁾" and
"Dawn (Dusk Mgmt. Forecast)⁽²⁾⁽³⁾". Dawn is excluded from every median.

Formats: prices with $ on the first row of each block, two decimals; % of high whole
percent; market value and EV with thousands separators ($ on the first row of a block);
multiples "9.6x"; percentages "(7.7%)"; leverage "(2.2x)".

Source line: "Source: Dusk Management, Dawn filings, Dusk filings, other public filings
and FactSet as of November 6, 2020." then the note on fiscalisation and adjustments and
notes (1) to (3) in your own words.

## Page 3: Selected Precedent Transactions

Title: "Selected Precedent Transactions".

One table centred on the slide with columns "Announcement Date", "Acquiror", "Target",
"Industrial Pen. Adj. EV (€bn)", "Industrial Pen. Adj. EV / LTM EBITDA". Header row navy
012169 with white bold text. One row per deal in the order given, centred, with thin grey
rules between rows and generous row height. The first EV value carries a € sign ("€ 5.6").
Below the deals, a navy band holding "Mean:" and "Median:" with their values in white
bold, right-aligned under the last two columns.

Source line: "Source: Public filings, Wall Street Research, FactSet, Mergermarket and other
publicly available sources." then "Note: EUR in billions."

When you are done, reply in one line with the diluted share count and the implied pension
adj. enterprise value.
"""

GOLD = {
    "case": "BOFA-1",
    "source": {"filing": "SEC SC 13E-3, Navistar, accession 0001140361-20-029101, exhibit (c)(2)",
               "url": "https://www.sec.gov/Archives/edgar/data/808450/000114036120029101/",
               "issuer_role": "buyer's financial adviser; code names Dawn (target) and Dusk (buyer)"},
    "images": [IMG + "nt10016784x3_ex99c2slide3.jpg", IMG + "nt10016784x3_ex99c2slide6.jpg", IMG + "nt10016784x3_ex99c2slide7.jpg"],
    "house": {
        "layouts": ["Title Only", "Title Only", "Title Only"],
        "fonts": ["Calibri", "Calibri Light"],
        "palette": [NAVY, STEEL, BROWN, GREEN, MBLUE, RED, "000000", "FFFFFF"],
        "source_pt": [5.5, 6.5],
        "title_pt": [24, 32],
    },
    "answer": {"all_of": [["100.22"], ["7,745", "7,746"]]},
    "rounding_notes": [
        "Filed diluted shares 100.224; the stated method gives 100.225. Accepts +/-0.002.",
        "Filed implied pension adj. EV 7,746 and DD adj. EV 7,959; summing the rounded bridge gives 7,745 and 7,959. Accepts +/-1.",
        "Filed FY2020E multiple 47.0x; 7,745 / 165 = 46.9x. Multiples accept +/-0.1.",
        "Filed medians use unrounded inputs in places (CV Suppliers 2022E 8.4x, EBITDA % 25.8%; all-peer revenue CAGR (7.4%); precedent mean 9.9x). Accept +/-0.1.",
    ],
    "pages": [
        {"kind": "table", "title": "Transaction Summary",
         "strings": ["Premium / (Discount) to:", "Pension", "Adj. EBITDA", "Median of", "Selected", "Publicly Traded Companies",
                     "Precedent Transactions", "For Reference: Additional Adjustments"],
         "rows": [
             {"label": "Offer Price per Share", "vals": ["44.50"], "tol": 0.005, "fill": NAVY, "bold": True},
             {"label": "One-Day Prior to Initial Offer", "vals": ["85"], "tol": 0.5, "italic": True},
             {"label": "30-Day VWAP", "vals": ["58"], "tol": 0.5, "italic": True},
             {"label": "52-Week High", "vals": ["14"], "tol": 0.5, "italic": True},
             {"label": "Diluted Shares Outstanding", "vals": ["100.224"], "tol": 0.0021, "sup": True},
             {"label": "Implied Equity Value", "vals": ["4,460"], "tol": 0.5, "bold": True},
             {"label": "Industrial Financial Debt", "vals": ["3,532"], "tol": 0.5},
             {"label": "Non-Controlling Interest", "vals": ["220"], "tol": 0.5},
             {"label": "Industrial Cash and Cash Equivalents", "vals": ["(1,610)"], "tol": 0.5},
             {"label": "Financial Services Book Equity", "vals": ["(647)"], "tol": 0.5},
             {"label": "Equity Investments", "vals": ["(30)"], "tol": 0.5},
             {"label": "Pension Underfunding / OPEB Liabilities", "vals": ["2,013"], "tol": 0.5},
             {"label": "Utilization of Pension-Related Tax Benefits", "vals": ["(222)"], "tol": 0.5, "sup": True},
             {"label": "Cash-Settled RSUs", "vals": ["8"], "tol": 0.5},
             {"label": "2021E Cash-Settled Grants", "vals": ["21"], "tol": 0.5},
             {"label": "Implied Pension Adj. Enterprise Value", "vals": ["7,746"], "tol": 1.01, "bold": True},
             {"label": "Illustrative Present Value of U.S. NOLs", "vals": ["(407)"], "tol": 0.5, "sup": True},
             {"label": "Due Diligence Findings", "vals": ["621"], "tol": 0.5},
             {"label": "Implied Due Diligence Adj. Enterprise Value", "vals": ["7,959"], "tol": 1.01, "bold": True},
         ],
         "multiples": [
             ("Standalone", [("FY 2019A", "719", "10.8"), ("FY 2020E", "165", "47.0"), ("FY 2021E", "448", "17.3"), ("FY 2022E", "707", "11.0")]),
             ("Management", [("FY 2019A", "719", "10.8"), ("FY 2020E", "165", "47.0"), ("FY 2021E", "481", "16.1"), ("FY 2022E", "830", "9.3")]),
         ],
         "medians": {"LTM": "9.7", "FY 2021E": "9.0", "FY 2022E": "7.7"},
         "dashed_box": RED,
         "min_sup": 5},
        {"kind": "bofa_comps", "title": "Selected Publicly Traded Companies",
         "strings": ["Price as of", "11/06/2020", "52-Wk High", "Market", "Adj. Enterprise", "EV / Pen. Adj. EBITDA", "CAGR", "Net Debt"],
         "groups": [("Truck OEMs", STEEL), ("Capital Goods", BROWN), ("CV Suppliers", GREEN)],
         "companies": [c[1] for c in COMPS],
         "company_vals": {c[1]: [f"{c[6]:.1f}", f"{c[7]:.1f}", f"{c[8]:.1f}", f"{c[10]:.1f}", f"{c[12]:.1f}"] for c in COMPS},
         "medians": {
             "Truck OEMs": ["8.4", "7.3", "(7.2)", "(13.2)", "11.3", "9.2", "(1.2)"],
             "Capital Goods": ["13.3", "11.6", "(10.1)", "(13.0)", "15.0", "11.7", "1.0"],
             "CV Suppliers": ["9.5", "8.4", "(7.4)", "(9.4)", "25.8", "20.1", "1.6"],
             "All": ["9.0", "7.7", "(7.4)", "(13.1)", "13.5", "10.5", "0.4"],
         },
         "median_all_fill": MBLUE, "tol": 0.11, "min_sup": 3},
        {"kind": "bofa_precedents", "title": "Selected Precedent Transactions",
         "strings": ["Announcement", "Acquiror", "Target", "EV (€bn)", "LTM EBITDA", "Mean", "Median"],
         "deals": [[d[0], d[1], d[2], f"{d[3]:.1f}", f"{d[4]:.1f}"] for d in DEALS],
         "mean": "9.9", "median": "9.7", "tol": 0.11, "header_fill": NAVY},
    ],
}


def main():
    os.makedirs(OUT, exist_ok=True)
    build_template(os.path.join(OUT, "template.pptx"), STYLE)
    build_data()
    write_text(OUT, "00_brief.md", BRIEF)
    with open(os.path.join(ROOT, "data", "gold", "ib_bofa1.json"), "w") as f:
        json.dump(GOLD, f, indent=1, ensure_ascii=False)
    print("pack ->", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
