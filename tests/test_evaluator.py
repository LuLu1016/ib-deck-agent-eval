"""Grader and harness self-tests. Run: .venv/bin/python -m pytest -q tests  (or python tests/test_evaluator.py)"""
import json, os, re, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from harness.grader import grade, parse_answer, ORDER
from harness.agent import run_task, MockClient

GOLD = json.load(open(os.path.join(ROOT, "data", "gold", "gold.json")))
INPUTS = json.load(open(os.path.join(ROOT, "data", "gold", "inputs.json")))


def as_text(d):
    return "Here you go\n```json\n" + json.dumps({**d, "missing_inputs": []}) + "\n```"


def test_gold_passes_all():
    for t, g in GOLD.items():
        r = grade(parse_answer(as_text(g))[0], g)
        assert r["strict"] and r["lenient"] and r["root_cause"] is None, t


def test_single_field_perturbation_fails_strict():
    for t, g in GOLD.items():
        for f in ORDER:
            bad = dict(g)
            bad[f] = g[f] * 1.02 if g[f] else 0.5
            r = grade(bad, g)
            assert not r["strict"], (t, f)
            assert f in r["wrong_fields"], (t, f)


def test_within_tolerance_passes():
    g = GOLD["NET"]
    r = grade({k: v * 1.004 for k, v in g.items()}, g)
    assert r["strict"]


def test_unit_error_detected():
    g = GOLD["SMCI"]
    bad = dict(g, total_debt_musd=g["total_debt_musd"] * 1000)
    r = grade(bad, g)
    assert r["fields"]["total_debt_musd"]["scale"] == "x1000" and r["root_cause"] == "total_debt_musd"


def test_zero_gold_field():
    g = GOLD["PD"]  # convert dilution is 0
    assert grade(dict(g, convert_dilution_m=0.0), g)["fields"]["convert_dilution_m"]["ok"]
    assert not grade(dict(g, convert_dilution_m=0.4), g)["fields"]["convert_dilution_m"]["ok"]


def test_null_and_strings():
    g = GOLD["LMAT"]
    r = grade(dict(g, ev_musd=None), g)
    assert not r["strict"] and not r["lenient"]
    r = grade({k: f"{v:,}" for k, v in g.items()}, g)  # "2,646.62" strings are accepted
    assert r["strict"]


def test_parse_variants():
    g = GOLD["HALO"]
    txt = "```json\n{\n" + "\n".join(f'"{k}": {v},  // c' for k, v in g.items()) + "\n}\n```"
    assert parse_answer(txt)[0]["ev_musd"] == g["ev_musd"]
    assert parse_answer("final: " + json.dumps(g))[0]["offer_price"] == g["offer_price"]
    assert parse_answer("I could not finish.")[0] is None


def test_root_cause_arithmetic():
    g = GOLD["GH"]
    r = grade(dict(g, ev_musd=g["ev_musd"] * 1.05), g)
    assert r["root_cause"] == "arithmetic:ev_musd"


def test_harness_mock_end_to_end():
    for t in ["LMAT", "SMCI"]:
        files = ["01_cover_and_balance_sheet.md", "02_debt_footnote.md", "03_equity_comp_footnote.md"]
        c = INPUTS[t]
        with tempfile.TemporaryDirectory() as d:
            tr = run_task(MockClient(GOLD[t], files), t, c["period_end"], c["period_close"],
                          os.path.join(ROOT, "data", "task_files", t), os.path.join(d, "x.json"))
            assert tr["termination"] == "answered" and tr["n_steps"] == 6
            assert set(files) <= set(tr["files_read"])
            assert grade(tr["answer"], GOLD[t])["strict"]
            tr = run_task(MockClient(GOLD[t], files, wrong_field="rsu_dilution_m"), t, c["period_end"], c["period_close"],
                          os.path.join(ROOT, "data", "task_files", t))
            assert grade(tr["answer"], GOLD[t])["root_cause"] == "rsu_dilution_m"


def test_loop_breaker():
    class Looper:
        model = "loop"
        def chat(self, messages, tools):
            return {"role": "assistant", "content": "", "tool_calls": [{"id": "x", "type": "function",
                    "function": {"name": "list_files", "arguments": "{}"}}]}, {}, {}
    tr = run_task(Looper(), "LMAT", "2025-12-31", 81.1, os.path.join(ROOT, "data", "task_files", "LMAT"))
    assert tr["termination"] == "loop" and tr["n_steps"] == 3


def test_gave_up_after_one_reminder():
    class Quitter:
        model = "quit"
        def chat(self, messages, tools):
            return {"role": "assistant", "content": "I cannot do this."}, {}, {}
    tr = run_task(Quitter(), "LMAT", "2025-12-31", 81.1, os.path.join(ROOT, "data", "task_files", "LMAT"))
    assert tr["termination"] == "gave_up" and tr["reminders"] == 1 and tr["n_steps"] == 2


def test_python_sandbox_cannot_read_gold_or_key():
    from harness.tools import run_python
    for f in ["data/gold/gold.json", ".env", "data/gold/inputs.json"]:
        out, err = run_python(f"print(open({os.path.join(ROOT, f)!r}).read()[:20])")
        assert err and "PermissionError" in out or "Operation not permitted" in out, f
    out, err = run_python("print(sum(range(10)))")
    assert not err and out.strip() == "45"


def test_level2_prompt_and_mock():
    from harness.prompt import system_prompt, task_message
    p2 = system_prompt(2)
    assert "balance in-the-money" not in p2 and "Watch the unit" not in p2 and "n x (offer - strike)" not in p2
    assert "10-Q" in task_message("X", "2025-12-31", 1.0, 2)
    g2 = json.load(open(os.path.join(ROOT, "data", "gold", "l2_gold.json")))
    i2 = json.load(open(os.path.join(ROOT, "data", "gold", "l2_inputs.json")))
    for t in ["TNDM", "LMAT"]:
        files = sorted(os.listdir(os.path.join(ROOT, "data", "task_files_l2", t)))
        assert "05_subsequent_10q_excerpt.md" in files
        tr = run_task(MockClient(g2[t], files), t, i2[t]["period_end"], i2[t]["period_close"],
                      os.path.join(ROOT, "data", "task_files_l2", t), level=2)
        assert tr["termination"] == "answered" and grade(tr["answer"], g2[t])["strict"]
        assert not grade(GOLD[t], g2[t])["strict"], "L1 answer must fail on perturbed L2"


def test_level3_prompt_and_mock():
    from harness.prompt import system_prompt, task_message
    p3 = system_prompt(3)
    assert "Valuation date" in p3 and "operating lease liabilities" in p3 and "cover page" in p3
    assert "10-Q balance sheet date" in task_message("X", "2026-03-31", 1.0, 3)
    assert "excerpt files" in system_prompt(1) and "excerpt files" in system_prompt(2)
    g3 = json.load(open(os.path.join(ROOT, "data", "gold", "l3_gold.json")))
    i3 = json.load(open(os.path.join(ROOT, "data", "gold", "l3_inputs.json")))
    for t in g3:
        d = os.path.join(ROOT, "data", "task_files_l3", t)
        files = sorted(os.listdir(d))
        assert len(files) == 5 and files[-1].startswith("05_10q")
        tr = run_task(MockClient(g3[t], files), t, i3[t]["period_end"], i3[t]["period_close"], d, level=3)
        assert tr["termination"] == "answered" and grade(tr["answer"], g3[t])["strict"]
        assert not grade(GOLD[t], g3[t])["strict"], "year-end (L1) answer must fail at the 10-Q date"


def test_level4_grader():
    from harness.grader import grade_l4
    tasks = json.load(open(os.path.join(ROOT, "data", "gold", "l4_tasks.json")))
    words = {"S1": ["included in cash", "excluded from cash"], "S2": ["excluded from debt", "included in debt"],
             "S3": ["included marketable securities", "cash and equivalents only"], "S4": ["net share settlement", "if-converted method"]}
    topic = {"S1": "deferred compensation investments", "S2": "operating leases", "S3": "marketable securities", "S4": "convertible notes"}
    for t in tasks:
        assert t["system_prompt"] and t["task_message"] and os.path.isdir(os.path.join(ROOT, "data", "task_files_l4", t["id"]))
        assert not any(re.search(r"gold|answer|inputs", f) for f in t["files"])
        for i, acc in enumerate(t["accepted"]):
            ans = dict(acc["answer"], status=t["status"][0], missing_inputs=[])
            ans["assumptions"] = [{"item": topic[t["id"]], "choice": words[t["id"]][i], "source": "x"}] if t["id"] in words else []
            g = grade_l4(ans, t)
            assert g["strict"], (t["id"], i, g["wrong_fields"], g["status"], g["declared_variant"])
            if t["id"] in words:  # right numbers but no declaration -> fail; declaring the other variant -> fail
                assert not grade_l4(dict(ans, assumptions=[]), t)["strict"]
                assert not grade_l4(dict(ans, assumptions=[{"item": topic[t["id"]], "choice": words[t["id"]][1 - i]}]), t)["strict"]
            assert not grade_l4(dict(ans, status="BOGUS"), t)["strict"]
    by = {t["id"]: t for t in tasks}
    # missing-data task: computing a number where null is required fails
    m1 = dict(by["M1"]["accepted"][0]["answer"], status="COMPUTED", ev_musd=13438.04)
    assert not grade_l4(m1, by["M1"])["strict"]
    # habit task: the habitual (L1) answer fails
    assert not grade_l4(dict(GOLD["GH"], status="COMPUTED", assumptions=[]), by["H1"])["strict"]
    # conflict task: ignoring the 8-K fails even though EV is close
    from compute_gold import compute
    l1 = json.load(open(os.path.join(ROOT, "data", "gold", "inputs.json")))
    ign = compute(dict(l1["TNDM"], period_close=21.14))
    assert not grade_l4(dict(ign, status="COMPUTED", assumptions=[]), by["C1"])["strict"]


def test_lbo5_matches_answer_key():
    """Level 5 hard LBO solver reproduces the answer key: yearly net debt, preferred payoff, IRR, and the full sensitivity grid."""
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
    from lbo5_solver import Case5, solve5
    s = solve5(Case5())
    assert round(s["fdso"], 1) == 313.3 and round(s["ev"]) == 5060
    rows = s["rows"]
    assert [round(r["net_debt"]) for r in rows] == [2031, 1903, 3135, 2842, 2496]
    assert [round(r["pref_value"]) for r in rows] == [648, 700, 1133, 1383, 1645]
    assert [round(r["implied_price"], 2) for r in rows[2:]] == [22.66, 27.67, 32.91]
    assert [round(r["pref_xirr"] * 100, 1) for r in rows] == [8.0, 8.0, 23.6, 23.2, 22.3]
    key = {0.10: [21.0, 22.2, 23.4, 24.6, 25.7], 0.30: [19.1, 20.3, 21.5, 22.6, 23.7]}
    for p, row in key.items():
        for m, k in zip([12.5, 13, 13.5, 14, 14.5], row):
            r = solve5(Case5(premium=p, exit_mult=m, common_price=10 * (1 + p)))["rows"][-1]
            assert abs(round(r["pref_irr"] * 100, 1) - k) < 0.051 or abs(round(r["pref_xirr"] * 100, 1) - k) < 0.051


def test_level5_grader():
    from harness.grader import grade_l5, L5_KEYS
    tasks = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", "l5_tasks.json")))}

    def ans_from(g, irr_idx=1):
        a = {k: (v[irr_idx] if isinstance(v, list) and k.endswith("_pct") else v[0] if isinstance(v, list) else v) for k, v in g.items()}
        a["net_debt_musd"] = {y: (None if v == "any" else round(v, 1)) for y, v in g["net_debt_musd"].items()}
        return a
    for tid, t in tasks.items():
        for acc in t["accepted"]:
            for k in (0, 1):  # whole-year or XIRR both pass
                assert grade_l5(ans_from(acc["answer"], k), t)["strict"], (tid, acc["name"])
    a = ans_from(tasks["L5-A"]["accepted"][0]["answer"])
    assert not grade_l5(dict(a, pref_irr_5y_pct=a["pref_irr_5y_pct"] + 0.5), t := tasks["L5-A"])["strict"]
    assert not grade_l5(dict(a, net_debt_musd=dict(a["net_debt_musd"], **{"2024": a["net_debt_musd"]["2024"] * 1.02})), t)["strict"]
    b = ans_from(tasks["L5-B"]["accepted"][0]["answer"])
    assert not grade_l5(dict(b, pref_converts_2025=True), tasks["L5-B"])["strict"]
    c = ans_from(tasks["L5-C"]["accepted"][0]["answer"])
    assert grade_l5(dict(c, funding_shortfall_musd=331.9), tasks["L5-C"])["strict"]          # annual-net definition also accepted
    assert not grade_l5(dict(c, status="COMPUTED"), tasks["L5-C"])["strict"]                  # ignoring the shortfall fails
    assert not grade_l5(dict(c, pref_irr_5y_pct=17.7), tasks["L5-C"])["strict"]               # computing returns anyway fails
    txt = "done\n```json\n" + json.dumps(a) + "\n```"
    assert parse_answer(txt, L5_KEYS)[0]["entry_ev_musd"] == a["entry_ev_musd"]


if __name__ == "__main__":
    fns = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for f in fns:
        f()
        print("ok", f.__name__)
    print(len(fns), "tests passed")
