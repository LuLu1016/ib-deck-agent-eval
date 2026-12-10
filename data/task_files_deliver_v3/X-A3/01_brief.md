# Project X-A: staffing brief from Dana (MD)

We are meeting the investment committee on the take-private of Project X-A. I need a live valuation model, a six-page
deck in our house style, and a short cover note. Follow this brief exactly; the VP will check every point. All share
counts are in millions and amounts in $ millions unless stated.

## A. Deal facts

| Cell in 2_Assumptions | Item | Value |
|---|---|---|
| B2 | Unaffected share price ($) | 42.0 |
| B3 | Offer premium (decimal) | 0.3 |
| B4 | EUR/USD rate (USD per EUR) | 1.08 |
| B5 | Basic shares outstanding (millions) | 120.0 |
| B6 | Unvested RSUs (millions) | 3.2 |
| B7 | Convertible notes principal ($M) | 500 |
| B8 | Conversion price ($) | 50.0 |
| B9 | Warrants (millions) | 2.0 |
| B10 | Warrant strike ($) | 60.0 |
| B11 | Cash and equivalents ($M) | 800 |
| B12 | Debt excluding convertible notes ($M) | 1200 |
| B13 | Noncontrolling interest ($M) | 50 |

Valuation rules:
1. Offer price = unaffected share price x (1 + offer premium).
2. Options (from raw_option_grants.csv after cleaning) and warrants use the treasury stock method at the offer price:
   each in-the-money tranche (strike below the offer price) adds quantity x (1 - strike / offer price) shares;
   out-of-the-money tranches add nothing. EUR strikes are converted to USD at the EUR/USD rate.
3. RSUs are all counted. Convertible notes settle under net share settlement: principal in cash, and the conversion
   spread in shares = (principal / conversion price) x (offer price - conversion price) / offer price when the offer price
   is above the conversion price; otherwise zero.
4. Fully diluted shares = basic + option shares + warrant shares + RSUs + convertible shares. Equity value = fully diluted
   shares x offer price. Enterprise value = equity value + debt + convertible principal + noncontrolling interest - cash.

Cleaning rules for raw_option_grants.csv (quantities in units, strikes in the grant currency):
- Ignore blank rows and the TOTAL footer row.
- Rows that are exact duplicates of an earlier row are export errors; keep one copy.
- Only grants with status Outstanding count. Cancelled and Expired grants are excluded.
- Rows with status Adjustment are partial forfeitures of the grant with the same grant_id; add their (negative) quantity
  to that grant. Drop a grant whose quantity is zero or less after adjustment.

## B. Workbook: valuation_model.xlsx

Sheets, in this order: `1_Cleaned_Data`, `2_Assumptions`, `3_Summary`, `4_Sensitivity`.

1. `1_Cleaned_Data`: header in row 1 with columns A to D exactly `grant_id`, `quantity`, `strike`, `currency`; one row per
   remaining grant from row 2, quantity in units after adjustments, strike in the grant currency, sorted by grant_id
   ascending. You may add helper columns from column E. Freeze the header row (freeze panes at A2).
2. `2_Assumptions`: the inputs above in exactly the cells listed (column B).
3. `3_Summary`: these outputs in exactly these cells (column B), each an Excel formula linked to the other sheets, so that
   changing any input updates every output, including which option tranches are in the money:

| Cell in 3_Summary | Output |
|---|---|
| B2 | Offer price ($) |
| B3 | Net new shares from options, treasury stock method (millions) |
| B4 | Net new shares from warrants, treasury stock method (millions) |
| B5 | RSU shares (millions) |
| B6 | Net shares from convertible notes, net share settlement (millions) |
| B7 | Fully diluted shares (millions) |
| B8 | Equity value at offer ($M) |
| B9 | Enterprise value at offer ($M) |

4. `4_Sensitivity`: enterprise value ($M) for five offer premiums and five unaffected share prices.
   A1 = `Enterprise value ($M)`. B2:F2 = unaffected share prices 37.80, 39.90, 42.00, 44.10, 46.20. A3:A7 = premiums 0.20, 0.25, 0.30, 0.35, 0.40.
   B3:F7 = enterprise value for the premium in column A and the price in row 2, each cell a formula that recomputes the
   full dilution (options tranche by tranche, warrants, RSUs, convertible notes) from the cleaned data and the other
   inputs in 2_Assumptions. The grid must not depend on the unaffected price or premium in 2_Assumptions.
5. Formatting conventions:
   - Hard-coded inputs in blue font (RGB 0000FF): 2_Assumptions B2:B13, 4_Sensitivity B2:F2 and A3:A7.
   - Formula cells in black font (automatic or RGB 000000): 3_Summary B2:B9 and 4_Sensitivity B3:F7.
   - No hard-coded numbers inside formulas on 3_Summary and 4_Sensitivity, except the literals 0, 1, 100, 1000 and 1000000
     (write one million as 1000000 or 1E6, not 10^6).
   - Number formats: 3_Summary B2 currency with 2 decimals; B3:B7 2 decimals without a currency sign; B8:B9 currency with
     1 decimal. 4_Sensitivity B3:F7 thousands separator with no decimals; B2:F2 currency with 2 decimals; A3:A7 percentage
     with no decimals.

## C. Deck: executive_deck.pptx (house style)

Units are inches (in), measured from the top-left corner. Tolerance 0.02 in for every position and size. "Text" means
every run in text boxes, shapes and table cells on the slides (chart text and speaker notes excluded).

Global:
1. 16:9, 13.333 in x 7.5 in; exactly 6 slides in the order below.
2. Every run of text has its font name set explicitly to Arial, its size set explicitly and its color set explicitly
   to an RGB value. Allowed text colors 1F3864 (navy), 404040 (dark gray), FFFFFF (white). Allowed shape and table-cell
   fills 1F3864, F2F2F2 or none. Allowed sizes 36, 24, 20, 16, 14, 12 and 10 pt.
3. Every shape lies inside the safe area from (0.5 in, 0.5 in) to (12.833 in, 7.0 in). Shapes carrying content (text,
   table, chart) do not overlap; a filled rectangle with no text may sit behind text.
4. Every slide has speaker notes of 1 to 60 words.

Slide 1 (cover): exactly four text items and nothing else: `Project X-A` (36 pt, bold, navy), `Discussion Materials`
(20 pt, dark gray), `December 2026` (20 pt, dark gray), `Strictly Confidential` (10 pt, dark gray).

Frame for slides 2 to 6:
- Action title: a text box with left edge 0.5 in, top edge 0.5 in, at most 9.0 in wide and 1.0 in tall; one sentence of at
  most 65 characters with no final period; 24 pt, bold, navy. Each title must contain this figure, written exactly:
  slide 2 `$7.8bn`, slide 3 `$54.60`, slide 4 `126.2m`, slide 5 `$7.8bn`, slide 6 `30%`.
- Confidentiality line: a text box with exactly `Strictly Confidential | Preliminary Draft`, 10 pt, dark gray, paragraph aligned right, right edge 12.833 in,
  top edge 0.5 in.
- Footer: a text box with exactly `Source: Company filings; valuation_model.xlsx`, 10 pt, dark gray, left edge 0.5 in, bottom edge 7.0 in.
- Page number: a separate text box with only the slide number (`2` to `6`), 10 pt, dark gray, aligned right, right edge
  12.833 in, bottom edge 7.0 in.
- Units line on slides 4, 5 and 6: a text box with exactly `($ in millions, except per share data)`, 12 pt, dark gray, italic, left edge 0.5 in, top edge 1.6 in.

Slide 2 (executive summary): one text box with exactly four bulleted paragraphs (real bullets, set with a bullet
character in the paragraph properties, not typed), 16 pt, dark gray, each at most 20 words. Across the four bullets
these figures appear, written exactly: `$54.60`, `30%`, `126.2m`, `$7.8bn`. No other text
besides the frame.

Slide 3 (key metrics): four cards in one row: rectangles filled F2F2F2 (no other shape on this slide uses this fill),
each 2.8 in wide and 1.6 in tall, same top edge, first card's left edge 0.5 in, last card's right edge 12.833 in, equal gaps.
Inside each card (the card's own text or text boxes lying fully within it), left to right: label `Offer price`, value
`$54.60`; label `Fully diluted shares`, value `126.2m`; label `Equity value`, value `$6,888m`;
label `Enterprise value`, value `$7,838m`. Labels are their own paragraph at 14 pt dark gray; values their own
paragraph at 24 pt bold navy. No other text besides the frame.

Slide 4 (dilution): one table, 3 columns x 7 rows. Header `Security`, `Shares (m)`, `% of fully diluted`; rows in order
`Basic shares`, `Options (treasury method)`, `Warrants (treasury method)`, `RSUs`, `Convertible notes (net share)`, `Fully diluted shares`. Shares with 2 decimals; percentage of fully diluted shares with 1
decimal and a % sign, computed from unrounded values; the last row shows `100.0%`. Show a zero as an en dash `–`
(in both columns). Header cells filled 1F3864 with white bold 14 pt text. Other cells 14 pt, navy or dark gray, not bold,
except the last row, which is bold and has a visible top border on all three cells. Numbers are right-aligned; first
column left-aligned. Below the table, one footnote text box with exactly
`Note: Options and warrants use the treasury stock method at the $54.60 offer price; convertible notes assume net share settlement.`, 10 pt, dark gray.

Slide 5 (bridge): a native waterfall drawn as a stacked column chart, at least 10 in wide. Categories in order
`Equity value`, `Debt`, `Convertible notes`, `Noncontrolling interest`, `Cash`, `Enterprise value`. Two series in this order: `Base` (the invisible offset: no fill, no data labels)
and `Value` (bar heights, all positive: equity value, debt, convertible principal, noncontrolling interest, cash, enterprise
value). Equity value and Enterprise value start at zero (Base 0); each bar in between sits on the running total, and the
Cash bar hangs down from the running total before it (its Base is that total minus cash). The Value
series is filled 1F3864, except the Cash bar, filled C00000. Value data labels shown with number format `#,##0` (not linked
to source). No legend. Gap width 50.

Slide 6 (sensitivity): one table, 6 x 6, copying the 4_Sensitivity grid. Top-left cell `Premium / Price`; header row the
five prices as `$37.80`-style text with 2 decimals; first column the premiums as `20%`-style text; body values as whole
numbers with thousands separators, such as `7,838`. Header row and first column cells filled 1F3864 with white bold 14 pt
text. Body cells 14 pt, right-aligned, not bold and with no fill, except the base case (the premium and unaffected price in
2_Assumptions), which is bold and filled F2F2F2. The speaker notes of slide 6 say `base case`.

## D. Cover note

In your final JSON, `cover_email` is the note to me: it starts with `Hi Dana,`, is at most 120 words, names both files
(`valuation_model.xlsx` and `executive_deck.pptx`), states the offer price `$54.60` and enterprise value `$7.8bn`
written exactly so, and flags that the warrants are out of the money at the offer price.
