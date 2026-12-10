# DCF assumptions (Street Case)

| Item | Value |
|---|---|
| Valuation date | 6/30/2011 |
| Projection | 2H 2011E to 2015E unlevered FCF, stock based compensation treated as a cash expense |
| Discounting | each year's FCF at the period in `08_dcf_street_case.csv` (mid-period) |
| Terminal value | exit multiple x 2016E EBITDA of $416.35MM, discounted 4.5 years |
| Exit multiples | 8.0x, 9.0x, 10.0x |
| Discount rates, main table | 8.5%, 9.0%, 9.5% |
| Discount rates, sensitivity table | 8% to 14% in 1% steps |
| Net debt | $864.7MM at 6/30/2011 (show as 865) |
| Per share | treasury stock method at each implied price (see `05_capitalization.csv`) |
| 2011E and 2012E EBITDA for implied multiples | $303MM and $329MM |
| Terminal-year FCF for implied growth | $191MM (CapEx = D&A in the terminal year) |
| Implied perpetuity growth | g = (TV x WACC - terminal FCF) / (TV + terminal FCF), TV undiscounted |
| Earth share price | $14.88 as of May 23, 2011 |
