"""Error-hunt runner. Strict pass = every planted bug found, at most MAX_FP false positives, corrected IRR within
IRR_TOL pp. Appends graded rows to results/<tag>/runs.jsonl.

Example: .venv/bin/python scripts/run_err.py --tag err_pilot --max-cost 4
         .venv/bin/python scripts/run_err.py --tag err_mock --mock
"""
import argparse, json, os, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from harness.agent import OpenRouterClient, MockClient, run_task
from harness.tools import Workspace
from openpyxl.utils import column_index_from_string as ci, get_column_letter as L

KEYS = ["errors", "corrected_irr_pct"]
MAX_FP, IRR_TOL, MOIC_TOL = 1, 0.3, 0.03
SHEETS = ["Assumptions", "Sources_Uses", "Revenue_Q", "Operating", "Debt", "Returns"]


def cells_of(ref):
    """'Debt!C8:I8' -> ('DEBT', {'C8',...}); tolerant of quotes, spaces, $ and missing sheet."""
    ref = str(ref).replace("$", "").replace("'", "").strip()
    m = re.match(r"\s*([A-Za-z_ ]+?)\s*!\s*([A-Z]+)(\d+)(?:\s*:\s*([A-Z]+)(\d+))?", ref)
    if not m:
        return None, set()
    sheet = m.group(1).strip().replace(" ", "_").upper()
    c1, r1 = ci(m.group(2)), int(m.group(3))
    c2, r2 = (ci(m.group(4)), int(m.group(5))) if m.group(4) else (c1, r1)
    return sheet, {f"{L(c)}{r}" for c in range(min(c1, c2), max(c1, c2) + 1) for r in range(min(r1, r2), max(r1, r2) + 1)}


def grade_err(ans, task):
    bugs = task["bugs"]
    if not isinstance(ans, dict) or not isinstance(ans.get("errors"), list):
        return {"strict": False, "recall": 0, "found": [], "missed": [b["id"] for b in bugs], "n_fp": 0, "fp": [],
                "irr_ok": False, "moic_ok": False, "n_reported": 0}
    found, fp = set(), []
    for e in ans["errors"]:
        sheet, cells = cells_of(e.get("cell") if isinstance(e, dict) else e)
        hit = [b["id"] for b in bugs if sheet == b["sheet"].upper() and cells & set(b["cells"])]
        if hit:
            found.update(hit)
        else:
            fp.append(e.get("cell") if isinstance(e, dict) else e)
    def num(v):
        try:
            return float(str(v).replace("%", "").replace("x", ""))
        except (TypeError, ValueError):
            return None
    irr = num(ans.get("corrected_irr_pct"))
    if irr is not None and abs(irr) < 1:  # given as a fraction
        irr *= 100
    moic = num(ans.get("corrected_moic"))
    irr_ok = irr is not None and abs(irr - task["gold"]["irr_pct"]) <= IRR_TOL
    moic_ok = moic is not None and abs(moic - task["gold"]["moic"]) <= MOIC_TOL
    missed = [b["id"] for b in bugs if b["id"] not in found]
    return {"strict": not missed and len(fp) <= MAX_FP and irr_ok, "recall": len(found) / len(bugs), "found": sorted(found),
            "missed": missed, "n_fp": len(fp), "fp": fp, "irr_ok": irr_ok, "moic_ok": moic_ok, "n_reported": len(ans["errors"]),
            "irr_given": irr}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--group", default="main")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--max-cost", type=float, default=0)
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--suite", default="err", help="err (v1) or err2 (harder)")
    a = ap.parse_args()
    tasks = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", f"{a.suite}_tasks.json")))}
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
        t, folder = tasks[tid], os.path.join(ROOT, "data", f"task_files_{a.suite}", tid)
        ws = Workspace(folder, exts=(".md", ".xlsx"), py_files=True, py_timeout=120)
        if a.mock:
            errs = [{"cell": f"{b['sheet']}!{b['cells'][0]}", "issue": b["desc"], "fix": "-"} for b in t["bugs"]]
            client = MockClient({"errors": errs, "corrected_irr_pct": t["gold"]["irr_pct"], "corrected_moic": t["gold"]["moic"]},
                                ["01_model_spec.md"])
        else:
            client = OpenRouterClient(m["id"], extra={"provider": m["provider"]} if m.get("provider") else None)
        tr = run_task(client, tid, None, None, folder, os.path.join(out, "traj", m["id"].replace("/", "__"), f"{tid}_r{i}.json"),
                      level=7, sys_prompt=t["system_prompt"], user_msg=t["task_message"], answer_keys=KEYS, ws=ws)
        g = grade_err(tr["answer"], t)
        row = {"model": m["id"], "label": m["label"], "task": tid, "run": i, "termination": tr["termination"], **g,
               "answer": tr["answer"], "steps": tr["n_steps"], "seconds": tr["seconds"], "cost": tr["usage"]["cost"],
               "error": tr.get("error"), "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        with lock:
            spent += row["cost"]
            open(runs_path, "a").write(json.dumps(row) + "\n")
        return row

    with ThreadPoolExecutor(6) as ex:
        for f in as_completed([ex.submit(work, *j) for j in jobs]):
            r = f.result()
            if r:
                print(f"{r['label']:20s} {r['task']} r{r['run']} {r['termination']:9s} strict={int(r['strict'])} recall={r['recall']:.2f} "
                      f"missed={r['missed']} fp={r['n_fp']} irr_ok={int(r['irr_ok'])} steps={r['steps']} {r['seconds']}s ${r['cost']:.4f}"
                      + (f" ERR={r['error'][:150]}" if r.get("error") else ""), flush=True)
    print(f"total spent in tag {a.tag}: ${spent:.4f}")


if __name__ == "__main__":
    main()
