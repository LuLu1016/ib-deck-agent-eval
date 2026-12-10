"""Regrade saved trajectories against the current gold (offline, no API). Rewrites results/<tag>/runs.jsonl grading fields."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from harness.grader import grade
tag = sys.argv[1]
path = os.path.join(ROOT, "results", tag, "runs.jsonl")
rows = [json.loads(l) for l in open(path)]
changed = 0
for r in rows:
    pre = f"l{r['level']}_" if r.get("level", 1) > 1 else ""
    gold = json.load(open(os.path.join(ROOT, "data", "gold", f"{pre}gold.json")))
    safe = r["model"].replace("/", "__").replace(":", "_")
    tp = os.path.join(ROOT, "results", tag, "traj", safe, f"{r['ticker']}_r{r['run']}.json")
    if not os.path.exists(tp):
        continue
    g = grade(json.load(open(tp)).get("answer"), gold[r["ticker"]])
    if g["strict"] != r["strict"]:
        changed += 1
    r.update(strict=g["strict"], lenient=g["lenient"], n_ok=g["n_ok"], wrong_fields=g["wrong_fields"],
             root_cause=g["root_cause"], fields=g["fields"])
open(path, "w").write("".join(json.dumps(r) + "\n" for r in rows))
print(f"{tag}: {len(rows)} runs regraded, {changed} changed strict result")
