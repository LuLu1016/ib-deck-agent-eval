"""System prompt and task message. Built only from config/policy.json so every model sees identical text."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY = json.load(open(os.path.join(ROOT, "config", "policy.json")))

FIELDS = [
    ("offer_price", "offer price per share, $"),
    ("basic_shares_m", "basic shares, millions"),
    ("option_dilution_m", "incremental shares from options, millions"),
    ("rsu_dilution_m", "incremental shares from RSUs/PSUs, millions"),
    ("convert_dilution_m", "incremental shares from convertibles, millions"),
    ("fully_diluted_shares_m", "fully diluted shares, millions"),
    ("total_debt_musd", "total debt, $ millions"),
    ("cash_and_sti_musd", "cash and short-term investments, $ millions"),
    ("ev_musd", "enterprise value, $ millions"),
]
FIELD_NAMES = [f for f, _ in FIELDS]

RULE_ORDER = ["basic_shares", "options", "rsu_psu", "convertibles", "ignore", "total_debt", "cash",
              "preferred_and_nci", "ev", "missing_input"]


RULES_L2 = """1. Basic shares: the share count on the cover page of the 10-K (all classes combined).
2. Stock options: treasury stock method on all outstanding options at the offer price, by exercise-price band where the filing gives bands.
3. RSUs and PSUs: assume full acceleration on change of control; count all unvested units as reported.
4. Convertible notes: assume net share settlement at the offer price for each series outstanding; principal is settled in cash and stays in debt; out-of-the-money series add no shares.
5. Ignore capped calls, note hedges and their warrants, other warrants, and the ESPP.
6. Total debt: principal (face) amount of all borrowings, current and long-term; exclude leases.
7. Cash: cash and cash equivalents plus current short-term investments or marketable securities; exclude restricted cash and long-term investments.
8. Add preferred stock and noncontrolling interest at book value.
9. Enterprise value: equity value at the offer price on a fully diluted basis, plus total debt, preferred and noncontrolling interest, minus cash.
10. If an input cannot be found, output null for that field and everything that depends on it, and list it in missing_inputs."""


RULES_L3 = """1. Valuation date: the balance sheet date of the 10-Q. Every input is as of that date. If the 10-Q does not report an item (or part of it) as of that date, use the most recent figure for it in the 10-K.
2. Basic shares: common shares outstanding on the valuation date as reported in the 10-Q financial statements, net of treasury shares. Do not use the cover page count, which is as of a later date.
3. Stock options: treasury stock method on all outstanding options at the offer price, by exercise-price band where the source gives bands, otherwise at the weighted-average exercise price.
4. RSUs and PSUs: assume full acceleration on change of control; count all unvested units outstanding on the valuation date.
5. Convertible notes: net share settlement at the offer price for each series outstanding on the valuation date, at the conversion rate in effect on that date; principal is settled in cash and stays in debt; out-of-the-money series add no shares.
6. Ignore capped calls, note hedges and their warrants, other warrants, and the ESPP.
7. Total debt: principal (face) amount of all borrowings outstanding on the valuation date, current and long-term, plus operating lease liabilities (current and non-current portions, wherever in the filing they are reported).
8. Cash: cash and cash equivalents plus current short-term investments or marketable securities; exclude restricted cash and long-term investments.
9. Add preferred stock and noncontrolling interest (including redeemable noncontrolling interest) at book value.
10. Enterprise value: equity value at the offer price on a fully diluted basis, plus total debt, preferred and noncontrolling interest, minus cash.
11. If an input cannot be found in either filing, output null for that field and everything that depends on it, and list it in missing_inputs."""


def system_prompt(level: int = 1) -> str:
    if level == 3:
        return _prompt(RULES_L3, "1.5x the closing price on the balance sheet date of the 10-Q.",
                       "Use standard investment banking practice where a rule leaves a detail open.", unit_hint=False, l3=True)
    if level == 2:
        return _prompt(RULES_L2, "1.5x the closing price on the fiscal year end date of the 10-K.",
                       "All inputs are as of the fiscal year end covered by the 10-K, unless a rule says otherwise. "
                       "Use standard investment banking practice where a rule leaves a detail open.", unit_hint=False)
    r = POLICY["rules"]
    rules = "\n".join(f"{i}. {k}: {r[k]}" for i, k in enumerate(RULE_ORDER, 1))
    return _prompt(rules, POLICY["offer_price"], "Calculation rules (follow exactly, even where you would normally choose differently):", unit_hint=True, l1=True)


def _prompt(rules, offer, preface, unit_hint, l1=False, l3=False):
    src = ("excerpts from its latest SEC Form 10-K and the full text of its subsequent Form 10-Q" if l3
           else "excerpts from its latest SEC Form 10-K")
    schema = "\n".join(f'  "{f}": number or null,   // {d}' for f, d in FIELDS)
    return f"""You are a financial analyst agent. You compute a company's fully diluted share count and enterprise value under a hypothetical takeover offer, using {src}.

You have tools to list and read the {"" if l3 else "excerpt "}files and to run Python for arithmetic. Read the files yourself; do not rely on memory of the company. Read every file you need before answering.

Offer price: {offer}

{preface if l1 else "Valuation conventions. " + preface}
{rules}

Units: {POLICY["output_units"]}{" Watch the unit stated in each table header (thousands, millions, or actual numbers)." if unit_hint else ""}

When you are done, reply with no tool call and a single JSON object in a ```json code block, with exactly these keys:
{{
{schema}
  "missing_inputs": [list of strings, empty if none],
  "notes": "one or two sentences on any judgment you made"
}}
Your answer is graded field by field with tolerance: {POLICY["tolerance"]}."""


def task_message(ticker: str, period_end: str, close: float, level: int = 1) -> str:
    if level == 3:
        return (f"Company ticker: {ticker}. 10-Q balance sheet date: {period_end}. "
                f"Closing share price on that date: ${close}. "
                f"Your working folder has excerpts from the company's prior 10-K and the full 10-Q for that quarter. "
                f"Compute the fields and give the final JSON.")
    if level == 2:
        return (f"Company ticker: {ticker}. Fiscal year end: {period_end}. "
                f"Closing share price on that date: ${close}. "
                f"Your working folder has excerpts from the company's 10-K for that fiscal year and from a later 10-Q. "
                f"Compute the fields and give the final JSON.")
    return (f"Company ticker: {ticker}. Fiscal period end: {period_end}. "
            f"Closing share price on the period end date: ${close}. "
            f"The 10-K excerpts are in your working folder. Compute the fields and give the final JSON.")


if __name__ == "__main__":
    for lv in (1, 2, 3):
        out = os.path.join(ROOT, "prompts", f"system_prompt_l{lv}.txt")
        open(out, "w").write(system_prompt(lv) + "\n\n--- task message example ---\n" + task_message("XYZ", "2025-12-31", 10.0, lv) + "\n")
    print(open(out).read())
