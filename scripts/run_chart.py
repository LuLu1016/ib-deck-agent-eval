"""Chart-vs-text audit pilot runner. Vision models get the PNGs attached; DeepSeek V4 Pro (text only) gets them
only through run_python. Appends graded rows to results/<tag>/runs.jsonl. Resumable, hard cost cap.

Example: .venv/bin/python scripts/run_chart.py --tag chart_pilot --max-cost 3
         .venv/bin/python scripts/run_chart.py --tag chart_mock --mock
"""
import argparse, base64, json, os, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from harness.agent import OpenRouterClient, MockClient, run_task
from harness.tools import Workspace

KEYS = ["false_claims", "readouts"]
DS_PROVIDER = {"quantizations": ["fp8", "bf16"], "sort": "price", "allow_fallbacks": True}
MODELS = [  # (label, id, provider, images attached?)
    ("GPT-6.2 Sol", "openai/gpt-6.2-sol", {"order": ["openai"], "allow_fallbacks": False}, True),
    ("Claude Sonnet 5.5", "anthropic/claude-sonnet-5.5", {"order": ["anthropic"], "allow_fallbacks": False}, True),
    ("Gemini 4 Hydrogen", "google/gemini-4-hydrogen", {"order": ["google-ai-studio"], "allow_fallbacks": False}, True),
    ("Qwen4 Max", "qwen/qwen4-max", {"order": ["alibaba"], "allow_fallbacks": False}, True),
    ("DeepSeek V4.1 Flash", "deepseek/deepseek-v4.1-flash-1017", DS_PROVIDER, True),
    ("DeepSeek V4 Pro (code only)", "deepseek/deepseek-v4-pro-0813", DS_PROVIDER, False),
]


def norm_q(s):
    m = re.search(r"Q\s*([1-4])\D*(?:FY)?\s*'?(\d{2,4})", str(s), re.I)
    return f"Q{m.group(1)} FY{m.group(2)[-2:]}" if m else str(s).strip()


def grade_chart(ans, task):
    if not isinstance(ans, dict):
        return {"strict": False, "claims_ok": False, "readouts_ok": {}, "n_ok": 0, "n_total": 1 + len(task["readouts"]), "wrong_fields": ["no_answer"]}
    try:
        got = sorted(int(x) for x in ans.get("false_claims") or [])
    except (TypeError, ValueError):
        got = None
    claims_ok = got == sorted(task["false_claims"])
    ro, wrong = {}, ([] if claims_ok else ["false_claims"])
    given = ans.get("readouts") or {}
    for k, spec in task["readouts"].items():
        v = given.get(k)
        if spec["kind"] == "label":
            ok = v is not None and norm_q(v) == spec["gold"]
        else:
            try:
                ok = abs(float(str(v).replace("%", "").replace(",", "")) - spec["gold"]) <= spec["tol"]
            except (TypeError, ValueError):
                ok = False
        ro[k] = ok
        if not ok:
            wrong.append(k)
    n_ok = int(claims_ok) + sum(ro.values())
    return {"strict": claims_ok and all(ro.values()), "claims_ok": claims_ok, "readouts_ok": ro, "n_ok": n_ok,
            "n_total": 1 + len(ro), "wrong_fields": wrong, "got_false_claims": got}


def user_content(task, folder, images):
    if not images:
        return task["task_message_noimg"]
    parts = [{"type": "text", "text": task["task_message_img"]}]
    for f in ("revenue_chart.png", "churn_chart.png"):
        b64 = base64.b64encode(open(os.path.join(folder, f), "rb").read()).decode()
        parts += [{"type": "text", "text": f"{f}:"}, {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}]
    return parts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--models", default="all", help="comma list of labels or ids")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--max-cost", type=float, default=0)
    ap.add_argument("--mock", action="store_true")
    a = ap.parse_args()
    tasks = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", "chart_tasks.json")))}
    ids = list(tasks) if a.tasks == "all" else a.tasks.split(",")
    models = MODELS if a.models == "all" else [m for m in MODELS if m[0] in a.models.split(",") or m[1] in a.models.split(",")]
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
    jobs = [(m, t, i) for i in range(1, a.runs + 1) for t in ids for m in models if (m[1], t, i) not in done]
    print(f"{len(jobs)} runs, spent so far ${spent:.4f}, cap ${a.max_cost}")
    if not a.mock and a.max_cost <= 0:
        sys.exit("refusing to call paid models without --max-cost")
    lock = threading.Lock()

    def work(m, tid, i):
        nonlocal spent
        label, mid, prov, images = m
        with lock:
            if not a.mock and spent >= a.max_cost:
                return None
        t, folder = tasks[tid], os.path.join(ROOT, "data", "task_files_chart", tid)
        ws = Workspace(folder, exts=(".md", ".png"), py_files=True)
        if a.mock:
            ans = {"false_claims": t["false_claims"], "readouts": {k: v["gold"] for k, v in t["readouts"].items()}}
            client = MockClient(ans, ["01_management_commentary.md"])
        else:
            client = OpenRouterClient(mid, extra={"provider": prov})
        safe = mid.replace("/", "__") + ("" if images else "__noimg")
        tr = run_task(client, tid, None, None, folder, os.path.join(out, "traj", safe, f"{tid}_r{i}.json"), level=6,
                      sys_prompt=t["system_prompt"], user_msg=user_content(t, folder, images), answer_keys=KEYS, ws=ws)
        g = grade_chart(tr["answer"], t)
        used_pixels = any("PIL" in json.dumps(tc.get("args")) or "Image.open" in json.dumps(tc.get("args"))
                          for s in tr["steps"] for tc in s["tool_calls"] if tc["name"] == "run_python")
        row = {"model": mid, "label": label, "images": images, "task": tid, "run": i, "termination": tr["termination"],
               **g, "answer": tr["answer"], "used_pixels": used_pixels, "steps": tr["n_steps"], "seconds": tr["seconds"],
               "cost": tr["usage"]["cost"], "error": tr.get("error"), "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        with lock:
            spent += row["cost"]
            open(runs_path, "a").write(json.dumps(row) + "\n")
        return row

    with ThreadPoolExecutor(6) as ex:
        for f in as_completed([ex.submit(work, *j) for j in jobs]):
            r = f.result()
            if r:
                print(f"{r['label']:28s} {r['task']} r{r['run']} {r['termination']:9s} strict={int(r['strict'])} "
                      f"ok={r['n_ok']}/{r['n_total']} wrong={r['wrong_fields']} pixels={int(r['used_pixels'])} "
                      f"steps={r['steps']} {r['seconds']}s ${r['cost']:.4f}" + (f" ERR={r['error'][:150]}" if r.get("error") else ""), flush=True)
    print(f"total spent in tag {a.tag}: ${spent:.4f}")


if __name__ == "__main__":
    main()
