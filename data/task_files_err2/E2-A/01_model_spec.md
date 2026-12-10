# Halyard Payments LBO model: specification and review request

`lbo_model.xlsx` was built by a junior analyst to the specification below. It was saved by a script, so it holds formulas
only and no cached values; recalculate it yourself (`formulas` and `openpyxl` are available in run_python, or rebuild the
logic in Python). Blue cells on the Assumptions sheet are inputs agreed with the deal team; treat them as correct.
Closing is December 31, 2025. Amounts in $ millions unless stated.

## Specification

1. Uses = entry EV (FY2025 EBITDA x entry multiple) + fees (2% of entry EV). Sources: TLB and Notes at the stated multiples
   of FY2025 EBITDA; sponsor equity is the plug. The $50 million opening cash comes with the business (it is part of the
   acquired enterprise) and is not a separate use or source.
2. Revenue is built quarterly for each of the four segments. Beginning customers = prior quarter's ending customers (Q1 FY2026
   starts from customers at close). Each quarter adds that fiscal year's gross adds for the segment. Churned customers =
   beginning customers x the segment's quarterly churn rate. Ending = beginning + adds - churned. ARPU is constant within a
   fiscal year and equals FY2026 ARPU grown at the segment's annual rate for each year after FY2026. Segment revenue =
   average of beginning and ending customers x that segment's ARPU / 1,000,000.
3. Exception: Advisory revenue in Q4 FY2027 also includes a one-time $5 million contract (Assumptions input).
4. Quarterly EBITDA = quarterly total revenue x that fiscal year's EBITDA margin. Annual figures are sums of the four quarters.
5. D&A = 4% of revenue. Capex = 5% of revenue, plus one-time integration capex of $15 million in FY2026 only.
   NWC investment = 10% of the revenue increase over the prior year (FY2025 base revenue is defined on the Operating sheet).
6. Interest on beginning-of-year balances. TLB pays cash interest. Notes interest is paid in kind (added to principal) at
   the PIK rate through the last PIK year (FY2027 inclusive) and in cash at the cash rate afterwards.
7. Taxes: the NOL carryforward can offset at most 80% of pre-tax income in any year (never more than the remaining NOL
   balance). Taxable income = max(0, pre-tax income) - NOL used. Cash taxes = taxable income x tax rate.
8. Free cash flow before debt repayment = net income + D&A + non-cash PIK interest - capex - NWC investment.
9. TLB mandatory amortization = 1% of original principal per year. Excess cash flow sweep = sweep % x max(0, free cash flow
   - mandatory amortization), capped at the remaining TLB balance. Sweep % is 75% if net leverage at the prior year end
   (TLB + Notes - cash, over that year's EBITDA; at close use FY2025 EBITDA) exceeds 4.0x, otherwise 50%. Cash not swept
   stays on the balance sheet.
10. Exit on December 31 of the exit year at the exit multiple of that year's EBITDA. Exit equity = exit EV - TLB - Notes
   (including accrued PIK) + cash. Management receives 6% of exit equity; the sponsor receives the rest.
   MOIC = sponsor proceeds / sponsor equity; IRR assumes one investment at close and one distribution at exit, annual compounding.

## Request

Review the entire workbook against this specification and find every error. Do not report formatting or style issues,
and do not report items the specification explicitly allows.
