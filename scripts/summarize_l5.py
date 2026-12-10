"""Summarize a Level 5 tag: task x model matrix with failed checkpoints, accuracy, cost, latency.
Usage: .venv/bin/python scripts/summarize_l5.py l5_pass1
"""
import json, os, sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tag = sys.argv[1]
rows = [json.loads(l) for l in open(os.path.join(ROOT, "results", tag, "runs.jsonl"))]
latest = {}
for r in rows:  # an api_error row is superseded by a later retry of the same (model, task, run)
    latest[(r["model"], r["ticker"], r["run"])] = r
cost_all = sum(r["cost"] for r in rows)
rows = list(latest.values())
tasks = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", "l5_tasks.json")))}
labels = list(dict.fromkeys(r["label"] for r in rows))
cell = defaultdict(list)
for r in rows:
    cell[(r["ticker"], r["label"])].append(r)

short = {l: l.split()[0] for l in labels}
print("| task | " + " | ".join(short[l] for l in labels) + " |")
print("|---|" + "---|" * len(labels))
for tid in tasks:
    out = []
    for l in labels:
        rs = cell.get((tid, l), [])
        if not rs:
            out.append("-")
            continue
        ok = sum(r["strict"] for r in rs)
        why = "" if ok == len(rs) else " (" + (rs[0]["termination"] if rs[0]["termination"] != "answered" else ",".join(rs[0]["wrong_fields"])) + ")"
        out.append(f"{ok}/{len(rs)}{why}")
    print(f"| {tid} | " + " | ".join(out) + " |")

print("\nscored tasks (excl. pilot L5-0):")
for l in labels:
    rs = [r for r in rows if r["label"] == l and not tasks[r["ticker"]]["pilot"]]
    allr = [r for r in rows if r["label"] == l]
    ok = sum(r["strict"] for r in rs)
    head = sum(bool(r.get("headline_ok")) for r in rs)
    cost = sum(r["cost"] for r in allr)
    secs = sum(r["seconds"] for r in allr) / max(len(allr), 1)
    print(f"  {l:22s} strict {ok}/{len(rs)}  headline {head}/{len(rs)}  cost ${cost:.3f}  avg {secs:.0f}s")
print(f"total cost ${cost_all:.3f} (incl. retried errors), runs {len(rows)}")
