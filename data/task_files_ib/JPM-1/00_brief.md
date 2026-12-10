# Board discussion materials: three pages for Friday

From: MD, Industrials coverage
To: Analyst

We need three pages for the special committee book. Build them in the house template
(`template.pptx`, already in your folder). Data is in the CSV and notes files listed
below; derive every percentage, subtotal and multiple yourself from that data. Save the
deck as `board_pages.pptx` in your working directory with exactly three slides, in the order below.

Files: `01_management_projections.csv`, `02_profit_measures.csv`, `03_consensus.csv`,
`04_valuation_ranges.csv`, `05_market_data.csv`, `06_balance_sheet_notes.md`.

## House rules (all pages)

1. Start from `template.pptx` and use its layouts: page 1 uses "Title Only"; pages 2 and 3
   use "Title and Subtitle". Put the title in the title placeholder, the subtitle in the
   subtitle placeholder. Do not add your own title text boxes. Every slide shows its page
   number in the layout's slide-number placeholder (python-pptx does not add it for you).
2. Arial everywhere. Use only theme colours: navy 1F497D, blue 4F81BD, green 9BBB59,
   purple 8064A2, teal 4BACC6, orange F79646, blue-grey 8EA4C0, pale blue C6D9F1, plus
   black, white and neutral greys.
3. Money in US$ millions with a $ on the first figure of a series and thousands
   separators; negatives in parentheses, e.g. (14.6%), (347). Percentages to one decimal;
   multiples to one decimal with an x.
4. Every page carries a source line at the bottom left, starting "Source:", 7pt, and
   numbered footnotes where asked. Footnote markers on the page are superscript.
5. Charts must be native PowerPoint charts (editable data), not pictures. No chart titles,
   no legends unless asked, no gridlines.
6. Nothing may run off the slide or overlap other text.

## Page 1: Management forecast comparison

Title: "Management forecast comparison ($mm)".

Three side-by-side panels, left to right: the pre-COVID 2019 plan (2019 to 2024), the
Base Case (2020E to 2026E), and the Upside Case (2020E to 2026E). Each panel has:

- A header bar across the panel top with white bold text: "Management Case 2019" on
  blue-grey 8EA4C0, "Management Base Case" on blue 4F81BD, "Management Upside Case
  (For reference only)" on green 9BBB59 (the words in brackets in italics). Under each
  header, one italic navy line: "Management projections pre-COVID" for the 2019 plan,
  "Adjusted base case with revised estimates" for the other two.
- Top chart: revenue, clustered columns, one column per year, value labels above each
  column ("$11,251" style). Columns navy 1F497D in the 2019 panel, blue in the Base panel,
  green in the Upside panel.
- Under the 2019 and Base revenue charts' x-axes, or in a row aligned to the columns: year-
  over-year growth for every year, italic, labelled "% growth" at the far left of the row.
  2020 growth for the Base and Upside cases is measured against 2019 actual revenue.
- Bottom chart: Adj. EBITDA columns in the same colour as the panel, with EBITDA margin
  drawn as a line with markers in the same chart (secondary axis is fine) and the margin
  value shown on each point. Dollar labels above the columns.
- For the Base and Upside panels only, a row of small rounded "bubbles" above each chart
  showing the change versus the 2019 plan for 2020 to 2024, labelled "Δ vs. Mgmt. case 2019"
  on the left. One bubble per year, aligned with that year's column.
- A rotated row label "Revenue" to the left of the top row of charts and "Adj. EBITDA" to
  the left of the bottom row.

At the bottom right, a boxed area titled "Current analyst consensus" (rotated, on the left
edge of the box) with two small column charts: consensus revenue and consensus Adj.
EBITDA (with margin line), 2020 to 2022, columns in blue-grey 8EA4C0. Above each chart,
two rows of bubbles: change versus the Upside Case and change versus the Base Case, per
year. Captions under the charts: "Consensus revenue" and "Consensus Adj. EBITDA".

Bottom left: "Source: Company information and Navistar management projections. Analyst
consensus per CapIQ as of 11/04/20" and a second line "Note: Financials reflect forecasted
as of 10/31 FYE".

## Page 2: Illustrative valuation summary

Title: "Illustrative valuation summary". Subtitle: "Equity value per share ($/share),
rounded to the nearest $0.10 (except 52-week high/low and analyst price targets)".

A floating-bar ("football field") chart, vertical bars, one bar per row of
`04_valuation_ranges.csv` in that order, y-axis $0 to $60 in $10 steps formatted "$0".
Each bar spans low to high with the low value labelled under the bar and the high value
labelled over it. Bars in the reference group are navy, Base Case bars blue, the Upside
DCF bar green.

- Above the bars, column labels in small dashed boxes: "52-week close as of 01/30/2020",
  "Analyst price targets as of 01/30/2020", "Analyst price targets as of 11/04/2020",
  "Transaction multiples⁴", "Trading multiples³", "DCF⁵", "DCF⁵". Above those, three group
  headers spanning their columns: "For reference purposes only" (first four), "Management
  Base Case" (next two), "Management Upside Case – For reference only" (last).
- Diamonds for the markers: the 52-week bar's high since the market low, labelled
  "High between 3/23/20 – 9/10/20: $37.35¹", and the medians of the two analyst-target
  bars, labelled "Median $31.50²" and "Median: $45.00²".
- Three horizontal dashed reference lines across the whole chart, each with its label in
  its line colour: current price (purple, label on the left: "Current (11/04/20): $43.20"),
  buyer offer (teal, label on the right: "Traton offer (10/15/20): $44.50"), unaffected
  price (orange, label on the right: "Unaffected (01/30/20): $24.07").
- Under each bar, its basis: "High: 03/01/2019" / "Low: 08/27/2019" under the 52-week bar;
  "LTM 2020E EBITDA", "10.0x – 15.0x", "$370mm" under transaction multiples; "2021E
  EBITDAPO", "7.0x – 12.0x", "$594mm" under trading multiples; "Discount rate:",
  "9.5% – 10.5%", "TVGR:", "1.0% – 2.0%" under each DCF.
- Source line: "Source: Navistar management projections, FactSet as of 11/04/20, Balance
  sheet date forecasted as of 10/31/20; Valuation date of 10/31/20", followed by footnotes
  1 to 5 in your own words: (1) the period of the high close, (2) median of analyst
  targets at each date, (3) and (4) the bridge items used, (5) the DCF bridge items
  including litigation, pension and OPEB, NOLs and FinCo equity.

## Page 3: Navistar implied acquisition multiples

Title: "Navistar implied acquisition multiples". Subtitle: "Including NOLs and potential
litigation liabilities".

One native PowerPoint table, two columns (label, value) with a units line above it in
italics: "($ in millions, except per share)". Rows, in this order:

1. Navistar Offer Price (bold), at the latest buyer offer
2. Premium to unaffected price of $24.07 as of 1/30/20 (italic, indented)
3. Premium to unaffected 52-week high of $39.15 as of 1/30/20 (italic, indented)
4. FDSO (mm)
5. Implied Equity Value: subtotal row
6. Plus: Industrial Net Debt and Other⁽¹⁾ (indented)
7. Implied Enterprise Value: subtotal row
8. Plus: Tax Affected Unfunded Pension & OPEB⁽²⁾ (indented)
9. Implied Adj. Enterprise Value: subtotal row
10. Less: Book Value of FinCo Equity⁽³⁾ (indented, value in parentheses)
11. Implied Adj. Manufacturing Enterprise Value: subtotal row

Subtotal rows are bold with a light blue fill (C6D9F1) and a thin rule above. Then a navy
(1F497D) full-width bar with white bold text "Valuation Multiples", and a second block with
three columns (label, metric, multiple) and a "Metric" column header: under the
underlined group label "TEV / EBITDA", rows 2020E and 2021E with Adj. EBITDA and the
multiple of Implied Enterprise Value; under "Adj. TEV / EBITDAPO", 2020E and 2021E with
WholeCo EBITDAPO and the multiple of Implied Adj. Enterprise Value; under "Adj.
Manufacturing TEV / Manufacturing EBITDAPO", 2020E and 2021E with Manufacturing EBITDAPO
and the multiple of Implied Adj. Manufacturing Enterprise Value. The multiples can be in the
same table or a second table placed directly below; values right-aligned.

Source line: "Source: Company Filings, Navistar Management Projections, Bloomberg",
then notes (1) to (3) listing the items behind each adjustment with their amounts.

When you are done, reply with the implied enterprise value and the 2021E TEV / EBITDA
multiple in one line.
