# Board presentation: three pages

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
