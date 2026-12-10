"""Direction 3: needle-in-haystack with silent accounting policy drift.

20 quarterly reports (2022Q1-2026Q4) for a synthetic company, ~25k characters each, same structure, boilerplate
paraphrased differently every quarter. Hidden in the notes:
  (1) cloud infrastructure costs capitalized from 2025Q1 (announced in 2024Q4, effective next quarter), amortized over
      12 quarters starting the quarter after capitalization; reported FCF excludes the capitalized amounts;
  (2) refund reserve method from 2026Q1 (opening reserve booked to retained earnings, not P&L); no cash effect;
  (3) a presentation-only reclass in 2025Q3 (support costs moved from S&M to cost of revenue; no operating income effect);
  (4) an error correction: 2025Q2 operating income revised in the 2025Q3 report;
  (5) a false alarm: 2023Q2 says management evaluated capitalizing cloud costs and decided not to.
Task: restate quarterly operating income and FCF to the 2022Q1 policies, with errors corrected.

Writes data/task_files_drift/<ID>/*.md and data/gold/drift_tasks.json.
"""
import json, os, random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QS = [f"{y}Q{q}" for y in range(2022, 2027) for q in range(1, 5)]
QEND = {1: "March 31", 2: "June 30", 3: "September 30", 4: "December 31"}


def numbers(seed):
    """Reported numbers per quarter and the hidden adjustments."""
    rnd = random.Random(seed)
    d = {}
    rev = 410.0
    for i, q in enumerate(QS):
        rev *= 1 + rnd.uniform(0.015, 0.04)
        oi_orig = rev * rnd.uniform(0.17, 0.21)               # operating income under 2022Q1 policies
        fcf_orig = oi_orig * rnd.uniform(0.85, 1.05) + rnd.uniform(-6, 6)
        d[q] = {"rev_gross": round(rev, 1), "oi_orig": round(oi_orig, 1), "fcf_orig": round(fcf_orig, 1)}
    cap = {}
    for q in QS[QS.index("2025Q1"):]:
        cap[q] = round(rnd.uniform(9.0, 14.0), 1)
    amort = {q: 0.0 for q in QS}
    for q, c in cap.items():
        k = QS.index(q)
        for j in range(k + 1, min(k + 13, len(QS))):
            amort[QS[j]] += c / 12
    r0 = round(rnd.uniform(14, 18), 1)                         # opening refund reserve at Jan 1, 2026
    reserve = {}
    r = r0
    for q in ["2026Q1", "2026Q2", "2026Q3", "2026Q4"]:
        r = round(r + rnd.uniform(-1.5, 3.0), 1)
        reserve[q] = r
    paid = {q: round(rnd.uniform(5, 9), 1) for q in reserve}
    reclass = {q: round(rnd.uniform(6, 9), 1) for q in QS[QS.index("2025Q3"):]}
    for q in QS:
        x = d[q]
        c, a = cap.get(q, 0.0), amort[q]
        prev_r = r0 if q == "2026Q1" else reserve.get(QS[QS.index(q) - 1], None)
        dres = (reserve[q] - prev_r) if q in reserve else 0.0
        x["cap"], x["amort"], x["dres"] = c, round(a, 4), round(dres, 4)
        # reported (as originally published) under the policies in force that quarter
        x["oi_rep"] = round(x["oi_orig"] + c - a - dres, 1)
        x["fcf_rep"] = round(x["fcf_orig"] + c, 1)
        x["rev_rep"] = round(x["rev_gross"] - dres, 1)
    err = 3.4                                                  # 2025Q2 SBC accrual error, corrected in 2025Q3 report
    d["2025Q2"]["oi_published"] = round(d["2025Q2"]["oi_rep"] + err, 1)
    return d, {"cap": cap, "r0": r0, "reserve": reserve, "paid": paid, "reclass": reclass, "err": err}


# --- text generation: same structure every quarter, different wording ---
SYN = {
    "grew": ["grew", "increased", "rose", "expanded"], "driven": ["driven by", "reflecting", "supported by", "led by"],
    "strong": ["strong", "healthy", "solid", "robust"], "customers": ["customers", "clients", "merchants", "accounts"],
}


def pick(rnd, k):
    return rnd.choice(SYN[k])


BOILER = {
    "rev": ["We recognize revenue when control of the promised services transfers to customers, in an amount reflecting the consideration we expect to be entitled to. Subscription fees are recognized ratably over the contract term; usage fees are recognized as transactions are processed.",
            "Revenue is recognized as control of services passes to the customer, measured at the consideration to which we expect to be entitled. We recognize subscription revenue evenly over the contractual period and transaction-based revenue as the underlying transactions occur.",
            "Our revenue reflects the consideration we expect to receive when services are transferred to customers. Platform subscriptions are recognized on a straight-line basis over the term, and volume-based fees are recognized when the related transactions are completed."],
    "refund_old": ["Customer refunds are recorded as a reduction of revenue in the period in which they are paid; historically such refunds have not been material.",
                   "We reduce revenue for customer refunds when the refunds are paid. Refund activity has historically been immaterial.",
                   "Refunds granted to customers are deducted from revenue when paid, and have not historically been significant."],
    "rd": ["Research and development costs, including the cost of cloud hosting used to develop and operate our platform, are expensed as incurred.",
           "We expense research and development costs as incurred. These include personnel costs and the cloud infrastructure used to build and run the platform.",
           "R&D expenses consist of engineering compensation and cloud infrastructure supporting development and platform operations, and are expensed when incurred."],
    "ius": ["We capitalize certain costs of developing internal-use software during the application development stage and amortize them over three years. Amounts capitalized have not been significant.",
            "Qualifying internal-use software development costs incurred in the application development stage are capitalized and amortized over an estimated useful life of three years; such amounts have been immaterial.",
            "Costs to develop internal-use software are capitalized once the preliminary project stage is complete and amortized over three years. Capitalized amounts to date have been insignificant."],
    "lease": ["We determine whether an arrangement is a lease at inception. Operating lease right-of-use assets and liabilities are recognized at the commencement date based on the present value of lease payments.",
              "Leases are identified at contract inception; right-of-use assets and lease liabilities are measured at commencement using the present value of remaining payments.",
              "At inception we assess whether a contract contains a lease, recognizing right-of-use assets and lease liabilities at the present value of future payments."],
    "sbc": ["Stock-based compensation is measured at grant-date fair value and recognized over the requisite service period, net of actual forfeitures.",
            "We measure equity awards at fair value on the grant date and recognize the expense over the service period, accounting for forfeitures as they occur.",
            "Share-based awards are valued at grant date and expensed over the vesting period; forfeitures are recognized when they happen."],
    "tax": ["Our quarterly tax provision is based on an estimated annual effective tax rate adjusted for discrete items.",
            "Income tax expense for interim periods reflects the estimated annual effective rate plus discrete items arising in the quarter.",
            "We compute the interim tax provision using our estimated full-year effective rate, adjusted for items discrete to the period."],
    "fcf": ["We define free cash flow as net cash provided by operating activities less purchases of property and equipment.",
            "Free cash flow, a non-GAAP measure, equals operating cash flow minus purchases of property and equipment.",
            "Free cash flow is calculated as cash from operations less capital expenditures for property and equipment."],
}
RD_NEW = ["Research and development costs are expensed as incurred, except as described below.",
          "We expense research and development costs when incurred, other than the cloud costs described below.",
          "R&D expenses, consisting mainly of engineering compensation and cloud infrastructure, are expensed when incurred except as follows."]
CHANGE_CAP = ["Beginning January 1, 2025, costs of cloud infrastructure dedicated to customer-facing platform environments that meet the internal-use software criteria are capitalized as internal-use software rather than expensed in research and development. Capitalized amounts are amortized on a straight-line basis over twelve quarters beginning in the quarter after capitalization. Capitalized amounts are presented in investing activities and therefore are not deducted in free cash flow.",
              "Since January 1, 2025, we capitalize the cost of cloud environments supporting the customer-facing platform when the internal-use software criteria are met, instead of expensing these costs within research and development. These amounts are amortized straight-line over twelve quarters, starting the quarter following capitalization, and the related cash outflows are classified in investing activities (outside free cash flow).",
              "Effective January 1, 2025, qualifying cloud infrastructure costs for customer-facing environments are capitalized as internal-use software (previously expensed as research and development) and amortized straight-line over twelve quarters starting the quarter after they are capitalized. The cash paid is reported within investing activities and is excluded from free cash flow."]
CHANGE_REF = ["Beginning January 1, 2026, we estimate expected refunds at the time revenue is recognized and record a refund reserve, rather than reducing revenue when refunds are paid. The opening reserve of ${r0} million at January 1, 2026 was recorded as an adjustment to retained earnings; subsequent changes in the reserve are recorded in revenue. The change has no effect on cash flows.",
              "Effective January 1, 2026, revenue is reduced for estimated refunds when recognized, with a corresponding refund reserve, instead of when refunds are paid. We recorded the opening reserve of ${r0} million through retained earnings on January 1, 2026; later changes in the reserve flow through revenue. Cash flows are unaffected.",
              "From January 1, 2026, we accrue a refund reserve for expected refunds at the point of revenue recognition (previously, revenue was reduced when refunds were paid). The ${r0} million opening reserve at January 1, 2026 was charged to retained earnings, and changes in the reserve after that date are recognized in revenue; there is no cash flow impact."]


def filler(rnd, q, n):
    """Narrative paragraphs with no accounting content."""
    topics = ["product", "partners", "international", "risk", "people", "security", "macro", "outlook"]
    out = []
    for i in range(n):
        t = rnd.choice(topics)
        k = rnd.randint(2, 40)
        out.append({
            "product": f"During the quarter we released {k} platform enhancements, including improvements to reconciliation workflows, reporting dashboards and API rate limits. Adoption of our newer modules {pick(rnd, 'grew')} among enterprise {pick(rnd, 'customers')}, {pick(rnd, 'driven')} cross-sell motions in North America.",
            "partners": f"Our partner ecosystem added {k} certified integrators this quarter. Partner-sourced bookings remained a {pick(rnd, 'strong')} contributor, and we expanded co-selling programs with two large banking platforms.",
            "international": f"International revenue {pick(rnd, 'grew')} in the quarter, {pick(rnd, 'driven')} new {pick(rnd, 'customers')} in the United Kingdom and Germany. We opened a sales office in Singapore and now serve {pick(rnd, 'customers')} in {k + 20} countries.",
            "risk": f"Our business is subject to risks including changes in payment network rules, data protection regulation, competition and macroeconomic conditions. We continue to monitor interest rates and their effect on {pick(rnd, 'customers')}' transaction volumes.",
            "people": f"We ended the quarter with approximately {1800 + 37 * k} employees. Voluntary attrition remained below our long-term average, and we continued to invest in engineering hiring in our Austin and Dublin hubs.",
            "security": f"We completed {k % 5 + 1} external security assessments during the quarter with no material findings, and renewed our SOC 1 and SOC 2 Type II reports.",
            "macro": f"Transaction volumes across our base were {pick(rnd, 'strong')} despite a mixed macroeconomic backdrop. Net revenue retention remained above 110%, {pick(rnd, 'driven')} expansion within existing {pick(rnd, 'customers')}.",
            "outlook": f"We remain focused on durable growth and operating discipline. Our priorities for the coming quarters include enterprise expansion, partner-led distribution and continued investment in platform reliability.",
        }[t])
    return out


def report(q, d, h, rnd):
    x = d[q]
    y, n = int(q[:4]), int(q[-1])
    pq = QS[QS.index(q) - 1] if QS.index(q) else None
    L = [f"# Corvane Systems, Inc. Quarterly Report: three months ended {QEND[n]}, {y} ({q})", "",
         "## Part 1. Results announcement", ""]
    L += filler(rnd, q, 4)
    L += ["", f"Revenue for the quarter was ${x['rev_rep']} million. Operating income was ${x.get('oi_published', x['oi_rep'])} million. "
          f"Free cash flow was ${x['fcf_rep']} million.", ""]
    L += filler(rnd, q, 3)
    L += ["", "## Part 2. Condensed financial summary ($ millions, unaudited)", "", "| Line item | " + q + " |", "|---|---|"]
    rev = x["rev_rep"]
    oi = x.get("oi_published", x["oi_rep"])
    cor = round(rev * 0.28 + (h["reclass"].get(q, 0.0)), 1)
    sm = round(rev * 0.22 - (h["reclass"].get(q, 0.0)), 1)
    ga = round(rev * 0.11, 1)
    rd = round(rev - cor - sm - ga - oi, 1)
    for lab, v in [("Revenue", rev), ("Cost of revenue", cor), ("Sales and marketing", sm), ("Research and development", rd),
                   ("General and administrative", ga), ("Operating income", oi), ("Net cash provided by operating activities", round(x["fcf_rep"] + rev * 0.04, 1)),
                   ("Purchases of property and equipment", round(rev * 0.04, 1)), ("Capitalized internal-use software", x["cap"] if x["cap"] else 0.3),
                   ("Free cash flow (non-GAAP)", x["fcf_rep"])]:
        L.append(f"| {lab} | {v} |")
    L += ["", "## Part 3. Notes to the condensed financial statements", "", "### Note 1. Basis of presentation", "",
          "The condensed financial statements are unaudited and prepared on the same basis as the annual financial statements, "
          "except as described in Note 2. They should be read together with our most recent annual report.", "",
          "### Note 2. Summary of significant accounting policies", ""]
    pol = []
    pol.append("Revenue recognition. " + rnd.choice(BOILER["rev"]) + " " +
               (rnd.choice(CHANGE_REF).replace("{r0}", str(h["r0"])) if y == 2026 else rnd.choice(BOILER["refund_old"])))
    rd_txt = rnd.choice(BOILER["rd"])
    if q >= "2025Q1":
        rd_txt = rnd.choice(RD_NEW) + " " + rnd.choice(CHANGE_CAP)
    if q == "2023Q2":
        rd_txt += " During the quarter, management evaluated whether cloud hosting costs for customer-facing environments could be capitalized and concluded that the existing policy of expensing these costs remains appropriate."
    if q == "2024Q4":
        rd_txt += " In the first quarter of 2025 we will begin capitalizing certain cloud infrastructure costs; see the policy that will apply from that date in our next quarterly report. Results for 2024 are not affected."
    pol.append("Research and development. " + rd_txt)
    pol.append("Internal-use software. " + rnd.choice(BOILER["ius"]))
    pol.append("Leases. " + rnd.choice(BOILER["lease"]))
    pol.append("Stock-based compensation. " + rnd.choice(BOILER["sbc"]))
    pol.append("Income taxes. " + rnd.choice(BOILER["tax"]))
    if q >= "2025Q3":
        pol.append("Classification of support costs. Beginning in the third quarter of 2025, costs of our customer support organization are presented in cost of revenue rather than sales and marketing. Prior periods have not been reclassified. This change affects only the presentation of expenses and does not change total operating expenses or operating income."
                   if q == "2025Q3" else "Classification of support costs. Customer support costs are presented within cost of revenue (since the third quarter of 2025).")
    pol.append("Free cash flow. " + rnd.choice(BOILER["fcf"]))
    rnd.shuffle(pol)
    for p in pol:
        L += [p, ""]
    L += ["### Note 3. Revenue by product line", ""]
    L += filler(rnd, q, 2)
    L += ["", "### Note 4. Refund reserve", ""]
    if y == 2026:
        prev = h["r0"] if q == "2026Q1" else h["reserve"][pq]
        L.append(f"| Refund reserve | {q} |\n|---|---|\n| Beginning balance | {prev} |\n| Provision charged against revenue | {round(h['reserve'][q] - prev + h['paid'][q], 1)} |\n| Refunds paid | {h['paid'][q]} |\n| Ending balance | {h['reserve'][q]} |")
    else:
        L.append("Not applicable; refunds are recorded when paid (see Note 2).")
    L += ["", "### Note 5. Leases", ""]
    L += filler(rnd, q, 1)
    L += ["", "### Note 6. Stock-based compensation", ""]
    if q == "2025Q3":
        L.append(f"Revision of prior period. Operating income for the three months ended June 30, 2025 as previously reported (${d['2025Q2']['oi_published']} million) "
                 f"overstated results because a stock-based compensation accrual of ${h['err']} million was omitted. The corrected operating income for that quarter is "
                 f"${d['2025Q2']['oi_rep']} million. The error had no effect on cash flows.")
    else:
        L.append(f"Stock-based compensation expense for the quarter was ${round(x['rev_gross'] * 0.09, 1)} million.")
    L += ["", "### Note 7. Intangible assets and capitalized software", ""]
    if x["cap"]:
        L.append(f"During the quarter we capitalized ${x['cap']} million of cloud infrastructure costs under the policy in Note 2, and recorded "
                 f"amortization of previously capitalized amounts as required by that policy.")
    else:
        L.append("Capitalized software amounts were not significant during the quarter.")
    L += ["", "### Note 8. Commitments and contingencies", ""]
    L += filler(rnd, q, 2)
    L += ["", "## Part 4. Management discussion", ""]
    L += filler(rnd, q, 22)
    L += ["", "## Part 5. Risk factors (summary)", ""]
    L += filler(rnd, q, 14)
    return "\n".join(L) + "\n"


SYSTEM = """You are an equity research analyst building a consistent quarterly history for a company whose accounting has changed.
The task folder holds twenty quarterly reports, one per file. Tools: list_files, read_file (paged), run_python (the task files
are in the working directory; you may search and parse them with Python; 60s timeout; no network). You have up to 40 steps.

When done, reply with one ```json block:
{"quarters": ["2022Q1", ..., "2026Q4"],
 "operating_income_musd": [20 numbers],      // restated to the 2022Q1 accounting policies, with known errors corrected
 "free_cash_flow_musd": [20 numbers],        // same basis; FCF = operating cash flow - purchases of property and equipment under 2022Q1 policies
 "changes_found": ["short description of each accounting change or correction you adjusted for", ...],
 "notes": "one or two sentences"}
Round to one decimal. Changes that only move amounts between expense lines without changing operating income need no adjustment."""

TASK = ("Restate Corvane Systems' quarterly operating income and free cash flow for 2022Q1 through 2026Q4 so that every quarter "
        "uses the accounting policies in effect in 2022Q1, with any errors in published figures corrected. Use only the reports provided.")


def main():
    out = []
    for vid, seed in [("D-A", 7), ("D-B", 23)]:
        d, h = numbers(seed)
        folder = os.path.join(ROOT, "data", "task_files_drift", vid)
        os.makedirs(folder, exist_ok=True)
        rnd = random.Random(seed * 101)
        total = 0
        for q in QS:
            txt = report(q, d, h, rnd)
            total += len(txt)
            open(os.path.join(folder, f"report_{q}.md"), "w").write(txt)
        gold_oi = [d[q]["oi_orig"] for q in QS]
        gold_fcf = [d[q]["fcf_orig"] for q in QS]
        # sanity: restating from the published numbers with the disclosed facts reproduces gold
        for q in QS:
            x = d[q]
            oi = x["oi_rep"] - x["cap"] + x["amort"] + x["dres"]
            assert abs(oi - x["oi_orig"]) < 0.1, (q, oi, x)
        out.append({"id": vid, "system_prompt": SYSTEM, "task_message": TASK, "quarters": QS,
                    "gold": {"operating_income_musd": gold_oi, "free_cash_flow_musd": gold_fcf},
                    "published": {"operating_income_musd": [d[q].get("oi_published", d[q]["oi_rep"]) for q in QS],
                                  "free_cash_flow_musd": [d[q]["fcf_rep"] for q in QS]},
                    "hidden": {"cap": h["cap"], "r0": h["r0"], "reserve": h["reserve"], "err": h["err"],
                               "amort": {q: d[q]["amort"] for q in QS}, "dres": {q: d[q]["dres"] for q in QS}},
                    "chars_total": total})
        diff = [q for q, a, b in zip(QS, out[-1]["published"]["operating_income_musd"], gold_oi) if abs(a - b) > 0.05]
        print(vid, f"chars={total:,} (~{total // 4:,} tokens)  quarters needing OI restatement: {diff}")
    json.dump(out, open(os.path.join(ROOT, "data", "gold", "drift_tasks.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
