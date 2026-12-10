"""Runner for the real-deck cases (JPM-1, GS-1, BOFA-1, MS-1). Appends graded rows to results/<tag>/runs.jsonl.

Each model gets the case folder (brief, data files, template.pptx), builds board_pages.pptx with python-pptx,
then replies with one JSON block. The deck is graded by scripts/grade_ib.py; human scoring is separate.

Example: .venv/bin/python scripts/run_ib.py --tag ib_mock --mock
         .venv/bin/python scripts/run_ib.py --tag ib_pilot --cases GS-1 --max-cost 4
"""
import argparse, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from harness.agent import OpenRouterClient, MockClient, run_task
from harness.tools import Workspace
import grade_ib

CASES = list(grade_ib.CASES)
MAX_STEPS = 60
DECK = "board_pages.pptx"
SYSTEM = """You are an investment banking analyst. Tools: list_files, read_file (text files), run_python (task files,
including template.pptx, are in the working directory; python-pptx, openpyxl, pandas and numpy are available; files you
save in the working directory with .pptx or .xlsx extensions are kept between calls and are your deliverables; 120s
timeout; no network). You have up to 60 steps.

Read 00_brief.md first and build board_pages.pptx in the working directory exactly as the brief asks, starting from
template.pptx. Check the deck before you finish (open it again with python-pptx and inspect it). Then reply with one
```json block:
{"delivered": ["board_pages.pptx"], "answer": "the one-line reply the brief asks for", "notes": "one or two sentences"}"""
USER = "The MD's brief is in 00_brief.md; the template and data files are in the same folder. Please build the pages."
EXPECTED = {"JPM-1": 111, "GS-1": 141, "BOFA-1": 118, "MS-1": 127}   # checks on a complete deck (test builds)
SLOW = {"deepseek/deepseek-v4-pro-0813": 2}   # GS-1 pilot: about 60 min per run vs 3-20 min for the others
MOCK_CODE = "from pptx import Presentation; Presentation('template.pptx').save('board_pages.pptx'); print('saved')"


class CappedClient:
    """Stops one run once its own spend passes the per-run cap (the total cap is only checked between runs)."""
    def __init__(self, inner, cap):
        self.inner, self.cap, self.spent = inner, cap, 0.0
        self.model = getattr(inner, "model", "mock")

    def chat(self, messages, tools):
        if self.spent >= self.cap:
            raise RuntimeError(f"per-run cost cap ${self.cap:.2f} reached")
        msg, usage, meta = self.inner.chat(messages, tools)
        self.spent += float(usage.get("cost") or 0)
        return msg, usage, meta


def score(files_dir, case, answer):
    gold = json.load(open(os.path.join(ROOT, "data", "gold", grade_ib.CASES[case])))
    path = os.path.join(files_dir, DECK)
    if not os.path.exists(path):
        return {"delivered": False, "n_ok": 0, "n_total": EXPECTED[case], "score": 0.0, "fails": ["no deck"]}
    res = grade_ib.grade(path, gold, answer or "")
    groups = {}
    for g, n, ok, d in res:
        k = "global" if g == "global" else ("answer" if g == "answer" else "pages")
        groups.setdefault(k, [0, 0])
        groups[k][0] += bool(ok)
        groups[k][1] += 1
    n_ok = sum(bool(r[2]) for r in res)
    total = max(len(res), EXPECTED[case])          # missing slides count as failed checks
    return {"delivered": True, "n_ok": n_ok, "n_total": total, "score": round(n_ok / total, 4),
            "by_group": groups, "fails": [f"{g}:{n}" for g, n, ok, d in res if not ok]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--cases", default="all")
    ap.add_argument("--group", default="main")
    ap.add_argument("--models", default="all", help="comma-separated labels or ids, default all in the group")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--max-cost", type=float, default=0)
    ap.add_argument("--run-cap", type=float, default=1.2, help="stop a single run after this much spend")
    ap.add_argument("--budget-notice", type=int, default=0, help="send a step-budget notice after this step (0 = off)")
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    ids = CASES if a.cases == "all" else a.cases.split(",")
    models = json.load(open(os.path.join(ROOT, "config", "models.json")))[a.group]
    if a.models != "all":
        want = set(a.models.split(","))
        models = [m for m in models if m["id"] in want or m["label"] in want]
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
    jobs.sort(key=lambda j: -SLOW.get(j[0]["id"], 0))   # start the slowest model first so the pool does not wait on it at the end
    print(f"{len(jobs)} runs, spent so far ${spent:.4f}, total cap ${a.max_cost}, per-run cap ${a.run_cap}, "
          f"worst case this call ${min(a.max_cost - spent + 5 * a.run_cap, len(jobs) * a.run_cap):.2f}")
    if not a.mock and a.max_cost <= 0:
        sys.exit("refusing to call paid models without --max-cost")
    lock = threading.Lock()

    def work(m, case, i):
        nonlocal spent
        with lock:
            if not a.mock and spent >= a.max_cost:
                return None
        folder = os.path.join(ROOT, "data", "task_files_ib", case)
        if a.mock:
            client = MockClient({"delivered": [DECK], "answer": "mock"}, ["00_brief.md"], code=MOCK_CODE)
        else:
            client = CappedClient(OpenRouterClient(m["id"], extra={"provider": m["provider"]} if m.get("provider") else None, max_tokens=32000), a.run_cap)
        key = m["id"].replace("/", "__")
        files_dir = os.path.join(out, "files", key, f"{case}_r{i}")
        tr = run_task(client, case, None, None, folder, os.path.join(out, "traj", key, f"{case}_r{i}.json"),
                      level=9, sys_prompt=SYSTEM, user_msg=USER, answer_keys=["delivered", "answer"],
                      ws=Workspace(folder, exts=(".md", ".csv", ".pptx"), py_files=True, py_timeout=120, out_dir=files_dir),
                      max_steps=MAX_STEPS, length_notices=2, budget_notice_at=a.budget_notice or None)
        ans = (tr["answer"] or {}).get("answer") if isinstance(tr["answer"], dict) else None
        try:
            g = score(files_dir, case, str(ans or ""))
        except Exception as e:
            g = {"delivered": False, "n_ok": 0, "n_total": EXPECTED[case], "score": 0.0, "grade_error": f"{type(e).__name__}: {e}"}
        term = "cost_cap" if "per-run cost cap" in (tr.get("error") or "") else tr["termination"]
        row = {"model": m["id"], "label": m["label"], "task": case, "run": i, "termination": term, **g,
               "answer": tr["answer"], "files_read": tr["files_read"], "steps": tr["n_steps"], "seconds": tr["seconds"],
               "usage": tr["usage"], "cost": tr["usage"]["cost"], "budget_notice": a.budget_notice or None, "error": tr.get("error"), "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        with lock:
            spent += row["cost"]
            open(runs_path, "a").write(json.dumps(row) + "\n")
        return row

    with ThreadPoolExecutor(5) as ex:
        for f in as_completed([ex.submit(work, *j) for j in jobs]):
            r = f.result()
            if r:
                print(f"{r['label']:20s} {r['task']:7s} r{r['run']} {r['termination']:9s} checks={r['n_ok']}/{r['n_total']} "
                      f"steps={r['steps']} {r['seconds']}s ${r['cost']:.4f}" + (f" ERR={r['error'][:150]}" if r.get("error") else ""), flush=True)
    print(f"total spent in tag {a.tag}: ${spent:.4f}")


if __name__ == "__main__":
    main()
