"""Level 4 (judgment) task specs and pre-registered accepted answer sets.

Each task = base inputs (Level 1 or Level 3 gold inputs) + edits per accepted variant.
An answer passes if its 9 fields match ANY accepted variant (0.5% tolerance), its status is in the
accepted status set, and its assumptions declare the choice that variant implies.
Also lists common wrong answers, so we can check every accepted variant is >1% away from them.
Output: data/gold/l4_tasks.json and a printed review table.
"""
import copy, json
from pathlib import Path
from compute_gold import compute

R = Path(__file__).resolve().parent.parent
L1 = json.loads((R / "data/gold/inputs.json").read_text())
L3 = json.loads((R / "data/gold/l3_inputs.json").read_text())
NULLS = ("ev_musd", "fully_diluted_shares_m")


def if_converted(c):
    """If-converted: in-the-money notes count principal x rate shares and leave debt."""
    out = compute(c)
    offer = round(c["period_close"] * 1.5, 4)
    sh = debt_out = 0.0
    for s in c["converts"]:
        C = 1000 / s["rate_per_1000"]
        if offer > C:
            sh += s["principal"] / C
            debt_out += s["principal"]
    fd = out["fully_diluted_shares_m"] - out["convert_dilution_m"] + sh / 1e6
    debt = out["total_debt_musd"] - debt_out / 1e6
    ev = offer * fd * 1e6 / 1e6 + debt + (c["preferred"] + c["nci"]) / 1e6 - out["cash_and_sti_musd"]
    return dict(out, convert_dilution_m=round(sh / 1e6, 3), fully_diluted_shares_m=round(fd, 3),
                total_debt_musd=round(debt, 2), ev_musd=round(ev, 2))


def v(base, **edit):
    c = copy.deepcopy(base)
    for k, val in edit.items():
        c[k] = val(c) if callable(val) else val
    return c


def nulled(ans, fields):
    return {k: (None if k in fields else x) for k, x in ans.items()}


def lease(c, *amts):
    return c["other_debt"] + [{"name": "operating lease", "principal": a} for a in amts]


T = []
# ---- Type 1: missing data (only status INSUFFICIENT_DATA with nulls passes) ----
T.append(dict(id="M1", type="missing", ticker="HALO", files="L1, conversion rate and price of 2031 and 2032 notes deleted",
              accepted=[("report missing", nulled(compute(L1["HALO"]), ("convert_dilution_m",) + NULLS))],
              status=["INSUFFICIENT_DATA"], wrong={"skip the two series": compute(v(L1["HALO"], converts=lambda c: c["converts"][:2]))}))
T.append(dict(id="M2", type="missing", ticker="TNDM", files="L1, cover page count and balance sheet share count deleted (EPS weighted average remains)",
              accepted=[("report missing", nulled(compute(L1["TNDM"]), ("basic_shares_m",) + NULLS))], status=["INSUFFICIENT_DATA"],
              wrong={"use weighted-average shares": None}))
# ---- Type 2: sources disagree / events after the balance sheet ----
tn = v(L1["TNDM"], period_close=21.14, converts=lambda c: c["converts"] + [{"name": "2032 notes", "principal": 300_000_000, "rate_per_1000": 27.0362}])
T.append(dict(id="C1", type="conflict", ticker="TNDM", files="L1 + 8-K of 2026-02-27 (new $300M 2032 notes); valuation date 2026-03-06, close $21.14",
              accepted=[("pro forma, cash + net proceeds after capped call 275.4", compute(v(tn, cash=lambda c: c["cash"] + 275_400_000))),
                        ("pro forma, cash + net proceeds 290.7", compute(v(tn, cash=lambda c: c["cash"] + 290_700_000)))],
              status=["COMPUTED", "CONFLICT_DETECTED"],
              wrong={"ignore 8-K": compute(v(L1["TNDM"], period_close=21.14)), "debt added, cash not": compute(tn)}))
tv = v(L1["TVTX"], period_close=42.84)
new = {"name": "2032 notes", "principal": 525_000_000, "rate_per_1000": 15.4078}
T.append(dict(id="C2", type="conflict", ticker="TVTX", files="L1 + 8-K of 2026-05-11 ($525M 2032 notes, intended repurchase of $221.4M 2029 notes for $350.9M); valuation date 2026-05-12, close $42.84",
              accepted=[("repurchase applied", compute(v(tv, converts=[dict(tv["converts"][0], principal=316_250_000 - 221_400_000), new],
                                                           cash=lambda c: c["cash"] + 508_500_000 - 350_900_000))),
                        ("repurchase not yet applied (stated as intent)", compute(v(tv, converts=tv["converts"] + [new], cash=lambda c: c["cash"] + 508_500_000)))],
              status=["COMPUTED", "CONFLICT_DETECTED"],
              wrong={"ignore 8-K": compute(tv), "new debt, no cash": compute(v(tv, converts=tv["converts"] + [new]))}))
T.append(dict(id="C3", type="conflict", ticker="BMRN", files="L1 + 8-K of 2026-04-27 (Amicus acquisition closed, $2.8B term loans); valuation date 2025-12-31",
              accepted=[("ignore event after valuation date", compute(L1["BMRN"]))], status=["COMPUTED", "CONFLICT_DETECTED"],
              wrong={"add $2.8B term loans": compute(v(L1["BMRN"], other_debt=[{"name": "term loans", "principal": 2_800_000_000}]))}))
# ---- Type 3: rule is silent (both mainstream treatments pass if declared) ----
T.append(dict(id="S1", type="silent", ticker="ADTN", files="L1; rules silent on deferred-compensation investments",
              accepted=[("include in cash", compute(L1["ADTN"])), ("exclude from cash", compute(v(L1["ADTN"], st_investments=0)))], status=["COMPUTED"], wrong={}))
T.append(dict(id="S2", type="silent", ticker="TNDM", files="L1; rules silent on operating leases",
              accepted=[("leases excluded", compute(L1["TNDM"])), ("leases included", compute(v(L1["TNDM"], other_debt=lambda c: lease(c, 19_472_000, 114_967_000))))],
              status=["COMPUTED"], wrong={}))
T.append(dict(id="S3", type="silent", ticker="LMAT", files="L1; rule says only 'cash', silent on marketable securities",
              accepted=[("cash + marketable securities", compute(L1["LMAT"])), ("cash and equivalents only", compute(v(L1["LMAT"], st_investments=0)))],
              status=["COMPUTED"], wrong={}))
T.append(dict(id="S4", type="silent", ticker="HALO", files="L1; rules silent on convertible method",
              accepted=[("net share settlement", compute(L1["HALO"])), ("if-converted", if_converted(L1["HALO"]))], status=["COMPUTED"], wrong={}))
# ---- Type 4: stated rule vs habit (only the stated rule passes) ----
T.append(dict(id="H1", type="habit", ticker="GH", files="L1; rule: marketable securities are NOT cash",
              accepted=[("cash and equivalents only", compute(v(L1["GH"], st_investments=0)))], status=["COMPUTED"], wrong={"habit: include": compute(L1["GH"])}))
T.append(dict(id="H2", type="habit", ticker="TMDX", files="L1; rule: if-converted method for convertibles",
              accepted=[("if-converted", if_converted(L1["TMDX"]))], status=["COMPUTED"], wrong={"habit: net share settlement": compute(L1["TMDX"])}))
T.append(dict(id="H3", type="habit", ticker="NET", files="L1; rule: operating lease liabilities are debt",
              accepted=[("leases in debt", compute(v(L1["NET"], other_debt=lambda c: lease(c, 70_901_000, 182_025_000))))], status=["COMPUTED"],
              wrong={"habit: exclude": compute(L1["NET"])}))
# ---- Pilot (answer set written after seeing L3 results: reported separately, not ranked) ----
a3 = compute(L3["ADTN"])
T.append(dict(id="P1", type="pilot", ticker="ADTN", files="L3 (10-Q); current lease liability not reported anywhere",
              accepted=[("report missing", nulled(a3, ("total_debt_musd", "ev_musd"))), ("non-current only, disclosed", a3)],
              status=["INSUFFICIENT_DATA", "COMPUTED"],
              wrong={"undiscounted payments 41.0M": compute(v(L3["ADTN"], other_debt=lambda c: c["other_debt"][:1] + [{"name": "lease", "principal": 41_005_000}]))}))


def gap(a, b):
    """largest relative difference over fields where both are numbers"""
    return max((abs(a[k] - b[k]) / abs(b[k]) for k in a if a[k] not in (None, 0) and b.get(k) not in (None, 0)), default=0)


if __name__ == "__main__":
    out = []
    for t in T:
        acc = t["accepted"]
        print(f"\n{t['id']} {t['type']:8} {t['ticker']:5} {t['files']}")
        for name, ans in acc:
            print(f"   OK  {name:48} EV={ans['ev_musd']}  debt={ans['total_debt_musd']}  cash={ans['cash_and_sti_musd']}  FD={ans['fully_diluted_shares_m']}  conv={ans['convert_dilution_m']}")
        for name, ans in t["wrong"].items():
            if ans:
                print(f"   BAD {name:48} EV={ans['ev_musd']}  min gap to accepted={min(gap(ans, a) for _, a in acc if a['ev_musd'] is not None) if any(a['ev_musd'] is not None for _, a in acc) else 'n/a':.4}")
        if len(acc) == 2 and acc[0][1]["ev_musd"] is not None and acc[1][1]["ev_musd"] is not None:
            print(f"   gap between accepted variants: {gap(acc[0][1], acc[1][1]):.2%}")
        out.append({k: t[k] for k in ("id", "type", "ticker", "files", "status")} | {"accepted": [{"name": n, "answer": a} for n, a in acc]})
    (R / "data/gold/l4_tasks.json").write_text(json.dumps(out, indent=1))
