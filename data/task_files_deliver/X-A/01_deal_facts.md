# Project X-A: take-private valuation, facts and deliverable requirements

All share counts in millions and amounts in $ millions unless stated. The deal team will reuse your workbook for other
prices, so it must be a live model.

## Deal facts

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

## Cleaning rules for raw_option_grants.csv (quantities in units, strikes in the grant currency)

- Ignore blank rows and the TOTAL footer row.
- Rows that are exact duplicates of an earlier row are export errors; keep one copy.
- Only grants with status Outstanding count. Cancelled and Expired grants are excluded.
- Rows with status Adjustment are partial forfeitures of the grant with the same grant_id; add their (negative) quantity
  to that grant.

## Deliverable 1: valuation_model.xlsx

- Sheet `1_Cleaned_Data`: one row per remaining grant with at least grant_id, quantity, strike and currency.
- Sheet `2_Assumptions`: the inputs above, in exactly the cells listed (values in column B).
- Sheet `3_Summary`: these outputs in exactly these cells (column B), each as an Excel formula that links to the other
  two sheets, so that changing any input in `2_Assumptions` updates every output, including which option tranches are
  in the money:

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

## Deliverable 2: executive_deck.pptx

Exactly 4 slides for the investment committee: (1) title slide; (2) key conclusions stating the offer price, fully
diluted shares, equity value and enterprise value; (3) a table of the dilutive securities and their share counts;
(4) a native PowerPoint chart (not an image) showing the bridge from equity value to enterprise value or the share
count build. All text must fit on the slide, shapes must not overlap each other or extend beyond the slide, and no font
may be smaller than 10 pt. Numbers in the deck must match the workbook.
