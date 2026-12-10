# Supporting valuation materials: three pages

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
