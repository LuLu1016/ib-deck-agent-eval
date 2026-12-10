"""Zero-cost preflight before any paid run. Usage: python scripts/preflight.py --level 2
Checks: every gold input number appears verbatim in that company's task files; gold recomputes;
grader passes gold; task files exist and are non-empty; no gold/answer files inside task folders."""
import argparse, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
from compute_gold import compute
from harness.grader import grade

ap = argparse.ArgumentParser(); ap.add_argument("--level", type=int, default=2); a = ap.parse_args()
pre, td = ("", "task_files") if a.level == 1 else (f"l{a.level}_", f"task_files_l{a.level}")
inputs = json.load(open(f"{ROOT}/data/gold/{pre}inputs.json")); gold = json.load(open(f"{ROOT}/data/gold/{pre}gold.json"))
fails, n = [], 0


def forms(x):
    x = float(x); out = set()
    if x == int(x):
        out.add(f"{int(x):,}")
        if x % 1000 == 0: out.add(f"{int(x / 1000):,}")
        if x % 1e5 == 0: out |= {f"{x / 1e6:,.1f}", f"{x / 1e6:,.1f} million"}
    else:
        out |= {f"{x:g}", f"{x:.2f}", f"{x:.4f}"}
    return out


def present(x, text):
    return any(re.search(r"(?<![\d.,])" + re.escape(f) + r"(?![\d,]*\d)", text) for f in forms(x))


for tk, c in inputs.items():
    d = f"{ROOT}/data/{td}/{tk}"
    files = sorted(os.listdir(d))
    assert all(os.path.getsize(f"{d}/{f}") > 500 for f in files), (tk, "empty file")
    assert not any(re.search(r"gold|answer|inputs", f) for f in files), (tk, "leak")
    text = "\n".join(open(f"{d}/{f}").read() for f in files if a.level == 3 or not f.startswith("05"))  # gold must come from the 10-K files
    checks = [("basic", c["basic_shares"]["value"])] if tk not in ("NET", "RBRK") else []
    checks += [("opt_n", r["n"]) for r in c["option_rows"]] + [("opt_k", r["strike"]) for r in c["option_rows"]]
    checks += [("rsu", r["n"]) for r in c["rsu_psu"]]
    checks += [("conv_p", s["principal"]) for s in c["converts"]] + [("conv_rate", s["rate_per_1000"]) for s in c["converts"]]
    checks += [("debt", s["principal"]) for s in c["other_debt"]]
    checks += [(k, c[k]) for k in ("cash", "st_investments", "preferred", "nci") if c[k]]
    for name, v in checks:
        n += 1
        if not present(v, text):
            fails.append((tk, name, v))
    assert compute(c) == gold[tk], (tk, "gold does not recompute")
    assert grade(gold[tk], gold[tk])["strict"], (tk, "grader rejects gold")
print(f"level {a.level}: {n} input checks, {len(fails)} not found verbatim")
for f in fails: print("  MISSING", f)
sys.exit(1 if fails else 0)
