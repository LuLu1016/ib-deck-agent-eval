"""Run models x tickers x repeats, grade, append to results/<tag>/runs.jsonl. Resumable. Hard cost cap.

Example: .venv/bin/python scripts/run_eval.py --group dry_run --tickers LMAT --runs 1 --tag dry --max-cost 0
"""
import argparse, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from harness.agent import OpenRouterClient, run_task
from harness.grader import grade, grade_l4, grade_l5, L5_KEYS

ap = argparse.ArgumentParser()
ap.add_argument("--group", default="main", help="key in config/models.json, or comma list of model ids")
ap.add_argument("--tickers", default="all")
ap.add_argument("--runs", type=int, default=3)
ap.add_argument("--tag", required=True)
ap.add_argument("--max-cost", type=float, required=True, help="stop launching new runs once spent >= this ($)")
ap.add_argument("--workers", type=int, default=6)
ap.add_argument("--level", type=int, default=1, choices=[1, 2, 3, 4, 5])
a = ap.parse_args()

cfg = json.load(open(os.path.join(ROOT, "config", "models.json")))
models = cfg[a.group] if a.group in cfg else [{"label": m, "id": m} for m in a.group.split(",")]
pre = "" if a.level == 1 else f"l{a.level}_"
if a.level in (4, 5):  # --tickers are task ids (M1, L5-A, ...); each task carries its own prompt and accepted answers
    inputs = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", f"l{a.level}_tasks.json")))}
    gold = inputs
else:
    inputs = json.load(open(os.path.join(ROOT, "data", "gold", f"{pre}inputs.json")))
    gold = json.load(open(os.path.join(ROOT, "data", "gold", f"{pre}gold.json")))
TASKDIR = os.path.join(ROOT, "data", "task_files" if a.level == 1 else f"task_files_l{a.level}")
pol = json.load(open(os.path.join(ROOT, "config", "policy.json")))
if a.tickers == "all":
    tickers = list(inputs) if a.level in (4, 5) else pol["companies"]["tech"] + pol["companies"]["health"]
else:
    tickers = a.tickers.split(",")

out_dir = os.path.join(ROOT, "results", a.tag)
os.makedirs(out_dir, exist_ok=True)
runs_path = os.path.join(out_dir, "runs.jsonl")
done = set()
spent = 0.0
if os.path.exists(runs_path):
    for line in open(runs_path):
        r = json.loads(line)
        spent += r["cost"]
        if r["termination"] != "api_error":
            done.add((r["model"], r["ticker"], r["run"]))
lock = threading.Lock()
jobs = [(m, t, i) for i in range(1, a.runs + 1) for t in tickers for m in models if (m["id"], t, i) not in done]
print(f"{len(jobs)} runs to do, already spent ${spent:.4f} in this tag, cap ${a.max_cost}")


def work(m, t, i):
    global spent
    with lock:
        if spent >= a.max_cost and a.max_cost > 0 or (a.max_cost == 0 and spent > 0):
            return None
    c = inputs[t]
    safe = m["id"].replace("/", "__").replace(":", "_")
    tr = run_task(OpenRouterClient(m["id"], extra={"provider": m["provider"]} if m.get("provider") else None), t, c["period_end"], c["period_close"],
                  os.path.join(TASKDIR, t), os.path.join(out_dir, "traj", safe, f"{t}_r{i}.json"), level=a.level,
                  sys_prompt=c.get("system_prompt"), user_msg=c.get("task_message"),
                  answer_keys=L5_KEYS if a.level == 5 else None)
    if a.level == 5:
        g = grade_l5(tr["answer"], c)
        g.update(lenient=g["headline_ok"], root_cause=None, self_consistent=None, missing_inputs=[], fields=g["checks"])
    elif a.level == 4:
        g = grade_l4(tr["answer"], c)
        g.update(lenient=g["fields"]["ev_musd"]["ok"], root_cause=None, self_consistent=None,
                 missing_inputs=(tr["answer"] or {}).get("missing_inputs") or [])
    else:
        g = grade(tr["answer"], gold[t])
    row = {"level": a.level, "model": m["id"], "label": m["label"], "ticker": t, "run": i, "termination": tr["termination"],
           "strict": g["strict"], "lenient": g["lenient"], "n_ok": g["n_ok"], "wrong_fields": g["wrong_fields"],
           "root_cause": g["root_cause"], "fields": g["fields"], "self_consistent": g["self_consistent"],
           "missing_inputs": g["missing_inputs"],
           **({k: g[k] for k in ("variant_name", "status", "status_ok", "fields_ok", "declared_variant", "declared_ok")} if a.level == 4 else {}),
           **({"variant_name": g["variant_name"], "status": g["status"], "headline_ok": g["headline_ok"], "answer": tr["answer"]} if a.level == 5 else {}),
           "assumptions": (tr["answer"] or {}).get("assumptions") if a.level >= 4 else None, "steps": tr["n_steps"], "seconds": tr["seconds"],
           "files_read": tr["files_read"], "reminders": tr["reminders"], "error": tr.get("error"),
           "providers": sorted({str((s.get("meta") or {}).get("provider")) for s in tr["steps"]}),
           **{k: tr["usage"][k] for k in ("prompt", "completion", "reasoning", "cached")}, "cost": tr["usage"]["cost"],
           "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    with lock:
        spent += row["cost"]
        open(runs_path, "a").write(json.dumps(row) + "\n")
    return row


with ThreadPoolExecutor(a.workers) as ex:
    futs = [ex.submit(work, *j) for j in jobs]
    for f in as_completed(futs):
        r = f.result()
        if r:
            print(f"{r['label']:22s} {r['ticker']:5s} r{r['run']} {r['termination']:9s} strict={int(r['strict'])} "
                  f"ok={r['n_ok']}/{15 if a.level == 5 else 9} " + (f"var={r.get('variant_name')!r} status={r.get('status')} decl_ok={r.get('declared_ok')} " if a.level == 4 else "") + f"steps={r['steps']:2d} {r['seconds']:6.1f}s ${r['cost']:.4f} root={r['root_cause']}"
                  + (f" ERR={r['error'][:120]}" if r.get("error") else ""), flush=True)
print(f"total spent in tag {a.tag}: ${spent:.4f}")
