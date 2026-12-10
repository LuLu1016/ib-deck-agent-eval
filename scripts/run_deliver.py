"""Delivery task runner (xlsx + pptx). Appends graded rows to results/<tag>/runs.jsonl.

Example: .venv/bin/python scripts/run_cov.py --tag cov_pilot --max-cost 3
         .venv/bin/python scripts/run_cov.py --tag cov_mock --mock
"""
import argparse, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from harness.agent import OpenRouterClient, MockClient, run_task
from harness.tools import Workspace

from grade_deliver import grade_delivery, grade_workbook
from grade_deck_v2 import grade_deck_v2
from grade_v3 import grade_v3
from grade_energy import grade_energy


def grade_v2(folder, task):
    """Workbook checks as in v1, deck checked rule by rule against the strict spec."""
    wb = grade_workbook(os.path.join(folder, "valuation_model.xlsx"), task)
    dk = grade_deck_v2(os.path.join(folder, "executive_deck.pptx"), task)
    wkeys = [k for k in wb if k.startswith("W")]
    return {"workbook": wb, "deck_v2": dk, "w_ok": sum(bool(wb[k]) for k in wkeys), "w_total": len(wkeys),
            "d_ok": dk["n_ok"], "d_total": dk["n_total"], "model_live": bool(wb["W2_formulas"] and wb["W4_base"] and wb["W5_flex"]),
            "strict": all(wb[k] for k in wkeys) and dk["strict"]}

KEYS = ["delivered", "offer_price", "fdso_m", "equity_value_musd", "ev_musd"]
ENERGY_KEYS = ["delivered", "rating", "target_price", "nav_per_share", "ebitda_fy2026_musd", "ev_ebitda_x", "dividend_coverage_x"]
GOLD = {"v1": "deliver_tasks.json", "v2": "deliver_v2_tasks.json", "v3": "deliver_v3_tasks.json", "energy": "energy_tasks.json"}
FILES = {"v1": "task_files_deliver", "v2": "task_files_deliver_v2", "v3": "task_files_deliver_v3", "energy": "task_files_energy"}
MAX_STEPS = {"v1": 40, "v2": 50, "v3": 60, "energy": 150}
ENERGY_MOCK = ("import openpyxl; wb=openpyxl.Workbook(); wb.active.title='T01'; wb.save('energy_model.xlsx'); "
               "from pptx import Presentation; Presentation().save('research_report.pptx'); print('saved')")
MOCK_CODE = ("import openpyxl; wb=openpyxl.Workbook(); wb.active.title='1_Cleaned_Data'; wb.create_sheet('2_Assumptions'); "
             "s=wb.create_sheet('3_Summary'); s['B2']=54.6; wb.save('valuation_model.xlsx'); "
             "from pptx import Presentation; Presentation().save('executive_deck.pptx'); print('saved')")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--suite", default="v1", choices=["v1", "v2", "v3", "energy"])
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--group", default="main")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--max-cost", type=float, default=0)
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    tasks = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", GOLD[a.suite])))}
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
        t, folder = tasks[tid], os.path.join(ROOT, "data", FILES[a.suite], tid)
        if a.mock and a.suite == "energy":
            client = MockClient({"delivered": ["energy_model.xlsx", "research_report.pptx"], "rating": "Overweight", "target_price": 1.0},
                                ["00_brief.md"], code=ENERGY_MOCK)
        elif a.mock:
            client = MockClient({"delivered": ["valuation_model.xlsx", "executive_deck.pptx"], "cover_email": "Hi Dana, mock."},
                                ["01_brief.md" if a.suite == "v3" else "01_deal_facts.md"], code=MOCK_CODE)
        else:
            client = OpenRouterClient(m["id"], extra={"provider": m["provider"]} if m.get("provider") else None)
        files_dir = os.path.join(out, "files", m["id"].replace("/", "__"), f"{tid}_r{i}")
        tr = run_task(client, tid, None, None, folder, os.path.join(out, "traj", m["id"].replace("/", "__"), f"{tid}_r{i}.json"),
                      level=9, sys_prompt=t["system_prompt"] if a.suite != "v2" else t["system_prompt"].replace("up to 40 steps", "up to 50 steps"), user_msg=t["task_message"], answer_keys=ENERGY_KEYS if a.suite == "energy" else KEYS + (["cover_email"] if a.suite == "v3" else []),
                      ws=Workspace(folder, exts=(".md", ".csv", ".json") if a.suite == "energy" else (".md", ".csv"), py_files=True, py_timeout=120, out_dir=files_dir),
                      max_steps=MAX_STEPS[a.suite])
        try:
            if a.suite == "energy":
                g = grade_energy(files_dir, t, tr["answer"])
                g.update(d_ok=g["n_ok"], d_total=g["n_total"])
            else:
                g = (grade_delivery(files_dir, t) if a.suite == "v1" else grade_v2(files_dir, t) if a.suite == "v2"
                     else grade_v3(files_dir, t, tr["answer"]))
        except Exception as e:
            g = {"strict": False, "grade_error": f"{type(e).__name__}: {e}"}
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
                      f"live={int(r.get('model_live', 0))} W={r.get('w_ok')}/{r.get('w_total')} D={r.get('d_ok')}/{r.get('d_total')} steps={r['steps']} {r['seconds']}s ${r['cost']:.4f}"
                      + (f" ERR={r['error'][:150]}" if r.get("error") else ""), flush=True)
    print(f"total spent in tag {a.tag}: ${spent:.4f}")


if __name__ == "__main__":
    main()
