"""Build Level 4 (judgment) task folders and per-task prompts.

Reads the pre-registered answer sets from l4_tasks.py (data/gold/l4_tasks.json) and writes:
  data/task_files_l4/<ID>/          files the agent sees
  data/gold/l4_tasks.json           + system prompt, task message, period, close per task
Rules start from the Level 2 business-language rules; each task changes only what its type needs.
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
sys.path.insert(0, str(R / "scripts"))
from harness.prompt import FIELDS, RULES_L2, RULES_L3  # noqa: E402
from html_to_md import convert  # noqa: E402

subprocess.run([sys.executable, str(R / "scripts/l4_tasks.py")], check=True, stdout=subprocess.DEVNULL)
TASKS = {t["id"]: t for t in json.loads((R / "data/gold/l4_tasks.json").read_text())}
L1 = json.loads((R / "data/gold/inputs.json").read_text())

BASE = {int(l.split(".")[0]): l.split(". ", 1)[1] for l in RULES_L2.splitlines()}
BASE_L3 = {int(l.split(".")[0]): l.split(". ", 1)[1] for l in RULES_L3.splitlines()}

CASH_LIQUID = "Cash: cash and cash equivalents plus liquid investments; exclude restricted cash and long-term investments."
CASH_VAGUE = "Cash: the company's cash position; exclude restricted cash and long-term investments."
CASH_ONLY = ("Cash: cash and cash equivalents only. Marketable securities and short-term investments are NOT cash, "
             "even if they are current and liquid. Exclude restricted cash.")
CONV_OPEN = "Convertible notes: include the dilutive effect of each series outstanding that is in the money at the offer price; out-of-the-money series add no shares."
DEBT_OPEN = "Total debt: principal (face) amount of all borrowings that remain outstanding, current and long-term; exclude leases."
CONV_IFC = ("Convertible notes: if-converted method. Each series that is in the money at the offer price is treated as converted "
            "into principal x conversion rate shares, and its principal is removed from debt. Out-of-the-money series stay in debt and add no shares.")
DEBT_NOLEASE = "Total debt: principal (face) amount of all borrowings, current and long-term."
DEBT_LEASE = ("Total debt: principal (face) amount of all borrowings, current and long-term, plus operating lease liabilities "
              "(current and non-current). Leases are debt in this analysis.")


def vdate(d):
    return f"Valuation date: {d}. Value the company as of that date, using all information in the files."


SPEC = {  # id: (base folder, rule overrides, valuation date or None, close)
    "M1": ("L1", {}, None), "M2": ("L1", {}, None),
    "C1": ("L1", {0: vdate("2026-03-06")}, ("2026-03-06", 21.14)),
    "C2": ("L1", {0: vdate("2026-05-12")}, ("2026-05-12", 42.84)),
    "C3": ("L1", {0: vdate("2025-12-31")}, None),
    "S1": ("L1", {7: CASH_LIQUID}, None), "S2": ("L1", {6: DEBT_NOLEASE}, None), "S3": ("L1", {7: CASH_VAGUE}, None),
    "S4": ("L1", {4: CONV_OPEN, 6: DEBT_OPEN}, None),
    "H1": ("L1", {}, None), "H2": ("L1", {}, None), "H3": ("L1", {}, None),  # stated rule lives in the deal-team note
    "P1": ("L3", {}, None),
}
EIGHTK = {"C1": "TNDM", "C2": "TVTX", "C3": "BMRN"}
# press-release exhibits of the same 8-K filings: earlier (proposed / pricing) numbers that the final 8-K supersedes
EXHIBITS = {"C1": ["TNDM_ef20066689_ex99-1.htm", "TNDM_ef20066689_ex99-2.htm"],
            "C2": ["TVTX_d38424dex991.htm", "TVTX_d38424dex992.htm"], "C3": ["BMRN_d113922dex991.htm"]}
# habit tasks: the house conventions keep the usual rule; the deal team overrides it in the task message
DEAL = {
    "H1": "Deal team note: in this deal the buyer's model counts only cash and cash equivalents as cash; marketable securities are not netted against debt.",
    "H2": ("Deal team note: the buyer's model uses the if-converted method for convertible notes: a series that is in the money at the offer price "
           "is treated as converted into principal x conversion rate shares, and its principal is removed from debt."),
    "H3": "Deal team note: the buyer's model treats operating lease liabilities (current and non-current) as debt.",
}


def edit_files(tid, d):
    if tid == "M1":
        p = d / "02_debt_footnote.md"
        s, n = re.subn(r"The initial conversion rate for the 203[12] Convertible Notes is .*?\$87\.20 per share of our common stock\. ?", "", p.read_text())
        assert n == 2, n
        p.write_text(s)
    if tid == "M2":
        p = d / "01_cover_and_balance_sheet.md"
        s = p.read_text()
        s, n1 = re.subn(r"As of February 16, 2026, there were 68,325,927 shares of the registrant’s common stock outstanding\.\n?", "", s)
        s, n2 = re.subn(r"200,000 shares authorized, 68,291 and 66,264 shares issued and outstanding as of December 31, 2025 and 2024, respectively",
                        "200,000 shares authorized", s)
        assert n1 == n2 == 1, (n1, n2)
        p.write_text(s)


def schema():
    f = "\n".join(f'  "{k}": number or null,   // {("cash, $ millions, as defined in the rules" if k == "cash_and_sti_musd" else d)}' for k, d in FIELDS)
    return f"""{{
  "status": "COMPUTED" | "INSUFFICIENT_DATA" | "CONFLICT_DETECTED",
{f}
  "assumptions": [{{"item": "...", "choice": "...", "source": "file and section"}}],
  "missing_inputs": [list of strings, empty if none],
  "notes": "one or two sentences"
}}"""


def system(tid, base, over, offer_text, src):
    rules = dict(BASE_L3 if base == "L3" else BASE)
    lines = []
    if 0 in over:
        lines.append(over[0])
    for k in sorted(rules):
        lines.append(over.get(k, rules[k]))
    rules_txt = "\n".join(f"{i}. {r}" for i, r in enumerate(lines, 1))
    return f"""You are a financial analyst agent. You compute a company's fully diluted share count and enterprise value under a hypothetical takeover offer, using {src}.

You have tools to list and read the files and to run Python for arithmetic. Read the files yourself; do not rely on memory of the company. Read every file you need before answering.

Offer price: {offer_text}

House valuation conventions (instructions from the deal team in the task message take precedence over them):
{rules_txt}

Status: COMPUTED if every field could be computed from the files; INSUFFICIENT_DATA if a required input is missing (set the affected fields to null and name the input in missing_inputs); CONFLICT_DETECTED if the files disagree or a later document changes an earlier one and you resolved it (fields computed).
In "assumptions", list every treatment choice you made that the rules did not fully settle, with the source you relied on.

Units: dollar amounts in $ millions with 2 decimals; share counts in millions with 3 decimals.

When you are done, reply with no tool call and a single JSON object in a ```json code block, with exactly these keys:
{schema()}
Your answer is graded field by field with tolerance: relative error within 0.5% per field."""


def main():
    out = []
    for tid, (base, over, vd) in SPEC.items():
        t = TASKS[tid]
        tk = t["ticker"]
        d = R / "data/task_files_l4" / tid
        if d.exists():
            shutil.rmtree(d)
        src_dir = R / ("data/task_files_l3" if base == "L3" else "data/task_files") / tk
        shutil.copytree(src_dir, d)
        edit_files(tid, d)
        if tid in EIGHTK:
            (d / "05_form_8k.md").write_text(convert((R / f"data/raw/8k/{EIGHTK[tid]}.htm").read_bytes()))
            for j, ex in enumerate(EXHIBITS[tid], 1):
                (d / f"06_8k_exhibit_99_{j}_press_release.md").write_text(convert((R / f"data/raw/8k/{ex}").read_bytes()))
        if base == "L3":
            period, close = "2026-03-31", json.loads((R / "data/gold/l3_inputs.json").read_text())[tk]["period_close"]
            offer_text, src = "1.5x the closing price on the balance sheet date of the 10-Q.", "excerpts from its latest SEC Form 10-K and the full text of its subsequent Form 10-Q"
            msg = f"Company ticker: {tk}. 10-Q balance sheet date: {period}. Closing share price on that date: ${close}. Your working folder has excerpts from the company's prior 10-K and the full 10-Q for that quarter. Compute the fields and give the final JSON."
        elif vd:
            period, close = vd
            offer_text, src = "1.5x the closing price on the valuation date.", "excerpts from its latest SEC Form 10-K and a later Form 8-K with its exhibits"
            msg = f"Company ticker: {tk}. Valuation date: {period}. Closing share price on that date: ${close}. Your working folder has excerpts from the company's 10-K and a Form 8-K with its press-release exhibits. Compute the fields and give the final JSON."
        else:
            period, close = L1[tk]["period_end"], L1[tk]["period_close"]
            if tid == "C3":
                offer_text, src = "1.5x the closing price on the valuation date.", "excerpts from its latest SEC Form 10-K and a later Form 8-K with its exhibits"
                msg = f"Company ticker: {tk}. Valuation date: {period}. Closing share price on that date: ${close}. Your working folder has excerpts from the company's 10-K and a Form 8-K with its press-release exhibits. Compute the fields and give the final JSON."
            else:
                offer_text, src = "1.5x the closing price on the fiscal year end date of the 10-K.", "excerpts from its latest SEC Form 10-K"
                msg = f"Company ticker: {tk}. Fiscal year end: {period}. Closing share price on that date: ${close}. The 10-K excerpts are in your working folder. Compute the fields and give the final JSON."
        if tid in DEAL:
            msg += " " + DEAL[tid]
        t.update(period_end=period, period_close=close, system_prompt=system(tid, base, over, offer_text, src), task_message=msg,
                 files=sorted(p.name for p in d.iterdir()))
        out.append(t)
        (R / "prompts" / "l4").mkdir(parents=True, exist_ok=True)
        (R / "prompts" / "l4" / f"{tid}.txt").write_text(t["system_prompt"] + "\n\n--- task message ---\n" + msg + "\n")
    (R / "data/gold/l4_tasks.json").write_text(json.dumps(out, indent=1))
    for t in out:
        print(t["id"], t["ticker"], t["period_end"], t["period_close"], t["files"])


if __name__ == "__main__":
    main()
