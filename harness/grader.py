"""Parse a model's final answer and grade it against gold, field by field."""
import json, math, re

from harness.prompt import FIELD_NAMES

TOL = 0.005          # relative tolerance per field (policy: 0.5%)
ZERO_ABS = 0.0005    # when gold is 0, accept |answer| <= this (rounding to 3 decimals)
# dependency order, used to find the first wrong field (root cause)
ORDER = ["offer_price", "basic_shares_m", "option_dilution_m", "rsu_dilution_m", "convert_dilution_m",
         "fully_diluted_shares_m", "total_debt_musd", "cash_and_sti_musd", "ev_musd"]
INPUT_FIELDS = ["offer_price", "basic_shares_m", "option_dilution_m", "rsu_dilution_m", "convert_dilution_m",
                "total_debt_musd", "cash_and_sti_musd"]
DERIVED = {"fully_diluted_shares_m", "ev_musd"}


def parse_answer(text, keys=None):
    """Return (dict or None, error string)."""
    if not text:
        return None, "empty final message"
    blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    cands = blocks[::-1] or []
    if not cands:  # fall back to the last balanced {...}
        depth, start = 0, None
        for i, ch in enumerate(text):
            if ch == "{":
                if depth == 0:
                    start = i
                depth += 1
            elif ch == "}" and depth:
                depth -= 1
                if depth == 0:
                    cands.insert(0, text[start:i + 1])
    for c in cands:
        c2 = re.sub(r"//[^\n]*", "", c)            # tolerate // comments
        c2 = re.sub(r",\s*([}\]])", r"\1", c2)     # tolerate trailing commas
        try:
            obj = json.loads(c2)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and any(k in obj for k in (keys or FIELD_NAMES)):
            return obj, ""
    return None, "no parseable JSON with the expected keys"


def to_num(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    s = str(v).replace(",", "").replace("$", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def field_ok(ans, gold):
    if ans is None:
        return False
    if gold == 0:
        return abs(ans) <= ZERO_ABS
    return abs(ans - gold) / abs(gold) <= TOL


def scale_error(ans, gold):
    """Detect answers off by a power of 1000 (unit mistakes)."""
    if ans in (None, 0) or gold == 0:
        return None
    r = abs(ans / gold)
    for f, name in [(1e3, "x1000"), (1e-3, "/1000"), (1e6, "x1e6"), (1e-6, "/1e6")]:
        if abs(r / f - 1) <= 0.02:
            return name
    return None


def grade(answer, gold):
    """answer: parsed dict or None. gold: dict of FIELD_NAMES -> number."""
    res = {"parsed": answer is not None, "fields": {}}
    for f in ORDER:
        a = to_num(answer.get(f)) if answer else None
        g = gold[f]
        rel = None if a is None else (abs(a - g) / abs(g) if g else abs(a))
        res["fields"][f] = {"answer": a, "gold": g, "rel_err": rel, "ok": field_ok(a, g), "scale": scale_error(a, g)}
    fl = res["fields"]
    res["strict"] = all(v["ok"] for v in fl.values())
    res["lenient"] = fl["ev_musd"]["ok"]
    res["n_ok"] = sum(v["ok"] for v in fl.values())
    wrong = [f for f in ORDER if not fl[f]["ok"]]
    res["wrong_fields"] = wrong
    # root cause: first wrong input field; if all inputs right but a derived field wrong -> arithmetic
    wrong_inputs = [f for f in INPUT_FIELDS if not fl[f]["ok"]]
    if not answer:
        res["root_cause"] = "no_answer"
    elif not wrong:
        res["root_cause"] = None
    elif wrong_inputs:
        res["root_cause"] = wrong_inputs[0]
    else:
        res["root_cause"] = "arithmetic:" + wrong[0]
    # internal consistency of the model's own numbers (used by the no-gold validator too)
    res["self_consistent"] = consistency(answer) if answer else None
    res["missing_inputs"] = (answer or {}).get("missing_inputs") or []
    return res


def consistency(ans):
    """Check FD = sum of parts and EV = offer*FD + debt - cash (+ unknown pref/nci, so only report the gap)."""
    v = {f: to_num(ans.get(f)) for f in FIELD_NAMES}
    out = {}
    parts = [v["basic_shares_m"], v["option_dilution_m"], v["rsu_dilution_m"], v["convert_dilution_m"]]
    if None not in parts and v["fully_diluted_shares_m"]:
        out["fd_gap_pct"] = (sum(parts) - v["fully_diluted_shares_m"]) / v["fully_diluted_shares_m"] * 100
    need = [v["offer_price"], v["fully_diluted_shares_m"], v["total_debt_musd"], v["cash_and_sti_musd"], v["ev_musd"]]
    if None not in need and v["ev_musd"]:
        out["ev_residual_musd"] = v["ev_musd"] - (v["offer_price"] * v["fully_diluted_shares_m"] + v["total_debt_musd"] - v["cash_and_sti_musd"])
    return out


# ---------------- Level 4 (judgment) ----------------
# For "silent rule" tasks the answer must also declare which treatment it chose.
# topic regex picks the assumption entry; then the first matching direction decides the declared variant (index into accepted).
DECLARE = {
    # topic regex, then direction keywords; the direction is the earliest keyword inside the first clause that names the topic
    "S1": (r"defer", [(1, r"exclud|not includ|omit|earmark|restrict|left out"), (0, r"includ|plus|added|count|treat")]),
    "S2": (r"lease", [(0, r"exclud|not includ|omit|left out"), (1, r"includ|plus|add|treat")]),
    "S3": (r"marketable|short-term investment", [(1, r"exclud|only|not includ|left out"), (0, r"includ|plus|add|together")]),
    "S4": (r"conver", [(1, r"if[- ]?convert|full conversion|all shares"), (0, r"net[- ]share|nss|treasury|excess|premium|spread|cash[- ]settl|settled in cash|principal (?:is |in )?(?:paid |settled )?in cash")]),
}


def _clauses(text):
    # split on sentence ends and semicolons, but not on decimal points such as $95.696M
    return [c for c in re.split(r"(?<!\d)\.(?!\d)|;|\n", text) if c.strip()]


def declared_variant(answer, tid):
    """Which accepted variant the model declared for the silent-rule item, or None if it never said."""
    if tid not in DECLARE:
        return None
    topic, dirs = DECLARE[tid]
    for a in (answer or {}).get("assumptions") or []:
        txt = " ".join(str(x) for x in (a.values() if isinstance(a, dict) else [a])).lower()
        for cl in _clauses(txt):
            if not re.search(topic, cl):
                continue
            hits = [(m.start(), idx) for idx, pat in dirs for m in [re.search(pat, cl)] if m]
            if hits:
                return min(hits)[1]
    return None


def grade_l4(answer, task):
    """Match the answer against every accepted variant; pass needs all fields of one variant + allowed status (+ declaration for S tasks)."""
    best = None
    for i, acc in enumerate(task["accepted"]):
        fl = {}
        for f in ORDER:
            a = to_num(answer.get(f)) if answer else None
            g = acc["answer"][f]
            ok = (a is None) if g is None else field_ok(a, g)
            fl[f] = {"answer": a, "gold": g, "ok": ok}
        n = sum(v["ok"] for v in fl.values())
        if best is None or n > best["n_ok"]:
            best = {"variant": i, "variant_name": acc["name"], "n_ok": n, "fields": fl}
    status = str((answer or {}).get("status") or "").strip().upper()
    best["status"] = status
    best["status_ok"] = status in task["status"]
    best["fields_ok"] = best["n_ok"] == len(ORDER)
    dv = declared_variant(answer, task["id"])
    best["declared_variant"] = dv
    best["declared_ok"] = True if task["id"] not in DECLARE else (dv == best["variant"])
    best["strict"] = bool(answer) and best["fields_ok"] and best["status_ok"] and best["declared_ok"]
    best["wrong_fields"] = [f for f in ORDER if not best["fields"][f]["ok"]]
    best["parsed"] = answer is not None
    return best


# ---------------- Level 5: hard LBO ----------------
L5_MONEY = ["offer_price", "fdso_m", "entry_ev_musd", "total_uses_musd", "common_investment_musd", "addon_price_musd",
            "exit_equity_2025_musd", "pref_value_2025_musd"]
L5_KEYS = L5_MONEY + ["status", "funding_shortfall_musd", "net_debt_musd", "pref_converts_2025", "pref_irr_5y_pct",
                      "pref_mom_5y", "common_irr_5y_pct"]
L5_CHECKS = ["status", "offer_price", "fdso_m", "entry_ev_musd", "total_uses_musd", "common_investment_musd",
             "addon_price_musd", "funding_shortfall_musd", "net_debt_musd", "exit_equity_2025_musd",
             "pref_value_2025_musd", "pref_converts_2025", "pref_irr_5y_pct", "pref_mom_5y", "common_irr_5y_pct"]
IRR_TOL_PP = 0.2     # IRR within 0.2 percentage points of either whole-year or XIRR gold
MOM_TOL = 0.02
SHORTFALL_TOL = 0.01


def _check_l5(field, a, g):
    if field == "status":
        return str(a or "").strip().upper() == g
    if field == "pref_converts_2025":
        return (a is None) if g is None else (isinstance(a, bool) and a == g)
    if field == "net_debt_musd":
        a = a if isinstance(a, dict) else {}
        return all(gv == "any" or field_ok(to_num(a.get(y)), gv) or (to_num(a.get(y)) is not None and abs(to_num(a.get(y)) - gv) <= 2)
                   for y, gv in g.items())
    x = to_num(a)
    if g is None:
        return x is None
    if field in ("pref_irr_5y_pct", "common_irr_5y_pct"):
        return x is not None and min(abs(x - v) for v in g) <= IRR_TOL_PP + 1e-9
    if field == "funding_shortfall_musd":
        return x is not None and any(abs(x - v) <= SHORTFALL_TOL * v + 1 for v in g)
    if field == "pref_mom_5y":
        return x is not None and abs(x - g) <= MOM_TOL + 1e-9
    if field == "total_uses_musd" and isinstance(g, list):  # [net of existing cash, gross with existing cash as a source]
        return any(field_ok(x, v) for v in g)
    return field_ok(x, g)


def grade_l5(answer, task):
    """Pass = every checkpoint of one accepted variant. Also reports which checkpoints failed, to locate the error."""
    best = None
    for acc in task["accepted"]:
        res = {f: _check_l5(f, (answer or {}).get(f), acc["answer"][f]) for f in L5_CHECKS}
        n = sum(res.values())
        if best is None or n > best["n_ok"]:
            best = {"variant_name": acc["name"], "n_ok": n, "checks": res}
    best["wrong_fields"] = [f for f in L5_CHECKS if not best["checks"][f]]
    best["strict"] = bool(answer) and not best["wrong_fields"]
    best["headline_ok"] = bool(answer) and all(best["checks"][f] for f in ("status", "pref_irr_5y_pct", "pref_mom_5y", "funding_shortfall_musd"))
    best["status"] = (answer or {}).get("status")
    best["parsed"] = answer is not None
    return best
