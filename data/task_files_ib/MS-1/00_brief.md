# Discussion materials: three pages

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
