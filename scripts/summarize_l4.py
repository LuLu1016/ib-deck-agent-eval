"""Summarize a Level 4 results tag: task x model matrix, accuracy by type and model, cost, why each failure failed.

Usage: .venv/bin/python scripts/summarize_l4.py l4_pass1
"""
import collections, json, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
tag = sys.argv[1]
rows = [json.loads(l) for l in open(R / "results" / tag / "runs.jsonl")]
rows = [r for r in rows if r["termination"] != "api_error"]
tasks = {t["id"]: t for t in json.loads((R / "data/gold/l4_tasks.json").read_text())}
order = list(tasks)
models = list(dict.fromkeys(r["label"] for r in rows))
short = {m: m.split()[0] for m in models}


def why(r):
    if r["termination"] != "answered":
        return r["termination"]
    bits = []
    if not r.get("status_ok"):
        bits.append(f"status={r.get('status') or '-'}")
    if not r.get("fields_ok"):
        bits.append("fields:" + ",".join(f.replace("_musd", "").replace("_m", "") for f in r["wrong_fields"][:3]))
    if not r.get("declared_ok"):
        bits.append("no/wrong declaration")
    return "; ".join(bits)


cell = collections.defaultdict(list)
for r in rows:
    cell[(r["ticker"], r["label"])].append(r)

print("| task | type | " + " | ".join(short[m] for m in models) + " |")
print("|---|---|" + "---|" * len(models))
for t in order:
    out = []
    for m in models:
        rs = cell.get((t, m), [])
        if not rs:
            out.append("-")
            continue
        k = sum(r["strict"] for r in rs)
        out.append(f"{k}/{len(rs)}" + ("" if k == len(rs) else f" ({why([r for r in rs if not r['strict']][0])})"))
    print(f"| {t} {tasks[t]['ticker']} | {tasks[t]['type']} | " + " | ".join(out) + " |")

scored = [r for r in rows if tasks[r["ticker"]]["type"] != "pilot"]
print("\naccuracy on scored tasks (excl. pilot):")
for m in models:
    rs = [r for r in scored if r["label"] == m]
    n, k = len(rs), sum(r["strict"] for r in rs)
    cost = sum(r["cost"] for r in rows if r["label"] == m)
    secs = sum(r["seconds"] for r in rs) / max(n, 1)
    print(f"  {m:22} {k}/{n} = {k / max(n, 1):.0%}   cost ${cost:.3f}   per success ${cost / k if k else float('nan'):.3f}   avg {secs:.0f}s")
tot_k, tot_n = sum(r["strict"] for r in scored), len(scored)
print(f"  ALL {tot_k}/{tot_n} = {tot_k / max(tot_n, 1):.0%}")
print("\nby type:")
for ty in ["missing", "conflict", "silent", "habit", "pilot"]:
    rs = [r for r in rows if tasks[r["ticker"]]["type"] == ty]
    if rs:
        print(f"  {ty:9} {sum(r['strict'] for r in rs)}/{len(rs)}")
print(f"\ntotal cost in tag: ${sum(r['cost'] for r in json.loads('[' + ','.join(open(R / 'results' / tag / 'runs.jsonl')) + ']')):.3f}")
