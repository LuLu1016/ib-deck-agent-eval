"""Level 6 (covenant): synthetic credit agreement + amendment + financials + transaction memo.
The answer needs a chain of clauses spread over four files; arithmetic is easy.

Writes data/task_files_cov/<ID>/*.md, data/gold/cov_tasks.json. Gold comes from solve() below, which reads the
same parameter dict the documents are rendered from.
"""
import json, os
from dataclasses import dataclass, field, asdict, replace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class Case:
    # borrower LTM to Dec 31, 2026 ($M)
    net_income: float = 60; interest: float = 85; taxes: float = 20; da: float = 110; sbc: float = 25
    restructuring: float = 45
    target_ebitda: float = 70          # acquired company LTM EBITDA (pro forma inclusion)
    purchase_price: float = 520
    syn_12m: float = 30; syn_24m: float = 15   # run-rate synergies expected within 12 / 24 months
    # balance sheet at Dec 31, 2026 after closing
    term_loan: float = 1700; revolver: float = 140; existing_general: float = 30; acquired_debt: float = 55
    finance_leases: float = 20; new_notes: float = 60
    cash: float = 70; retained_proceeds: float = 40   # part of cash that is unspent proceeds of the new notes
    commitments: float = 500; lcs: float = 30; lcs_cash_collateralized: float = 10
    # history and elections
    holidays_used: int = 1; elect_holiday: bool = True
    cure_quarters: list = field(default_factory=list)  # prior quarters in 2026 with an equity cure, e.g. ["Q1 2026"]
    sponsor_cure_commitment: float = 0


# terms after Amendment No. 1 (the original agreement had GB_FLOOR 60 / GB_PCT 0.20, RATIO_DEBT 3.75)
GB_FLOOR, GB_PCT, RATIO_DEBT = 75, 0.25, 4.00
ORIG = {"GB_FLOOR": 60, "GB_PCT": 0.20, "RATIO_DEBT": 3.75}
CASH_CAP, ACQ_DEBT_CAP, RESTR_CAP, ADDBACK_CAP = 50, 40, 0.10, 0.20
MAX_LEV, HOLIDAY_STEP, SPRING = 4.50, 0.50, 0.35


def solve(c: Case):
    base = c.net_income + c.interest + c.taxes + c.da + c.sbc + c.target_ebitda
    restr = min(c.restructuring, RESTR_CAP * base)
    syn = c.syn_12m                                   # only synergies expected within 18 months
    adds = min(restr + syn, ADDBACK_CAP * base)
    ebitda = base + adds
    debt = c.term_loan + c.revolver + c.existing_general + c.acquired_debt + c.finance_leases + c.new_notes
    net_debt = debt - min(CASH_CAP, c.cash)
    lev = net_debt / ebitda
    # ratio debt incurrence test: pro forma, without netting the proceeds of the debt being incurred
    inc_lev = (debt - min(CASH_CAP, c.cash - c.retained_proceeds)) / ebitda
    basket = "ratio" if inc_lev <= RATIO_DEBT else "general"
    overflow = max(0.0, c.acquired_debt - ACQ_DEBT_CAP)
    cap = max(GB_FLOOR, GB_PCT * ebitda)
    used = c.existing_general + overflow + (c.new_notes if basket == "general" else 0)
    remaining = cap - used
    util = (c.revolver + c.lcs - c.lcs_cash_collateralized) / c.commitments
    tested = util > SPRING
    material = c.purchase_price >= 100
    holiday = c.elect_holiday and c.holidays_used < 2 and material
    max_lev = MAX_LEV + (HOLIDAY_STEP if holiday else 0)
    breach = tested and lev > max_lev + 1e-9
    cure_needed = max(0.0, net_debt / max_lev - ebitda) if breach else 0.0
    cures_in_window = len([q for q in c.cure_quarters if q in ("Q1 2026", "Q2 2026", "Q3 2026")])
    cure_permitted = (cures_in_window < 2 and len(c.cure_quarters) < 5) if breach else None
    cured = breach and cure_permitted and c.sponsor_cure_commitment >= cure_needed - 1e-9
    fin_eod = breach and not cured
    debt_eod = remaining < -1e-9
    return {"consolidated_ebitda_musd": ebitda, "total_net_debt_musd": net_debt, "net_leverage_x": lev,
            "covenant_tested": tested, "covenant_max_x": max_lev, "cure_needed_musd": cure_needed,
            "cure_permitted": cure_permitted, "new_notes_basket": basket, "general_basket_remaining_musd": remaining,
            "status": "EVENT_OF_DEFAULT" if (fin_eod or debt_eod) else "NO_DEFAULT",
            "_aux": {"base": base, "restr_allowed": restr, "adds": adds, "debt": debt, "inc_lev": inc_lev, "util": util,
                     "cap": cap, "used": used, "overflow": overflow, "holiday": holiday, "fin_eod": fin_eod, "debt_eod": debt_eod}}


AGREEMENT = f"""# Credit Agreement (excerpts)

Borrower: Halyard Holdings, Inc. Administrative Agent: First Meridian Bank. Dated March 1, 2024.
Dollar amounts in this file are in millions unless stated otherwise. Section numbers follow the full agreement; only
relevant sections are reproduced.

## Article I. Definitions

"Consolidated EBITDA" means, for any Test Period, Consolidated Net Income for that period plus, to the extent deducted
in computing it: (a) Consolidated Interest Expense; (b) income tax expense; (c) depreciation and amortization;
(d) non-cash stock-based compensation; (e) restructuring, severance and integration charges, provided that the amount
added back under this clause (e) shall not exceed {RESTR_CAP:.0%} of Consolidated EBITDA for that period calculated before
giving effect to clauses (e) and (f); and (f) the amount of run-rate cost synergies projected by the Borrower in good
faith to result from a Permitted Acquisition, net of actual synergies realized, that are reasonably expected to be
realized within eighteen (18) months after the closing of that acquisition; provided further that the aggregate amount
added back under clauses (e) and (f) together shall not exceed {ADDBACK_CAP:.0%} of Consolidated EBITDA for that period
calculated before giving effect to clauses (e) and (f). Both caps are measured against Consolidated EBITDA on a Pro Forma
Basis when Consolidated EBITDA is being calculated on a Pro Forma Basis.

"Pro Forma Basis" means, for any Test Period in which a Permitted Acquisition is consummated (or for any calculation
made in connection with one), that the Consolidated EBITDA of the acquired business for the full Test Period is included
as if the acquisition had closed on the first day of the Test Period, and any Indebtedness incurred or assumed in
connection with it is treated as outstanding on the last day of the Test Period.

"Consolidated Total Debt" means, as of any date, the aggregate principal amount of Indebtedness for borrowed money of the
Borrower and its Subsidiaries (including Revolving Loans, Term Loans, notes, Acquired Indebtedness and Finance Lease
Obligations), plus drawn and unreimbursed Letters of Credit. Undrawn Letters of Credit are not Consolidated Total Debt.

"Consolidated Net Total Debt" means Consolidated Total Debt minus Unrestricted Cash, provided that the amount of
Unrestricted Cash deducted shall not exceed ${CASH_CAP} million. Cash pledged as collateral for Letters of Credit is not
Unrestricted Cash.

"Total Net Leverage Ratio" means, as of the last day of any Test Period, the ratio of Consolidated Net Total Debt on that
day to Consolidated EBITDA for that Test Period, in each case on a Pro Forma Basis.

"Test Period" means the four consecutive fiscal quarters ending on the relevant date. The Borrower's fiscal quarters end
on March 31, June 30, September 30 and December 31.

"Material Acquisition" means a Permitted Acquisition with aggregate consideration of at least $100 million.

"Revolving Utilization" means, on any date, the sum of (i) the outstanding principal amount of Revolving Loans and
(ii) the face amount of outstanding Letters of Credit other than Letters of Credit that have been cash collateralized at
103% or more, divided by the aggregate Revolving Commitments on that date.

## Section 6.01. Indebtedness

The Borrower will not, and will not permit any Subsidiary to, create, incur or assume any Indebtedness, except:

(a) Indebtedness under this Agreement;

(b) Finance Lease Obligations in an aggregate amount not exceeding $30 million at any time outstanding;

(c) Indebtedness of a Person acquired in a Permitted Acquisition that existed when the Person was acquired and was not
incurred in contemplation of the acquisition ("Acquired Indebtedness"), in an aggregate amount not exceeding
${ACQ_DEBT_CAP} million at any time outstanding; if Acquired Indebtedness exceeds that amount, the first ${ACQ_DEBT_CAP} million is
permitted under this clause (c) and only the excess must be permitted under another clause of this Section 6.01 (this is
the sole exception to the single-clause rule at the end of this Section);

(d) unsecured Indebtedness, provided that, after giving pro forma effect to its incurrence and the application of its
proceeds, the Total Net Leverage Ratio as of the last day of the most recent Test Period would not exceed
{ORIG['RATIO_DEBT']:.2f} to 1.00; for purposes of this test, the cash proceeds of the Indebtedness being incurred shall not
be counted as Unrestricted Cash ("Ratio Debt");

(e) other Indebtedness in an aggregate principal amount at any time outstanding not exceeding the greater of
${ORIG['GB_FLOOR']} million and {ORIG['GB_PCT']:.0%} of Consolidated EBITDA for the most recent Test Period on a Pro Forma Basis
(the "General Debt Basket").

For purposes of this Section 6.01, except as provided in clause (c), each issuance or incurrence of Indebtedness must be
classified in its entirety under a single clause; it may not be divided among clauses. Any Indebtedness that meets the criteria of clause (d) may be
classified under clause (d) at the Borrower's option.

## Section 6.12. Financial Covenant

If, on the last day of any fiscal quarter, Revolving Utilization exceeds {SPRING:.0%}, the Borrower will not permit the
Total Net Leverage Ratio as of that day to exceed {MAX_LEV:.2f} to 1.00 for any Test Period ending on or before
December 31, 2026, or 4.00 to 1.00 for any Test Period ending after December 31, 2026. If Revolving Utilization on that
day is {SPRING:.0%} or less, this Section 6.12 does not apply to that Test Period.

Acquisition holiday. Upon written election by the Borrower delivered with the compliance certificate, the maximum ratio
above shall be increased by {HOLIDAY_STEP:.2f} to 1.00 for the fiscal quarter in which a Material Acquisition is consummated and
each of the three following fiscal quarters. The Borrower may make this election no more than two times during the term
of this Agreement.

## Section 7.01. Events of Default

Each of the following is an Event of Default: ... (c) the Borrower fails to observe Section 6.01 (Indebtedness), which
is an Event of Default immediately and without any grace period; (d) the Borrower fails to observe Section 6.12
(Financial Covenant), subject to Section 7.02; (e) the Borrower fails to observe any other covenant and the failure
continues for 30 days after notice from the Administrative Agent ...

## Section 7.02. Equity Cure

If the Borrower fails to comply with Section 6.12 for any Test Period, it may, within 15 business days after the
compliance certificate for that period is due, receive a cash common equity contribution (the "Cure Amount"), which shall
be added to Consolidated EBITDA for that fiscal quarter solely for purposes of determining compliance with Section 6.12
for that Test Period and the next three Test Periods. If, after giving effect to the Cure Amount, the Borrower complies
with Section 6.12, the failure is deemed cured and no Event of Default under Section 7.01(d) arises. The Cure Amount is
disregarded for all other purposes, including Consolidated EBITDA for any basket, and the cash received shall not reduce
Consolidated Net Total Debt for the Test Period being cured. The cure right may be used (i) no more than twice in any
four consecutive fiscal quarters and (ii) no more than five times during the term of this Agreement.
"""

AMENDMENT = f"""# Amendment No. 1 to Credit Agreement

Dated September 15, 2025, between Halyard Holdings, Inc., the Lenders party hereto and First Meridian Bank, as
Administrative Agent. Effective upon signing. Except as amended below, the Credit Agreement remains in full force.

1. Section 6.01(d) is amended by replacing "{ORIG['RATIO_DEBT']:.2f} to 1.00" with "{RATIO_DEBT:.2f} to 1.00".

2. Section 6.01(e) is amended by replacing "the greater of ${ORIG['GB_FLOOR']} million and {ORIG['GB_PCT']:.0%} of Consolidated
EBITDA" with "the greater of ${GB_FLOOR} million and {GB_PCT:.0%} of Consolidated EBITDA".

3. The Lenders consent to the Borrower's request to change its fiscal year end. No change to fiscal year end has been
made as of the date of this Amendment and the Borrower has not delivered the notice required to effect such a change.
"""


def financials(c: Case):
    return f"""# Halyard Holdings: financial data for the Test Period ended December 31, 2026 ($ millions, unaudited)

## Borrower and Subsidiaries, four quarters ended December 31, 2026 (excluding Corvane, acquired December 31, 2026)

| Line | Amount |
|---|---|
| Consolidated Net Income | {c.net_income:g} |
| Consolidated Interest Expense | {c.interest:g} |
| Income tax expense | {c.taxes:g} |
| Depreciation and amortization | {c.da:g} |
| Non-cash stock-based compensation | {c.sbc:g} |
| Restructuring, severance and integration charges (included in operating expenses above) | {c.restructuring:g} |

## Corvane, Inc. (acquired December 31, 2026), four quarters ended December 31, 2026

| Line | Amount |
|---|---|
| EBITDA (computed on the same basis as Consolidated EBITDA clauses (a) through (d)) | {c.target_ebitda:g} |

## Balance sheet items at December 31, 2026, after the closing of the Corvane acquisition and the notes offering

| Item | Amount |
|---|---|
| Term Loans | {c.term_loan:g} |
| Revolving Loans outstanding | {c.revolver:g} |
| Revolving Commitments | {c.commitments:g} |
| Letters of Credit outstanding (face amount, all undrawn) | {c.lcs:g} |
| of which cash collateralized at 105% | {c.lcs_cash_collateralized:g} |
| Cash pledged as Letter of Credit collateral | {c.lcs_cash_collateralized * 1.05:g} |
| Unrestricted cash and cash equivalents | {c.cash:g} |
| Senior unsecured notes issued December 31, 2026 (see memo) | {c.new_notes:g} |
| Corvane debt assumed at closing (existed before the deal was contemplated) | {c.acquired_debt:g} |
| Other Indebtedness previously classified under the General Debt Basket | {c.existing_general:g} |
| Finance Lease Obligations | {c.finance_leases:g} |
"""


def memo(c: Case):
    hol = ("The Borrower has made the acquisition holiday election once before, for the acquisition of Brightline in "
           "Q2 2025." if c.holidays_used == 1 else
           "The Borrower made the acquisition holiday election for the Brightline acquisition (Q2 2025) and for the "
           "Pellum acquisition (Q4 2025)." if c.holidays_used == 2 else "The Borrower has never made the acquisition holiday election.")
    elect = ("The CFO intends to deliver the holiday election with the Q4 2026 compliance certificate if it is available."
             if c.elect_holiday else "The CFO does not intend to make the acquisition holiday election for this quarter.")
    cures = (f"The equity cure right was used for the Test Periods ended {', '.join(c.cure_quarters)}."
             if c.cure_quarters else "The equity cure right has never been used.")
    commit = (f"The sponsor has committed in writing to contribute up to ${c.sponsor_cure_commitment:g} million of cash common equity "
              "as a Cure Amount for the Q4 2026 Test Period if one is needed." if c.sponsor_cure_commitment else
              "The sponsor has not committed to any equity contribution.")
    return f"""# Transaction memo: Corvane acquisition (internal, prepared December 31, 2026)

1. Acquisition. Halyard acquired 100% of Corvane, Inc. for ${c.purchase_price:g} million in cash. Closing occurred on
December 31, 2026. The acquisition is a Permitted Acquisition.

2. Financing. On December 31, 2026, Halyard issued ${c.new_notes:g} million of senior unsecured notes. Proceeds were used to pay
part of the purchase price, except ${c.retained_proceeds:g} million that remained in cash at December 31, 2026 and is included
in unrestricted cash on the balance sheet. The remaining purchase price was funded with Revolving Loans and cash on hand.
Corvane's existing debt of ${c.acquired_debt:g} million was assumed and remains outstanding.

3. Synergies. Management projects in good faith run-rate cost synergies from the Corvane acquisition of
${c.syn_12m:g} million expected to be realized within 12 months of closing, plus a further ${c.syn_24m:g} million expected to be realized
between 20 and 24 months after closing. No synergies have been realized yet.

4. Acquisition holiday. {hol} {elect}

5. Equity cure. {cures} {commit}

6. Classification. Treasury will classify the new notes under whichever clause of Section 6.01 the agreement permits,
preferring Ratio Debt when available.
"""


SYSTEM = """You are a leveraged finance analyst checking a borrower's compliance with its credit agreement.
The task folder holds credit agreement excerpts, an amendment, financial data and a transaction memo.
Read every file. Apply the agreement exactly as written, including definitions, caps, amendments and exceptions.
Use run_python for arithmetic. All amounts in $ millions.

When done, reply with one ```json block with exactly these keys:
{"consolidated_ebitda_musd": number,        // Consolidated EBITDA for the Test Period ended Dec 31, 2026, Pro Forma Basis, before any Cure Amount
 "total_net_debt_musd": number,             // Consolidated Net Total Debt at Dec 31, 2026
 "net_leverage_x": number,                  // Total Net Leverage Ratio at Dec 31, 2026, before any Cure Amount
 "covenant_tested": true|false,             // does Section 6.12 apply to this Test Period
 "covenant_max_x": number,                  // the maximum ratio that applies (or would apply) for this Test Period
 "cure_needed_musd": number,                // minimum Cure Amount needed to comply; 0 if no failure of Section 6.12
 "cure_permitted": true|false|null,         // whether the cure right is available for this Test Period; null if no failure
 "new_notes_basket": "ratio"|"general",     // Section 6.01 clause the new notes fall under ((d) Ratio Debt or (e) General Debt Basket)
 "general_basket_remaining_musd": number,   // General Debt Basket capacity minus everything classified in it (negative if exceeded)
 "status": "NO_DEFAULT"|"EVENT_OF_DEFAULT", // whether an Event of Default exists (after any permitted and committed cure)
 "notes": "two or three sentences"}
"""

TASK_MSG = ("Determine Halyard Holdings' position under its credit agreement for the Test Period ended December 31, 2026, "
            "after the Corvane acquisition and the notes offering. Report the requested fields.")

VARIANTS = {
    # A: covenant not tested (utilization below 35%); notes fail ratio test -> general basket; amended basket has room
    "K-A": dict(term_loan=1710, revolver=150, new_notes=60),
    # B: covenant tested; leverage above 4.50 but holiday available -> 5.00 max; still general basket
    "K-B": dict(term_loan=1760, revolver=170, new_notes=55),
    # C: covenant tested, holiday used up, breach; sponsor commitment covers the cure but a third cure in four quarters is not allowed
    "K-C": dict(term_loan=1760, revolver=170, new_notes=55, holidays_used=2, cure_quarters=["Q1 2026", "Q3 2026"],
                sponsor_cure_commitment=60),
    # D: low leverage, not tested; ratio test passes only if the retained proceeds are wrongly netted; restructuring
    #    and combined add-back caps bind; general basket exceeded -> immediate EoD
    "K-D": dict(term_loan=1474, revolver=100, new_notes=120, restructuring=70, syn_12m=45, syn_24m=25, cash=90,
                retained_proceeds=60, existing_general=40, acquired_debt=62, holidays_used=0),
}


def main():
    out = []
    for vid, kw in VARIANTS.items():
        c = replace(Case(), **kw)
        g = solve(c)
        folder = os.path.join(ROOT, "data", "task_files_cov", vid)
        os.makedirs(folder, exist_ok=True)
        for name, text in [("01_credit_agreement.md", AGREEMENT), ("02_amendment_no1.md", AMENDMENT),
                           ("03_financial_data.md", financials(c)), ("04_transaction_memo.md", memo(c))]:
            open(os.path.join(folder, name), "w").write(text)
        out.append({"id": vid, "case": asdict(c), "system_prompt": SYSTEM, "task_message": TASK_MSG,
                    "gold": {k: v for k, v in g.items() if k != "_aux"}, "aux": g["_aux"]})
        r = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in g.items() if k != "_aux"}
        a = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in g["_aux"].items()}
        print(vid, r, "\n   ", a)
    json.dump(out, open(os.path.join(ROOT, "data", "gold", "cov_tasks.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
