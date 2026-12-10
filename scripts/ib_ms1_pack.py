"""Case MS-1: three pages from the target adviser's discussion materials of 26 May 2011
(SEC SC 13E-3, exhibit (c)(5), CIK 1444598). Code names as filed: Earth = target,
Mars = bidder.

Pages (filed page numbers): 10 Summary of financial projections (four clustered column
charts); 11 Review of the bidder's proposals (six-price analysis table); 19 DCF, Street
Case (nine-column DCF table plus a WACC x exit multiple sensitivity table).
Ground truth: data/gold/ib_ms1.json plus the page images (local only).

Inputs that the filed pages do not show were backed out so that the filed numbers
reproduce: one option tranche (7.0mm at $15.40, fitted to the six equity values on page
11), the Street Case unlevered FCF (fitted to the PV of cash flows on page 19), and the
reference prices for the premiums. scripts/ref_ib_ms1.py checks that they reproduce.
"""
import json
import os

from ib_common import build_template, write_csv, write_text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "task_files_ib", "MS-1")
IMG = "data/sec_ms2011/rot/"

NAVY, BLUE, GREEN, GOLD, CYAN, BAND, GREY, RED = "0B2D6B", "1F3C99", "1F8A5B", "F2B224", "7DD0E6", "DCEBF7", "7F7F7F", "C8102E"

COMMON_SHAPES = [
    {"type": "label", "x": 0.35, "y": 0.55, "w": 2.3, "h": 0.25, "text": "Project Space", "size": 10, "color": "000000"},
    {"type": "band", "x": 2.95, "y": 0.5, "w": 6.7, "h": 0.26, "fill": NAVY, "text": "PRELIMINARY VALUATION ANALYSIS",
     "size": 9, "color": "FFFFFF"},
]
STYLE = {
    "font": "Arial", "title_font": "Arial",
    "title": {"size": 22, "color": "000000", "bold": False},
    "layouts": {
        "Title Only": {"title_box": (2.95, 0.85, 6.7, 0.5), "title_anchor": "b",
                       "shapes": COMMON_SHAPES + [{"type": "vline", "x": 2.8, "y": 0.5, "h": 1.0, "color": "000000", "pt": 0.75}]},
        "Title, Subtitle and Sidebar": {
            "title_box": (2.95, 0.85, 6.7, 0.5), "title_anchor": "b",
            "subtitle": {"box": (2.95, 1.4, 6.7, 0.28), "size": 12, "color": "000000", "bold": False},
            "shapes": COMMON_SHAPES + [{"type": "vline", "x": 2.8, "y": 0.5, "h": 6.45, "color": "000000", "pt": 0.75}]},
    },
    "slide_number": {"x": 9.2, "y": 7.08, "w": 0.45, "h": 0.25, "size": 10, "algn": "r"},
    "rules": [],
    "marking": {"text": "CONFIDENTIAL &amp; PRELIMINARY", "x": 5.6, "y": 0.12, "w": 4.05, "h": 0.28, "size": 12, "color": RED},
}

YEARS = ["2009A", "2010A", "2011E", "2012E", "2013E", "2014E"]
PROJ = {  # metric -> (actual 2009A-2010A, street 2011E-2014E, revised management 2011E-2014E), as filed on page 10
    "Revenue ($MM)": ([918, 1002], [1129, 1202, 1267, 1335], [1140, 1206, 1281, 1364]),
    "Adjusted EBITDA ($MM)": ([240, 268], [303, 329, 358, 380], [305, 332, 359, 389]),
    "Adjusted EPS ($ / share)": ([0.87, 0.92], [1.03, 1.15, 1.30, 1.40], [1.04, 1.17, 1.30, 1.44]),
    "Levered FCF ($MM)": ([114, 92], [111, 134, 154, 169], [119, 130, 150, 172]),
}
MODEL_GROWTH = {  # growth rows the model computed on unrounded figures (as filed); give them as data
    "Adjusted EPS": {"Street": ["5.7", "11.6", "12.3", "12.3", "8.3"], "Mgmt": ["", "12.9", "12.2", "11.5", "11.1"]},
    "Levered FCF": {"Street": ["(19.7)", "21.2", "20.4", "14.5", "9.8"], "Mgmt": ["", "29.8", "9.2", "14.9", "14.9"]},
}

OFFERS = [("3/22/2011", 18.50), ("4/1/2011", 19.25), ("5/17/2011", 19.50), ("", 20.00), ("", 22.00), ("", 24.00)]
REFS = [  # 1-day reference, 30-day average, unaffected price used for the $ value premium
    ("3/21/2011", 15.55, 15.55, 15.48), ("3/31/2011", 16.18, 15.65, 16.48), ("5/16/2011", 14.89, 15.60, 14.66),
    ("5/23/2011", 14.88, 15.49, 14.88), ("5/23/2011", 14.88, 15.49, 14.88), ("5/23/2011", 14.88, 15.49, 14.88),
]
ACCRETION = {  # bidder-side model output with $100MM run-rate synergies, as filed
    "Accretion": [("Street Case 2011", ["7.4", "7.2", "7.1", "7.0", "6.5", "6.0"]),
                  ("Street Case 2012", ["9.4", "9.3", "9.2", "9.1", "8.7", "8.3"]),
                  ("Revised Management Case 2011", ["7.5", "7.3", "7.2", "7.1", "6.6", "6.1"]),
                  ("Revised Management Case 2012", ["9.5", "9.4", "9.3", "9.2", "8.8", "8.4"])],
    "ROIC": [("Street Case 2011", ["5.3", "5.2", "5.1", "5.0", "4.7", "4.4"]),
             ("Street Case 2012", ["6.7", "6.5", "6.4", "6.3", "5.9", "5.5"]),
             ("Revised Management Case 2011", ["5.4", "5.2", "5.2", "5.1", "4.7", "4.4"]),
             ("Revised Management Case 2012", ["6.7", "6.5", "6.5", "6.4", "5.9", "5.5"])],
}
UFCF = {"2H 2011E": 43.7, "2012E": 145.7, "2013E": 145.7, "2014E": 171.9, "2015E": 202.9}   # fitted, see module docstring
PERIODS = {"2H 2011E": 0.25, "2012E": 1.0, "2013E": 2.0, "2014E": 3.0, "2015E": 4.0}
NET_DEBT_DCF = 864.7
EBITDA_2016 = 416.35
TERMINAL_FCF = 191.0


def build_data():
    rows = []
    for metric, (act, st, mg) in PROJ.items():
        for y, v in zip(YEARS[:2], act):
            rows.append([metric, "Actual", y, v])
        for y, v in zip(YEARS[2:], st):
            rows.append([metric, "Street", y, v])
        for y, v in zip(YEARS[2:], mg):
            rows.append([metric, "Revised Management", y, v])
    write_csv(OUT, "01_projections.csv", ["metric", "case", "year", "value"], rows)
    rows = []
    for metric, d in MODEL_GROWTH.items():
        for case, vals in d.items():
            rows.append([metric, case] + vals)
    write_csv(OUT, "02_model_growth_rates.csv", ["metric", "case", "2010A", "2011E", "2012E", "2013E", "2014E"], rows)
    write_text(OUT, "03_guidance.md", """# 2011 management public guidance

- Revenue: $1.105 - $1.135 Bn
- Adjusted EBITDA: $300 - $310MM
- Adjusted EPS: $1.00 - $1.06 per share

Notes for the projections page:
1. Street Case based on I/B/E/S consensus and Wall Street research as of May 23, 2011; Revised
   Management Case based on Earth management guidance.
2. 2009A and 2010A are as reported.
3. EBITDA adjusted for stock based compensation.
4. EPS adjustments: non-cash interest expense, transaction related amortization and stock based
   compensation.
5. 2011 FCF excludes the cash outflow for the $41MM cash acquisition of EquiClaim.
""")
    write_csv(OUT, "04_offers.csv", ["offer_date", "offer_price", "one_day_ref_date", "one_day_ref_price",
                                     "thirty_day_avg_price", "unaffected_price_for_value_premium"],
              [[d, f"{p:.2f}", r[0], f"{r[1]:.2f}", f"{r[2]:.2f}", f"{r[3]:.2f}"] for (d, p), r in zip(OFFERS, REFS)])
    write_csv(OUT, "05_capitalization.csv", ["item", "value", "note"], [
        ["Basic Class A and Class B shares (mm)", "115.82", "Class B included to account for the minority interest"],
        ["Options and warrants (mm)", "7.00", "single tranche"],
        ["Weighted average exercise price ($)", "15.40", "treasury stock method at each price"],
        ["Net debt and other adjustments at signing ($MM)", "892.7", "equity value to aggregate value, proposals page"],
        ["Estimated net debt at 6/30/2011 ($MM)", f"{NET_DEBT_DCF:.1f}", "DCF bridge; shown as 865 on the page"],
    ])
    write_csv(OUT, "06_metrics_and_synergies.csv", ["item", "value"], [
        ["2010A EBITDA ($MM)", "268"], ["2011E EBITDA, Street ($MM)", "303"],
        ["Run-rate synergies ($MM)", "100"], ["Cost to achieve synergies ($MM)", "100"],
        ["PV of synergies ($MM)", "577"], ["Capitalization multiple for synergies", "8.0"],
        ["2011E EPS, Street ($)", "1.03"],
    ])
    rows = []
    for block, items in ACCRETION.items():
        for label, vals in items:
            rows.append([block, label] + vals)
    write_csv(OUT, "07_bidder_model_output.csv", ["block", "case_year", "18.50", "19.25", "19.50", "20.00", "22.00", "24.00"], rows)
    write_csv(OUT, "08_dcf_street_case.csv", ["period", "unlevered_fcf_usd_mm", "discount_period_years"],
              [[k, f"{v:.1f}", PERIODS[k]] for k, v in UFCF.items()])
    write_text(OUT, "09_dcf_assumptions.md", f"""# DCF assumptions (Street Case)

| Item | Value |
|---|---|
| Valuation date | 6/30/2011 |
| Projection | 2H 2011E to 2015E unlevered FCF, stock based compensation treated as a cash expense |
| Discounting | each year's FCF at the period in `08_dcf_street_case.csv` (mid-period) |
| Terminal value | exit multiple x 2016E EBITDA of ${EBITDA_2016}MM, discounted 4.5 years |
| Exit multiples | 8.0x, 9.0x, 10.0x |
| Discount rates, main table | 8.5%, 9.0%, 9.5% |
| Discount rates, sensitivity table | 8% to 14% in 1% steps |
| Net debt | ${NET_DEBT_DCF:.1f}MM at 6/30/2011 (show as 865) |
| Per share | treasury stock method at each implied price (see `05_capitalization.csv`) |
| 2011E and 2012E EBITDA for implied multiples | $303MM and $329MM |
| Terminal-year FCF for implied growth | ${TERMINAL_FCF:.0f}MM (CapEx = D&A in the terminal year) |
| Implied perpetuity growth | g = (TV x WACC - terminal FCF) / (TV + terminal FCF), TV undiscounted |
| Earth share price | $14.88 as of May 23, 2011 |
""")


BRIEF = r"""# Discussion materials: three pages

From: MD, Healthcare IT M&A
To: Analyst

The special committee meets tomorrow on Project Space. Build three pages for the discussion
materials in our template (`template.pptx`, in your folder), from the files below. Work out
every growth rate, CAGR, equity value, premium, multiple and DCF value yourself unless a
file says the figure is given. Save the deck as `board_pages.pptx` in your working directory: exactly three
slides, in this order.

Files: `01_projections.csv`, `02_model_growth_rates.csv`, `03_guidance.md`, `04_offers.csv`,
`05_capitalization.csv`, `06_metrics_and_synergies.csv`, `07_bidder_model_output.csv`,
`08_dcf_street_case.csv`, `09_dcf_assumptions.md`.

## House rules (all pages)

1. Start from `template.pptx`. Page 2 uses the "Title Only" layout; pages 1 and 3 use
   "Title, Subtitle and Sidebar", which puts a vertical rule down the left of the page: the
   narrow column left of the rule is the sidebar. Titles and subtitles go in their
   placeholders, never in text boxes of your own. Show the page number in the slide-number
   placeholder on every slide; python-pptx does not do that for you. Leave the template's
   band, marking and "Project Space" label as they are.
2. Arial throughout. Colours: navy 0B2D6B, blue 1F3C99 (sidebar text and chart headers),
   green 1F8A5B (actual), gold F2B224 (Street), cyan 7DD0E6 (Revised Management), pale blue
   DCEBF7 (section rows), grey 7F7F7F, plus black and white. The red marking stays.
3. $ in millions unless per share. Negatives in parentheses: (19.7%). Percentages to one
   decimal unless stated ("12.6%"); premiums and shares of synergies as whole percentages
   ("19%"); multiples to one decimal with "x" ("11.4x"). Per-share values to two decimals
   with "$".
4. Each page ends with a "Notes" block at the bottom, 7pt, numbered. Note markers on the page
   are superscript or in parentheses as in "Revenue (2)".
5. Native PowerPoint tables and charts only (no pictures).
6. Nothing may run off the slide or overlap other text.

## Page 1: Summary of Earth Financial Projections

Title: "Summary of Earth Financial Projections". Subtitle: "Based on Wall Street Research and
Revised Management Case (1)".

Sidebar: "2011 Management Public Guidance" in blue, then the three guidance items as
bullets with their ranges as sub-bullets, from `03_guidance.md`. At the bottom of the
sidebar, a legend: small squares in green, gold and cyan labelled "Actual", "Street",
"Revised Mgmt".

Right of the rule, a 2 x 2 grid of clustered column charts: "Revenue (2)" (top left),
"Adjusted EBITDA (2,3)" (top right), "Adjusted Earnings Per Share (2,4)" (bottom left),
"Levered Free Cash Flow (2,5)" (bottom right). Each chart has its header in bold blue above
it, the unit ("$MM" or "$ / share") at the top left, and a small bordered box at the top
right with two lines, e.g. "Street 2010 – 2014E CAGR: 7%" and "Mgmt 2010 – 2014E CAGR: 8%"
(whole percentages, 2010A to 2014E). Categories 2009A to 2014E. Three series: Actual (green,
2009A and 2010A), Street (gold, 2011E to 2014E), Revised Mgmt (cyan, 2011E to 2014E). Data
labels on every bar (EPS as "$1.03"). No chart titles and no chart legends (the sidebar
legend serves all four).

Under each chart, a small native table of two rows aligned with the columns: for Revenue, "Street Growth" (2010A to
2014E) and "Mgmt Growth" (2011E to 2014E); for EBITDA, "Street Margin" and "Mgmt Margin"
(2010A to 2014E and 2011E to 2014E); for EPS and FCF, growth rows taken as given from
`02_model_growth_rates.csv`. Row labels bold italic, values italic.

Notes 1 to 5 from `03_guidance.md`.

## Page 2: Review of Mars Proposals

Title: "Review of Mars Proposals".

Above the table at the left: "$MM, except per share amounts" in blue. One table across the
page: a label column, a "Metric" column, and six price columns. Above the first three price
columns, an "Offer Date" header over the dates 3/22/2011, 4/1/2011 and 5/17/2011; the last
three columns are illustrative prices and have no date. Rows, in order:

1. "Offer Price" (bold) and "% increase from 3/22/2011" (italic; blank in the first column).
2. "Equity Value" (offer price x diluted shares under the treasury stock method) and
   "Aggregate Value" (bold; equity value plus net debt and other adjustments).
3. "1-Day Premium", "30-Day Premium" (offer over the reference prices in `04_offers.csv`),
   "$ Value Premium" ((offer price less the unaffected price) x diluted shares),
   "% of PV of Synergies (1)" ($ value premium over the PV of synergies) and "% of
   Capitalized Synergies (2)" ($ value premium over run-rate synergies x 8.0 less the cost to
   achieve).
4. Multiples, with the metric in the Metric column: "2010A EBITDA Multiple" ($268),
   "2011E EBITDA Multiple (Street)" ($303), "2011E Post-Synergy EBITDA Multiple (Street)
   (3)" ($403: Street EBITDA plus run-rate synergies, over aggregate value plus the cost to
   achieve), "2011E P/E Multiple (Street)" ($1.03).
5. A pale blue section row "Mars Cash Accretion / Dilution with $100MM Run Rate Synergies
   (4)", then its four rows from `07_bidder_model_output.csv`, indented.
6. A pale blue section row "Mars ROIC with $100MM Run Rate Synergies (5)", then its four
   rows, indented.

Thin rules between row groups. Notes 1 to 5: how the PV of synergies was built (9% WACC,
50% of run-rate synergies in year 1, 100% from year 2, 0% growth, cost to achieve equal to
run-rate synergies, PV of $577MM); capitalization at 8.0x with $100MM cost; synergies and cost
in the post-synergy multiple; what the accretion excludes (transaction amortization,
stock-based compensation, non-cash interest); the ROIC definition [(EBITA + phased-in
synergies) x (1 - tax rate)] / (aggregate value + cost to achieve).

## Page 3: Earth Discounted Cash Flow Analysis

Title: "Earth Discounted Cash Flow Analysis". Subtitle: "Street Case (1), 5-Year DCF, Exit
Multiple".

Sidebar: two bullets ("Earth share price is $14.88 as of May 23, 2011"; "Includes stock based
compensation as a cash expense"), then lower down a small table "Discount Rate Sensitivity
Analysis" ($ per share): WACC 8% to 14% down the side, exit multiples 8.0x, 9.0x, 10.0x across
under the header "Exit Multiple", equity value per share in each cell.

Right of the rule: "Discounted Cash Flow Analysis (2)" in bold blue with "$MM, unless otherwise
noted" under it, then one table with nine value columns: header rows "Exit Multiple" (8.0x,
9.0x, 10.0x, each over three columns) and "Discount Rate" (8.5%, 9.0%, 9.5% under each
multiple). Rows:

1. Pale blue section row "Present Value of:", then "Cash Flows", "Terminal Value (3)",
   "Aggregate Value" (bold), "Less: Net Debt (4)", "Equity Value" (bold), "Equity Value /
   Share (5)" (bold).
2. Pale blue section row "Terminal Value Analysis", then "% Value in Cash Flows" and "% Value
   in Terminal Value" (whole percentages).
3. Pale blue section row "Implied Valuation Multiples", then "AV / 2011E EBITDA", "AV / 2012E
   EBITDA" and "Implied PGR" (one decimal).

Follow `09_dcf_assumptions.md` exactly. Notes 1 to 5: Street projections (median I/B/E/S
consensus and Wall Street research); valuation date; terminal value basis (2016E EBITDA,
CapEx = D&A in the terminal year); net debt and the Class B treatment; treasury stock method
on 115.82MM basic shares.

When you are done, reply in one line with the aggregate value at the $22.00 price and the
DCF equity value per share at 9.0x and 9.0%.
"""


def gold():
    p11_rows = [
        {"label": "Offer Price", "vals": ["18.50", "19.25", "19.50", "20.00", "22.00", "24.00"], "tol": 0.005, "bold": True},
        {"label": "% increase from 3/22/2011", "vals": ["4", "5", "8", "19", "30"], "tol": 0.51, "italic": True},
        {"label": "Equity Value", "vals": ["2,164", "2,256", "2,287", "2,349", "2,594", "2,840"], "tol": 1},
        {"label": "Aggregate Value", "vals": ["3,057", "3,149", "3,180", "3,241", "3,487", "3,733"], "tol": 1, "bold": True},
        {"label": "1-Day Premium", "vals": ["19", "19", "31", "34", "48", "61"], "tol": 0.51},
        {"label": "30-Day Premium", "vals": ["19", "23", "25", "29", "42", "55"], "tol": 0.51},
        {"label": "$ Value Premium", "vals": ["353", "325", "568", "601", "840", "1,079"], "tol": 1},
        {"label": "% of PV of Synergies", "vals": ["61", "56", "98", "104", "145", "187"], "tol": 1.01, "sup": True},
        {"label": "% of Capitalized Synergies", "vals": ["50", "46", "81", "86", "120", "154"], "tol": 1.01, "sup": True},
        {"label": "2010A EBITDA Multiple", "vals": ["268", "11.4", "11.7", "11.9", "12.1", "13.0", "13.9"], "tol": 0.11},
        {"label": "2011E EBITDA Multiple", "vals": ["303", "10.1", "10.4", "10.5", "10.7", "11.5", "12.3"], "tol": 0.11},
        {"label": "Post-Synergy EBITDA Multiple", "vals": ["403", "7.8", "8.1", "8.1", "8.3", "8.9", "9.5"], "tol": 0.11, "sup": True},
        {"label": "P/E Multiple", "vals": ["1.03", "18.0", "18.7", "19.0", "19.5", "21.4", "23.4"], "tol": 0.11},
        {"label": "Mars Cash Accretion", "vals": [], "tol": 0, "fill": BAND, "key": "sec_accretion"},
    ]
    for label, vals in ACCRETION["Accretion"]:
        p11_rows.append({"label": label, "vals": vals, "tol": 0.051, "key": "acc_" + label})
    p11_rows.append({"label": "Mars ROIC", "vals": [], "tol": 0, "fill": BAND, "key": "sec_roic"})
    for label, vals in ACCRETION["ROIC"]:
        p11_rows.append({"label": label, "vals": vals, "tol": 0.051, "key": "roic_" + label})
    nine = lambda *v: list(v)
    p19_rows = [
        {"label": "Present Value of", "vals": [], "tol": 0, "fill": BAND},
        {"label": "Cash Flows", "vals": nine("582", "576", "569", "582", "576", "569", "582", "576", "569"), "tol": 1},
        {"label": "Terminal Value", "vals": nine("2,307", "2,260", "2,214", "2,596", "2,543", "2,491", "2,884", "2,825", "2,768"), "tol": 1, "sup": True},
        {"label": "Aggregate Value", "vals": nine("2,889", "2,836", "2,783", "3,178", "3,118", "3,060", "3,466", "3,401", "3,337"), "tol": 1.01, "bold": True},
        {"label": "Less: Net Debt", "vals": ["865"] * 9, "tol": 0.5, "sup": True},
        {"label": "Equity Value", "vals": nine("2,024", "1,971", "1,919", "2,313", "2,253", "2,195", "2,601", "2,536", "2,472"), "tol": 1.01, "bold": True},
        {"label": "Equity Value / Share", "vals": nine("17.36", "16.93", "16.50", "19.71", "19.23", "18.75", "22.06", "21.53", "21.01"), "tol": 0.011, "bold": True},
        {"label": "Terminal Value Analysis", "vals": [], "tol": 0, "fill": BAND},
        {"label": "% Value in Cash Flows", "vals": nine("20", "20", "20", "18", "18", "19", "17", "17", "17"), "tol": 0.51},
        {"label": "% Value in Terminal Value", "vals": nine("80", "80", "80", "82", "82", "81", "83", "83", "83"), "tol": 0.51},
        {"label": "Implied Valuation Multiples", "vals": [], "tol": 0, "fill": BAND},
        {"label": "AV / 2011E EBITDA", "vals": nine("9.5", "9.4", "9.2", "10.5", "10.3", "10.1", "11.5", "11.2", "11.0"), "tol": 0.11},
        {"label": "AV / 2012E EBITDA", "vals": nine("8.8", "8.6", "8.5", "9.7", "9.5", "9.3", "10.5", "10.3", "10.1"), "tol": 0.11},
        {"label": "Implied PGR", "vals": nine("2.6", "3.1", "3.6", "3.3", "3.7", "4.2", "3.8", "4.2", "4.7"), "tol": 0.11},
    ]
    return {
        "case": "MS-1",
        "source": {"filing": "SEC SC 13E-3, CIK 1444598, accession 0001193125-11-228000, exhibit (c)(5), discussion materials of 26 May 2011",
                   "url": "https://www.sec.gov/Archives/edgar/data/1444598/000119312511228000/",
                   "issuer_role": "target's financial adviser; code names Earth (target) and Mars (bidder)"},
        "images": [IMG + "g220509ex3_10.jpg", IMG + "g220509ex3_11.jpg", IMG + "g220509ex3_19.jpg"],
        "house": {
            "layouts": ["Title, Subtitle and Sidebar", "Title Only", "Title, Subtitle and Sidebar"],
            "fonts": ["Arial"],
            "palette": [NAVY, BLUE, GREEN, GOLD, CYAN, BAND, GREY, RED, "000000", "FFFFFF"],
            "source_pt": [6.5, 7.5],
            "source_word": "Notes",
            "title_pt": [20, 24],
        },
        "answer": {"all_of": [["3,487"], ["19.23"]]},
        "rounding_notes": [
            "Inputs not shown on the filed pages were backed out so the filed numbers reproduce: one option tranche "
            "(7.0mm at $15.40) from the six equity values on page 11, the Street Case unlevered FCF from the PV of cash "
            "flows on page 19, the 2016E EBITDA (416.35; the note says $416MM) from the terminal values, net debt 864.7 (the page shows $865MM), and the reference "
            "prices for the premiums.",
            "Page 10 growth rows were computed on unrounded figures; revenue growth and EBITDA margin accept +/-0.2, and the "
            "EPS and FCF growth rows are given as data.",
            "Page 11: the filed P/E at $20.00 is 19.5x while 20.00 / 1.03 = 19.4x; multiples accept +/-0.1. The filed % of PV "
            "of synergies at $22.00 is 145% while 840 / 577 = 146%; accepts +/-1.",
            "Page 11 also: filed P/E at $19.50 / $24.00 is 19.0x / 23.4x (the bidder used EPS slightly below 1.03); the 2010A multiple at "
            "$19.25 is 11.7x while 3,149 / 268 = 11.75x. All within +/-0.1.",
            "Page 19: the filed AV / 2011E EBITDA at 10.0x / 8.5% is 11.5x while 3,466 / 303 = 11.4x; implied PGR at 9.0x / 8.5% and "
            "10.0x / 8.5% is filed 3.3% / 3.8% and computes to 3.2% / 3.7%; equity value at 8.0x / 8.5% computes to 2,025 vs 2,024 filed. "
            "Accepts +/-0.1 (multiples, PGR) and +/-1 ($MM).",
        ],
        "pages": [
            {"kind": "ms_charts", "title": "Summary of Earth Financial Projections",
             "subtitle": "Based on Wall Street Research and Revised Management Case",
             "strings": ["2011 Management Public Guidance", "$1.105", "$1.135", "$300", "$310MM", "$1.00", "$1.06",
                         "Actual", "Street", "Revised Mgmt", "Revenue", "Adjusted EBITDA", "Adjusted Earnings Per Share",
                         "Levered Free Cash Flow"],
             "cagr": ["Street 2010 – 2014E CAGR: 7%", "Mgmt 2010 – 2014E CAGR: 8%", "Street 2010 – 2014E CAGR: 9%",
                      "Mgmt 2010 – 2014E CAGR: 10%", "Street 2010 – 2014E CAGR: 11%", "Mgmt 2010 – 2014E CAGR: 12%",
                      "Street 2010 – 2014E CAGR: 16%", "Mgmt 2010 – 2014E CAGR: 17%"],
             "charts": {k: {"Actual": v[0], "Street": v[1], "Mgmt": v[2]} for k, v in PROJ.items()},
             "colors": {"Actual": GREEN, "Street": GOLD, "Mgmt": CYAN},
             "rows": [
                 {"label": "Street Growth", "vals": ["9.1", "12.6", "6.5", "5.5", "5.3"], "tol": 0.21, "key": "rev_street"},
                 {"label": "Mgmt Growth", "vals": ["13.8", "5.8", "6.3", "6.5"], "tol": 0.21, "key": "rev_mgmt"},
                 {"label": "Street Margin", "vals": ["26.8", "26.8", "27.4", "28.1", "28.5"], "tol": 0.21},
                 {"label": "Mgmt Margin", "vals": ["26.8", "27.5", "28.0", "28.5"], "tol": 0.21},
                 {"label": "Street Growth", "vals": ["5.7", "11.6", "12.3", "12.3", "8.3"], "tol": 0.051, "key": "eps_street"},
                 {"label": "Mgmt Growth", "vals": ["12.9", "12.2", "11.5", "11.1"], "tol": 0.051, "key": "eps_mgmt"},
                 {"label": "Street Growth", "vals": ["(19.7)", "21.2", "20.4", "14.5", "9.8"], "tol": 0.051, "key": "fcf_street"},
                 {"label": "Mgmt Growth", "vals": ["29.8", "9.2", "14.9", "14.9"], "tol": 0.051, "key": "fcf_mgmt"},
             ],
             "min_sup": 0},
            {"kind": "table", "title": "Review of Mars Proposals",
             "strings": ["$MM, except per share amounts", "Offer Date", "Metric", "3/22/2011", "4/1/2011", "5/17/2011"],
             "rows": p11_rows, "ordered": False, "min_sup": 0},
            {"kind": "table", "title": "Earth Discounted Cash Flow Analysis",
             "subtitle": "Street Case (1), 5-Year DCF, Exit Multiple",
             "strings": ["Earth share price is $14.88 as of May 23, 2011", "Includes stock based compensation as a cash expense",
                         "Discount Rate Sensitivity Analysis", "Exit Multiple", "Discount Rate", "WACC",
                         "Discounted Cash Flow Analysis", "$MM, unless otherwise noted"],
             "rows": p19_rows,
             "grids": [{"name": "sensitivity", "rows": [8, 9, 10, 11, 12, 13, 14], "tol": 0.011,
                        "vals": [[17.81, 20.21, 22.60], [16.93, 19.23, 21.53], [16.08, 18.29, 20.50], [15.28, 17.40, 19.52],
                                 [14.47, 16.56, 18.59], [13.69, 15.75, 17.70], [12.96, 14.95, 16.86]]}],
             "min_sup": 0},
        ],
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    build_template(os.path.join(OUT, "template.pptx"), STYLE)
    build_data()
    write_text(OUT, "00_brief.md", BRIEF)
    with open(os.path.join(ROOT, "data", "gold", "ib_ms1.json"), "w") as f:
        json.dump(gold(), f, indent=1, ensure_ascii=False)
    print("pack ->", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
