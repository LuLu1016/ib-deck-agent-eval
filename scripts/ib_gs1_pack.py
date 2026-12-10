"""Case GS-1: three pages from the buyer-side adviser's supporting valuation materials
(SEC SC 13E-3, Navistar, exhibit (c)(4), 7 Nov 2020). Code names as filed: Dawn = target,
Dusk = buyer.

Pages (filed page numbers): 4 Summary of key economic terms; 7 Key financials (three
line charts and three small tables); 12 DCF, Buyer Case (projection table and two
sensitivity tables). Ground truth: data/gold/ib_gs1.json plus the page images.
"""
import json
import os

from ib_common import build_template, write_csv, write_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "task_files_ib", "GS-1")
IMG = "data/sec_navistar/raw/img/"

NAVY, DNAVY, LBLUE, BAND, TBAND, YEL, ORANGE, RED = "07335A", "1F3B6B", "739AC5", "BBCFE8", "D9E0F2", "FFFF99", "E38B3A", "C00000"

STYLE = {
    "font": "Arial", "title_font": "Arial",
    "title": {"size": 22, "color": NAVY, "bold": True},
    "layouts": {
        "Title Only": {"title_box": (0.45, 0.45, 7.2, 0.9), "title_anchor": "ctr"},
        "Title and Subtitle": {"title_box": (0.45, 0.5, 7.2, 0.45), "title_anchor": "b",
                               "subtitle": {"box": (0.45, 1.0, 7.2, 0.3), "size": 14, "color": LBLUE}},
    },
    "slide_number": {"x": 9.0, "y": 7.02, "w": 0.45, "h": 0.22, "size": 9, "algn": "r"},
    "footer": {"x": 0.45, "y": 7.02, "w": 5.0, "h": 0.22, "size": 9, "color": "000000"},
    "rules": [(0.43, 1.47, 9.14, "000000", 0.75), (0.43, 6.99, 9.14, "000000", 0.5)],
    "marking": {"text": "CONFIDENTIAL DRAFT", "x": 6.6, "y": 0.22, "w": 2.95, "h": 0.3, "size": 14, "color": RED},
}

YEARS7 = ["2019A", "2020E", "2021E", "2022E", "2023E", "2024E", "2025E"]
KEYFIN = {  # case -> (revenue, adj EBIT for valuation, group net income, group EPS)
    "Standalone": ([11061, 7200, 8208, 9931, 11382, 12425, 12675], [590, 25, 286, 518, 674, 737, 764],
                   [221, -128, 104, 352, 508, 580, 600], [2.21, -1.28, 1.04, 3.51, 5.07, 5.79, 5.99]),
    "Buyer": ([11061, 7200, 8208, 9931, 11517, 12742, 13953], [590, 25, 319, 641, 883, 1043, 1260],
              [221, -128, 131, 443, 663, 807, 967], [2.21, -1.28, 1.30, 4.42, 6.61, 8.05, 9.65]),
    "Broker consensus": ([11061, 7168, 8523, 9375], [530, 104, 331, 432], [221, -81, 161, 247], [2.21, -0.81, 1.61, 2.47]),
}
DCF_COLS = ["2018", "2019", "9M 20A", "Q4 20E", "2021", "2022", "2023", "2024", "2025", "TY"]
DCF = {
    "revenue": [10090, 11061, 5310, 1890, 8208, 9931, 11517, 12742, 13953, 12235],
    "adj_ebitda": [678, 719, 132, 33, 481, 830, 1086, 1254, 1509, 1342],
    "adj_ebit": [522, 590, 34, -9, 319, 641, 883, 1043, 1260, 979],
    "unlevered_fcf": [None, None, None, 8, 57, 430, 660, 749, 808, 721],
}


def build_data():
    write_csv(OUT, "01_share_prices.csv", ["item", "usd_per_share", "note"], [
        ["Transaction price per share", "44.50", "agreed price"],
        ["Undisturbed price", "24.07", "close on 30-Jan-2020"],
        ["Implied price by performance of peers since 30-Jan", "28.20", "peers: Volvo and Paccar"],
        ["90-day VWAP (pre 30-Jan)", "29.37", ""],
        ["52-week high (pre 30-Jan)", "39.15", ""],
        ["15-year average", "35.79", ""],
    ])
    write_csv(OUT, "02_share_count.csv", ["item", "shares_mm"], [
        ["Basic shares outstanding", "99.58"],
        ["Dilutive effect of equity-linked securities", "0.65"],
    ])
    write_csv(OUT, "03_ev_bridge_items.csv", ["item", "usd_mm", "as_of", "note"], [
        ["Industrial financial debt", "3532", "Jul-20", "10-Q"],
        ["Industrial cash and cash equivalents", "-1610", "Jul-20", "10-Q"],
        ["Financial services book equity", "-647", "Jul-20", "valued at 1.0x P/B"],
        ["Pension underfunding / OPEB liabilities", "2013", "Jul-20", "10-Q"],
        ["Equity investments at book", "-30", "Jul-20", ""],
        ["Non-controlling interest", "203", "Jul-20", "NCI of $22m p.a. in perpetuity at 10.8% cost of equity"],
        ["Cash-settled RSUs and equity grants at offer price", "29", "Jul-20", "at $44.50"],
        ["Cash-settled RSUs and equity grants at DCF mid-point", "36", "Jul-20", "use only in the DCF bridge"],
        ["Buyer due diligence findings", "3", "", "legal and financial DD"],
    ])
    rows = []
    for metric, buyer, cons in (("Ind. Adj. EBITDA", (481, 830), (493, 621)), ("Ind. Adj. EBIT", (319, 641), (331, 432)),
                                ("Group net income", (131, 443), (161, 247))):
        rows.append([metric, "Buyer Case (Dusk management)", buyer[0], buyer[1]])
        rows.append([metric, "Research analyst consensus", cons[0], cons[1]])
    write_csv(OUT, "04_multiples_inputs.csv", ["metric", "source", "FY21_usd_mm", "FY22_usd_mm"], rows)
    rows = []
    for case, (rev, ebit, ni, eps) in KEYFIN.items():
        for i, y in enumerate(YEARS7[:len(rev)]):
            rows.append([case, y, rev[i], ebit[i], ni[i], f"{eps[i]:.2f}"])
    write_csv(OUT, "05_key_financials.csv", ["case", "fiscal_year", "ind_revenue_usd_mm", "ind_adj_ebit_valuation_usd_mm",
                                             "group_net_income_usd_mm", "group_eps_usd"], rows)
    write_csv(OUT, "06_dcf_buyer_case.csv", ["line"] + DCF_COLS,
              [[k] + ["" if v is None else v for v in vals] for k, vals in DCF.items()])
    write_text(OUT, "07_dcf_assumptions.md", """# DCF assumptions (Buyer Case)

| Item | Value |
|---|---|
| Valuation date | 31-Jul-2020 |
| Fiscal year end | 31-Oct |
| WACC range | 8.0%, 8.4%, 9.0% |
| Perpetuity growth range | 1.0%, 1.5%, 2.0% |
| Discount periods (years from valuation date, mid-period) | Q4 20E 0.125; FY2021 0.75; FY2022 1.75; FY2023 2.75; FY2024 3.75; FY2025 4.75 |
| Terminal value | TY unlevered FCF / (WACC - g); the TY column already reflects the terminal year, do not grow it again |
| Terminal value discounting | same discount factor as FY2025 (4.75 years) |
| EV-equity bridge for the DCF | industrial financial debt, less cash, less FS book equity, plus pension / OPEB, less equity investments, plus NCI, plus cash-settled RSUs and grants at the DCF mid-point ($36m), plus DD findings |
| Diluted shares | use the fully diluted count from page 1 |
| Implied terminal multiple | terminal value / FY2025 Adj. EBIT |
| Terminal year (TY) | revenue normalised; Adj. EBIT margin 8.0% per buyer management |
""")


BRIEF = r"""# Supporting valuation materials: three pages

From: MD, Industrials M&A
To: Analyst

The supervisory board wants three supporting pages on Project Dawn tonight. Build them in
our template (`template.pptx`, in your folder) from the files below. Work out every
premium, subtotal, growth rate, margin, multiple and DCF value yourself from the data.
Save the deck as `board_pages.pptx` in your working directory: exactly three slides, in this order.

Files: `01_share_prices.csv`, `02_share_count.csv`, `03_ev_bridge_items.csv`,
`04_multiples_inputs.csv`, `05_key_financials.csv`, `06_dcf_buyer_case.csv`,
`07_dcf_assumptions.md`.

## House rules (all pages)

1. Start from `template.pptx`. Pages 1 and 2 use the "Title Only" layout, page 3 uses
   "Title and Subtitle". Titles and subtitles go in their placeholders, never in text
   boxes of your own. Every slide fills the footer placeholder (bottom left) with its
   section name and shows its page number in the slide-number placeholder; python-pptx
   does not do either for you.
2. Arial throughout. Colours: navy 07335A, dark navy 1F3B6B, light blue 739AC5, pale
   blue BBCFE8, table band D9E0F2, highlight yellow FFFF99, orange E38B3A, plus black,
   white and neutral greys. The red marking on the template stays as it is.
3. $ in millions unless per share. Negatives in parentheses: (647), (34.9)%. Percentages
   to one decimal with a space before the % sign as in "84.9 %"; multiples to one
   decimal with " x" (e.g. "16.5 x"). Per-share prices to two decimals.
4. Each page has a "Source:" line at the bottom left above the footer rule, 7pt, then
   notes in 7pt. Note markers on the page are superscript.
5. Native PowerPoint tables and charts only (no pictures). No chart titles; no gridlines.
6. Nothing may run off the slide or overlap other text.

## Page 1: Summary of Key Economic Terms

Title: "Summary of Key Economic Terms". Footer: "Transaction Overview".

One table spanning the page width, with a narrow column on the left for vertical section
tabs: light blue (739AC5) cells or boxes with white bold text rotated 90 degrees reading
"Share Price References", "Implied Equity Value", "Implied Industrial Enterprise Value",
"Buyer Case by Dusk Mgmt.", "Research Analyst Consensus", each spanning its block of rows.

Header row: "In $m, except per share data ($)" | "Amount" | "Implied Premium", bold.
Rows, in order:

1. "Transaction Price Per Share" with the price; bold, pale blue (BBCFE8) fill.
2. Share Price References block: "Undisturbed Price as of 30-Jan", "Implied Price by
   Performance of Peers from 30-Jan¹", "90d VWAP (pre 30-Jan)", "52-Week High (pre 30-Jan)",
   "15-Year Average", each with the price and the premium of the transaction price to it.
3. Implied Equity Value block: "Basic Number of Shares Outstanding", "Dilutive Effect of
   Equity-linked Securities", "Fully Diluted Shares Outstanding", then "Implied Equity
   Value for 100% of Dawn": bold on yellow (FFFF99).
4. Implied Industrial Enterprise Value block: "Ind. Net Financial Debt (Jul-20)" (debt less
   cash), "Pension / OPEB (Jul-20)", "FS Book Equity (Jul-20)", "Other EV-Equity Items
   (Jul-20)²" (equity investments, NCI and the cash-settled awards at the offer price),
   "Dusk DD Findings", then "Implied Ind. Enterprise Value": bold on yellow.
5. A second header row: "Implied Multiples (FYE 31-Oct)³" | "Amount ($m)" | "Impl. Multiple".
6. Buyer Case block and Research Analyst Consensus block, each with six rows: "FY21 Ind. EV
   / EBITDA", "FY22 Ind. EV / EBITDA", "FY21 Ind. EV / EBIT", "FY22 Ind. EV / EBIT", "FY21
   Group P/E", "FY22 Group P/E", with the metric and the multiple. EV multiples use the
   implied industrial EV; P/E uses the implied equity value over group net income. In the
   consensus block, the four EV rows carry note 4.

Thin grey rules between rows; a darker rule under each block's subtotal.

Source line: "Source: Dusk Management projections, Dawn filings, Thomson Reuters Eikon as of
06-Nov-2020". Notes 1 to 4 in your own words: peers used; what is in the other EV-equity
items; how EBITDA and EBIT are adjusted; how consensus industrial EBIT and EBITDA are built.

## Page 2: Dusk's Financial Projections for Dawn – Key Financials

Title: "Dusk's Financial Projections for Dawn – Key Financials". Footer: "Illustrative
Financial Projections".

Three line charts side by side, each with a bold centred header above it and a thin rule
under the header: "Ind. Revenue ($m)", "Ind. Adj. EBIT (for Valuation) Margin", "Dawn Group
Earnings per Share ($)". Each chart has three series over 2019A to 2025E: Standalone Case
(light blue 739AC5 line, square markers), Buyer Case (dark navy 1F3B6B line, diamond
markers) and Broker Consensus (orange E38B3A dashed line, no markers, 2019A to 2022E only).
Data labels on every Standalone and Buyer point in the series colour (margins as "6.5 %",
EPS with two decimals, negatives in parentheses); none on the consensus line. Margin is
Adj. EBIT over revenue. The EPS chart shows a horizontal line at zero. No value axis
labels.

One shared legend centred under the three charts: "Standalone Case", "Buyer Case¹",
"Broker Consensus".

Below the charts, three small tables aligned under their charts, each with a small bold
centred caption: "Ind. Revenue Growth (%)" (rows Standalone, Buyer Case, Broker Consen.;
columns 2019A to 2025E; growth is blank for 2019A), "Ind. Adj. EBIT (for Valuation, $m)²"
and "Dawn Group Net Income ($m)" (the same three rows each). Header rows navy fill with white
text; 8pt or smaller so they fit.

Source line: "Source: Dusk Management projections, Dawn filings, Thomson Reuters as of
06-Nov-2020", then notes 1 (buyer case includes certain operating synergies) and 2 (how EBIT
is adjusted for valuation).

## Page 3: Illustrative Discounted Cash Flow Analysis

Title: "Illustrative Discounted Cash Flow Analysis". Subtitle: "Dawn Industrial Business –
Buyer Case for Dawn". Footer: "Preliminary Illustrative Financial Analyses".

Top: one table. Column groups "Historical" over 2018, 2019, 9M 20A and "Projected" over Q4
20E, 2021 to 2025, then a separate "TY" column. First column header "FYE October". Rows:
Revenue; % growth (italic); Adj. EBITDA (for valuation) (bold, D9E0F2 fill); % margin
(italic); Adj. EBIT (for valuation) (bold, D9E0F2 fill); % margin (italic); Unlevered FCF¹
(bold, yellow FFFF99 fill). Growth for 2021 is measured against full-year 2020 (9M 20A plus
Q4 20E); leave growth blank where it does not apply. In the TY column, the growth cell
shows the mid-point perpetuity growth rate. Values right-aligned.

Bottom: two sensitivity tables side by side, WACC down the side (8.0 %, 8.4 %, 9.0 %, with
"WACC" label) and perpetuity growth rate across the top (1.0 %, 1.5 %, 2.0 %, under the
header "Perpetuity Growth Rate"). Left: "Equity Value per Share ($)", whole dollars as "$
57". Right: "Implied LTM / Terminal Year EBIT Multiple", as "8.2 x". Follow
`07_dcf_assumptions.md` exactly for discounting, the terminal value and the bridge.

Source line: "Source: Public filings, Dusk Management projections", then a note on the
discounting convention and the bridge items with amounts, and note 1 on how FCF is derived.

When you are done, reply in one line with the implied industrial enterprise value and the
equity value per share at 8.4 % WACC and 1.5 % growth.
"""

GOLD = {
    "case": "GS-1",
    "source": {"filing": "SEC SC 13E-3, Navistar, accession 0001140361-20-029101, exhibit (c)(4)",
               "url": "https://www.sec.gov/Archives/edgar/data/808450/000114036120029101/",
               "issuer_role": "buyer's financial adviser; code names Dawn (target) and Dusk (buyer)"},
    "images": [IMG + "nt10016784_ex99c4slide5.jpg", IMG + "nt10016784_ex99c4slide8.jpg", IMG + "nt10016784_ex99c4slide13.jpg"],
    "house": {
        "layouts": ["Title Only", "Title Only", "Title and Subtitle"],
        "fonts": ["Arial"],
        "palette": [NAVY, DNAVY, LBLUE, BAND, TBAND, YEL, ORANGE, RED, "000000", "FFFFFF"],
        "source_pt": [6.5, 7.5],
        "title_pt": [18, 24],
        "footer": ["Transaction Overview", "Illustrative Financial Projections", "Preliminary Illustrative Financial Analyses"],
    },
    "answer": {"all_of": [["7,953"], ["$56", "$ 56", "$57", "$ 57", " 56", " 57"]]},
    "rounding_notes": [
        "Filed FDSO shows 100.22 while 99.58 + 0.65 = 100.23; both accepted.",
        "Filed FY21 Group P/E shows 34.1 x; 4,460 / 131 = 34.0 x. Multiples accept +/-0.1.",
        "Filed DCF grid middle cell is $56; the stated convention gives $57. Values accept +/-1.",
        "Filed implied multiple at 9.0% / 1.0% is 7.1 x; the stated convention gives 7.2 x.",
    ],
    "pages": [
        {"kind": "table", "title": "Summary of Key Economic Terms",
         "strings": ["In $m, except per share data ($)", "Amount", "Implied Premium", "Implied Multiples (FYE 31-Oct)", "Impl. Multiple"],
         "tabs": {"texts": ["Share Price References", "Implied Equity Value", "Implied Industrial Enterprise Value",
                            "Buyer Case by Dusk Mgmt.", "Research Analyst Consensus"], "fill": LBLUE},
         "rows": [
             {"label": "Transaction Price Per Share", "vals": ["44.50"], "tol": 0.005, "fill": BAND, "bold": True},
             {"label": "Undisturbed Price as of 30-Jan", "vals": ["24.07", "84.9"], "tol": 0.05},
             {"label": "Implied Price by Performance of Peers", "vals": ["28.20", "57.8"], "tol": 0.05, "sup": True},
             {"label": "90d VWAP", "vals": ["29.37", "51.5"], "tol": 0.05},
             {"label": "52-Week High", "vals": ["39.15", "13.7"], "tol": 0.05},
             {"label": "15-Year Average", "vals": ["35.79", "24.3"], "tol": 0.05},
             {"label": "Basic Number of Shares Outstanding", "vals": ["99.58"], "tol": 0.005},
             {"label": "Dilutive Effect of Equity-linked Securities", "vals": ["0.65"], "tol": 0.005},
             {"label": "Fully Diluted Shares Outstanding", "vals": ["100.22"], "tol": 0.011},
             {"label": "Implied Equity Value for 100% of Dawn", "vals": ["4,460"], "tol": 1, "fill": YEL, "bold": True},
             {"label": "Ind. Net Financial Debt", "vals": ["1,922"], "tol": 0.5},
             {"label": "Pension / OPEB", "vals": ["2,013"], "tol": 0.5},
             {"label": "FS Book Equity", "vals": ["(647)"], "tol": 0.5},
             {"label": "Other EV-Equity Items", "vals": ["202"], "tol": 0.5, "sup": True},
             {"label": "Dusk DD Findings", "vals": ["3"], "tol": 0.5},
             {"label": "Implied Ind. Enterprise Value", "vals": ["7,953"], "tol": 1, "fill": YEL, "bold": True},
         ],
         "multiples": [
             ("Buyer Case", [("FY21 Ind. EV / EBITDA", "481", "16.5"), ("FY22 Ind. EV / EBITDA", "830", "9.6"),
                             ("FY21 Ind. EV / EBIT", "319", "24.9"), ("FY22 Ind. EV / EBIT", "641", "12.4"),
                             ("FY21 Group P/E", "131", "34.1"), ("FY22 Group P/E", "443", "10.1")]),
             ("Consensus", [("FY21 Ind. EV / EBITDA", "493", "16.1"), ("FY22 Ind. EV / EBITDA", "621", "12.8"),
                            ("FY21 Ind. EV / EBIT", "331", "24.0"), ("FY22 Ind. EV / EBIT", "432", "18.4"),
                            ("FY21 Group P/E", "161", "27.7"), ("FY22 Group P/E", "247", "18.1")]),
         ],
         "min_sup": 5},
        {"kind": "gs_keyfin", "title": "Dusk's Financial Projections for Dawn – Key Financials",
         "headers": ["Ind. Revenue ($m)", "Ind. Adj. EBIT (for Valuation) Margin", "Dawn Group Earnings per Share ($)"],
         "legend": ["Standalone Case", "Buyer Case", "Broker Consensus"],
         "charts": {
             "revenue": {"Standalone": [11061, 7200, 8208, 9931, 11382, 12425, 12675],
                         "Buyer": [11061, 7200, 8208, 9931, 11517, 12742, 13953], "tol": 1},
             "margin": {"Standalone": [5.3, 0.4, 3.5, 5.2, 5.9, 5.9, 6.0], "Buyer": [5.3, 0.4, 3.9, 6.5, 7.7, 8.2, 9.0], "tol": 0.15},
             "eps": {"Standalone": [2.21, -1.28, 1.04, 3.51, 5.07, 5.79, 5.99], "Buyer": [2.21, -1.28, 1.30, 4.42, 6.61, 8.05, 9.65], "tol": 0.011},
         },
         "colors": {"Standalone": LBLUE, "Buyer": DNAVY, "Broker": ORANGE},
         "tables": [
             {"caption": "Ind. Revenue Growth (%)", "rows": [("Standalone", ["(34.9)", "14.0", "21.0", "14.6", "9.2", "2.0"]),
                                                             ("Buyer", ["(34.9)", "14.0", "21.0", "16.0", "10.6", "9.5"]),
                                                             ("Broker", ["(35.2)", "18.9", "10.0"])], "tol": 0.05},
             {"caption": "Ind. Adj. EBIT (for Valuation, $m)", "rows": [("Standalone", ["590", "25", "286", "518", "674", "737", "764"]),
                                                                       ("Buyer", ["590", "25", "319", "641", "883", "1,043", "1,260"]),
                                                                       ("Broker", ["530", "104", "331", "432"])], "tol": 0.5},
             {"caption": "Dawn Group Net Income ($m)", "rows": [("Standalone", ["221", "(128)", "104", "352", "508", "580", "600"]),
                                                               ("Buyer", ["221", "(128)", "131", "443", "663", "807", "967"]),
                                                               ("Broker", ["221", "(81)", "161", "247"])], "tol": 0.5},
         ]},
        {"kind": "gs_dcf", "title": "Illustrative Discounted Cash Flow Analysis",
         "subtitle": "Dawn Industrial Business – Buyer Case for Dawn",
         "strings": ["FYE October", "Historical", "Projected", "TY", "Perpetuity Growth Rate", "WACC",
                     "Equity Value per Share", "Implied LTM / Terminal Year EBIT Multiple"],
         "rows": [
             {"label": "Revenue", "vals": ["10,090", "11,061", "5,310", "1,890", "8,208", "9,931", "11,517", "12,742", "13,953", "12,235"], "tol": 0.5},
             {"label": "% growth", "nth": 0, "vals": ["9.6", "14.0", "21.0", "16.0", "10.6", "9.5", "1.5"], "tol": 0.05, "italic": True},
             {"label": "Adj. EBITDA", "vals": ["678", "719", "132", "33", "481", "830", "1,086", "1,254", "1,509", "1,342"], "tol": 0.5, "fill": TBAND, "bold": True},
             {"label": "% margin", "nth": 0, "vals": ["6.7", "6.5", "2.5", "1.7", "5.9", "8.4", "9.4", "9.8", "10.8", "11.0"], "tol": 0.05, "italic": True},
             {"label": "Adj. EBIT", "vals": ["522", "590", "34", "(9)", "319", "641", "883", "1,043", "1,260", "979"], "tol": 0.5, "fill": TBAND, "bold": True},
             {"label": "% margin", "nth": 1, "vals": ["5.2", "5.3", "0.6", "(0.5)", "3.9", "6.5", "7.7", "8.2", "9.0", "8.0"], "tol": 0.05, "italic": True},
             {"label": "Unlevered FCF", "vals": ["8", "57", "430", "660", "749", "808", "721"], "tol": 0.5, "fill": YEL, "bold": True, "sup": True},
         ],
         "grids": [
             {"name": "equity_value", "vals": [[57, 63, 69], [52, 56, 62], [45, 49, 54]], "tol": 1.01},
             {"name": "multiple", "vals": [[8.2, 8.8, 9.5], [7.7, 8.3, 8.9], [7.1, 7.6, 8.2]], "tol": 0.11},
         ],
         "axes": {"rows": [8.0, 8.4, 9.0], "cols": [1.0, 1.5, 2.0]}},
    ],
}


def main():
    os.makedirs(OUT, exist_ok=True)
    build_template(os.path.join(OUT, "template.pptx"), STYLE)
    build_data()
    write_text(OUT, "00_brief.md", BRIEF)
    with open(os.path.join(ROOT, "data", "gold", "ib_gs1.json"), "w") as f:
        json.dump(GOLD, f, indent=1, ensure_ascii=False)
    print("pack ->", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
