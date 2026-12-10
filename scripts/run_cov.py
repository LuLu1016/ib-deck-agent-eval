"""Covenant task runner (text only, all five main models). Appends graded rows to results/<tag>/runs.jsonl.

Example: .venv/bin/python scripts/run_cov.py --tag cov_pilot --max-cost 3
         .venv/bin/python scripts/run_cov.py --tag cov_mock --mock
"""
import argparse, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from harness.agent import OpenRouterClient, MockClient, run_task

FIELDS = ["consolidated_ebitda_musd", "total_net_debt_musd", "net_leverage_x", "covenant_tested", "covenant_max_x",
          "cure_needed_musd", "cure_permitted", "new_notes_basket", "general_basket_remaining_musd", "status"]
HEADLINE = ["status", "new_notes_basket", "covenant_tested"]


def _num(v):
    try:
        return float(str(v).replace(",", "").replace("x", "").replace("$", ""))
    except (TypeError, ValueError):
        return None


def _bool(v):
    if isinstance(v, bool) or v is None:
        return v
    s = str(v).strip().lower()
    return True if s == "true" else False if s == "false" else None if s in ("null", "none", "n/a") else "bad"


def check(k, v, gold):
    g = gold[k]
    if k in ("consolidated_ebitda_musd", "total_net_debt_musd"):
        x = _num(v); return x is not None and abs(x - g) <= max(1.0, 0.005 * abs(g))
    if k == "net_leverage_x":
        x = _num(v); return x is not None and abs(x - g) <= 0.02
    if k == "general_basket_remaining_musd":
        x = _num(v); return x is not None and abs(x - g) <= 1.5
    if k == "covenant_max_x":  # when the covenant does not apply, either reading of "would apply" is accepted
        x = _num(v); ok = {g} if gold["covenant_tested"] else {4.5, 5.0}
        return x is not None and any(abs(x - o) <= 0.005 for o in ok)
    if k == "cure_needed_musd":
        x = _num(v) if v is not None else 0.0
        return x is not None and abs(x - g) <= max(0.5, 0.02 * g)
    if k == "cure_permitted":
        b = _bool(v); return b == g if g is not None else b in (None, False, True) and b != "bad"  # no failure: any value
    if k == "covenant_tested":
        return _bool(v) == g
    return str(v).strip().upper() == str(g).upper() if k == "status" else str(v).strip().lower() == g


def grade_cov(ans, task):
    gold = task["gold"]
    if not isinstance(ans, dict):
        return {"strict": False, "headline_ok": False, "n_ok": 0, "n_total": len(FIELDS), "wrong_fields": ["no_answer"], "fields": {}}
    f = {k: check(k, ans.get(k), gold) for k in FIELDS}
    return {"strict": all(f.values()), "headline_ok": all(f[k] for k in HEADLINE), "n_ok": sum(f.values()),
            "n_total": len(FIELDS), "wrong_fields": [k for k, ok in f.items() if not ok], "fields": f}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--group", default="main")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--max-cost", type=float, default=0)
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    tasks = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", "cov_tasks.json")))}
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
        t, folder = tasks[tid], os.path.join(ROOT, "data", "task_files_cov", tid)
        if a.mock:
            client = MockClient({k: t["gold"][k] for k in FIELDS}, ["01_credit_agreement.md"])
        else:
            client = OpenRouterClient(m["id"], extra={"provider": m["provider"]} if m.get("provider") else None)
        tr = run_task(client, tid, None, None, folder, os.path.join(out, "traj", m["id"].replace("/", "__"), f"{tid}_r{i}.json"),
                      level=6, sys_prompt=t["system_prompt"], user_msg=t["task_message"], answer_keys=FIELDS)
        g = grade_cov(tr["answer"], t)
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
                print(f"{r['label']:20s} {r['task']} r{r['run']} {r['termination']:9s} strict={int(r['strict'])} head={int(r['headline_ok'])} "
                      f"ok={r['n_ok']}/{r['n_total']} wrong={r['wrong_fields']} steps={r['steps']} {r['seconds']}s ${r['cost']:.4f}"
                      + (f" ERR={r['error'][:150]}" if r.get("error") else ""), flush=True)
    print(f"total spent in tag {a.tag}: ${spent:.4f}")


if __name__ == "__main__":
    main()
