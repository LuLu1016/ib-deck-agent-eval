"""Policy-drift task runner. Appends graded rows to results/<tag>/runs.jsonl.

Example: .venv/bin/python scripts/run_cov.py --tag cov_pilot --max-cost 3
         .venv/bin/python scripts/run_cov.py --tag cov_mock --mock
"""
import argparse, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from harness.agent import OpenRouterClient, MockClient, run_task
from harness.tools import Workspace

KEYS = ["operating_income_musd", "free_cash_flow_musd"]
TOL = 0.2


def grade_drift(ans, task):
    g = task["gold"]
    out = {"strict": False, "n_ok": 0, "n_total": 40, "oi_ok": 0, "fcf_ok": 0, "wrong_quarters": [], "wrong_fields": []}
    if not isinstance(ans, dict):
        out["wrong_fields"] = ["no_answer"]
        return out
    for key, tag in [("operating_income_musd", "oi"), ("free_cash_flow_musd", "fcf")]:
        vals = ans.get(key)
        if not isinstance(vals, list) or len(vals) != 20:
            out["wrong_fields"].append(key + "_shape")
            continue
        for q, v, gv in zip(task["quarters"], vals, g[key]):
            try:
                ok = abs(float(v) - gv) <= TOL
            except (TypeError, ValueError):
                ok = False
            out[f"{tag}_ok"] += ok
            if not ok:
                out["wrong_quarters"].append(f"{tag}:{q}")
    out["n_ok"] = out["oi_ok"] + out["fcf_ok"]
    out["strict"] = out["n_ok"] == 40
    out["wrong_fields"] += out["wrong_quarters"]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--group", default="main")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--max-cost", type=float, default=0)
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    tasks = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", "drift_tasks.json")))}
    ids = list(tasks) if a.tasks == "all" else a.tasks.split(",")
    models = json.load(open(os.path.join(ROOT, "config", "models.json")))[a.group]
    out = os.path.join(ROOT, "results", a.tag)
    os.makedirs(out, exist_ok=True)
    runs_path = os.path.join(out, "runs.jsonl")
    done, spent = set(), 0.0
    if os.path.exists(runs_path):
        for line in open(runs_path):
            r = json.loads(line)
            spent += r["cost"]
            if r["termination"] != "api_error":
                done.add((r["model"], r["task"], r["run"]))
    jobs = [(m, t, i) for i in range(1, a.runs + 1) for t in ids for m in models if (m["id"], t, i) not in done]
    print(f"{len(jobs)} runs, spent so far ${spent:.4f}, cap ${a.max_cost}")
    if not a.mock and a.max_cost <= 0:
        sys.exit("refusing to call paid models without --max-cost")
    lock = threading.Lock()

    def work(m, tid, i):
        nonlocal spent
        with lock:
            if not a.mock and spent >= a.max_cost:
                return None
        t, folder = tasks[tid], os.path.join(ROOT, "data", "task_files_drift", tid)
        if a.mock:
            client = MockClient({k: t["gold"][k] for k in KEYS}, ["report_2025Q1.md"])
        else:
            client = OpenRouterClient(m["id"], extra={"provider": m["provider"]} if m.get("provider") else None)
        tr = run_task(client, tid, None, None, folder, os.path.join(out, "traj", m["id"].replace("/", "__"), f"{tid}_r{i}.json"),
                      level=8, sys_prompt=t["system_prompt"], user_msg=t["task_message"], answer_keys=KEYS,
                      ws=Workspace(folder, exts=(".md",), py_files=True, py_timeout=60), max_steps=40)
        g = grade_drift(tr["answer"], t)
        row = {"model": m["id"], "label": m["label"], "task": tid, "run": i, "termination": tr["termination"], **g,
               "answer": tr["answer"], "files_read": tr["files_read"], "steps": tr["n_steps"], "seconds": tr["seconds"],
               "cost": tr["usage"]["cost"], "error": tr.get("error"), "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        with lock:
            spent += row["cost"]
            open(runs_path, "a").write(json.dumps(row) + "\n")
        return row

    with ThreadPoolExecutor(6) as ex:
        for f in as_completed([ex.submit(work, *j) for j in jobs]):
            r = f.result()
            if r:
                print(f"{r['label']:20s} {r['task']} r{r['run']} {r['termination']:9s} strict={int(r['strict'])} "
                      f"ok={r['n_ok']}/{r['n_total']} wrong={r['wrong_fields']} steps={r['steps']} {r['seconds']}s ${r['cost']:.4f}"
                      + (f" ERR={r['error'][:150]}" if r.get("error") else ""), flush=True)
    print(f"total spent in tag {a.tag}: ${spent:.4f}")


if __name__ == "__main__":
    main()
