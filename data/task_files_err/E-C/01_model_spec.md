# Halyard Payments LBO model: specification and review request

The workbook `lbo_model.xlsx` was built by a junior analyst to the specification below. It was saved by a script, so it
contains formulas only and no cached values; recalculate it yourself (the `formulas` and `openpyxl` packages are available
in run_python, or rebuild the logic in Python). Blue cells on the Assumptions sheet are inputs agreed with the deal team
and are correct unless they break a rule below.

## Specification (all amounts in $ millions; closing on December 31, 2025)

1. Entry enterprise value = FY2025 EBITDA x entry multiple. Transaction fees = 2% of entry enterprise value. Uses = EV + fees.
2. Sources: Term Loan B and Senior Notes at the stated multiples of FY2025 EBITDA; sponsor equity is the plug.
3. Segment revenue grows each year at that segment's growth rate on the Assumptions sheet. Quarterly revenue = annual
   segment revenue x the quarter's seasonality share; the four shares must sum to 100%. Annual total revenue is the sum of
   the four quarters. Quarterly EBITDA = quarterly total revenue x that fiscal year's EBITDA margin; annual EBITDA is the
   sum of the four quarters.
4. D&A and capex are percentages of revenue. Investment in net working capital = 10% of the increase in revenue over the
   prior year (a cash outflow when revenue grows).
5. Interest expense is charged on beginning-of-year balances: TLB at the TLB rate, Notes at the Notes rate.
   Cash taxes = max(0, pre-tax income x tax rate). Free cash flow before debt repayment = net income + D&A - capex -
   investment in net working capital.
6. TLB mandatory amortization each year = 1% of the original TLB principal (capped at the outstanding balance). All cash
   above the minimum cash balance sweeps to the TLB each year (after mandatory amortization). Notes are bullet.
7. Exit on December 31 of the exit year at the exit multiple of that year's EBITDA. Exit equity = exit EV - TLB - Notes
   + cash. MOIC = exit equity / sponsor equity. IRR assumes one investment at closing and one distribution at exit,
   annual compounding over the holding period in years.

## Request

Review the whole workbook against this specification and find every error. Do not report formatting or style issues.
