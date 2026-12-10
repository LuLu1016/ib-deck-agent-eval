"""Aggregate every scored suite into report/tables.md (strict pass, time, cost, steps per model)."""
import json, os, statistics as st
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUITES = [  # (key, label, file)
    ("L1", "L1 真实 10-K 稀释 EV", "results/pilot/runs.jsonl"),
    ("L2", "L2 业务语言规则", "results/l2_calib/runs.jsonl"),
    ("L3", "L3 10-K + 10-Q 长文跨文件", "results/l3_calib/runs.jsonl"),
    ("L4", "L4 缺失与冲突判断", "results/l4_pass1/runs.jsonl"),
    ("L5", "L5 LBO 长计算链", "results/l5_pass1/runs.jsonl"),
    ("CH", "图表与文字核对（多模态）", "results/chart_pilot/runs.jsonl"),
    ("K1", "信贷契约 v1（题面有歧义）", "results/cov_pilot_v1_ambiguous/runs.jsonl"),
    ("K2", "信贷契约 v2（歧义修正）", "results/cov_pilot_v2/runs.jsonl"),
    ("E2", "Excel 模型纠错 v2", "results/err2_pilot/runs.jsonl"),
    ("DR", "20 期报告口径还原", "results/drift_pilot/runs.jsonl"),
    ("DL", "交付 xlsx + pptx", "results/deliver_pilot/runs_v2.jsonl"),
]
# pilot items not scored, and the L3 item withdrawn as a task defect (ADTN discloses no current lease liability)
EXCLUDE = {"L3": {"ADTN"}, "L4": {"P1"}, "L5": {"L5-0"}}
ORDER = ["Claude Sonnet 5.5", "GPT-6.2 Sol", "Gemini 4 Hydrogen", "Qwen4 Max", "DeepSeek V4 Pro", "DeepSeek V4.1 Flash"]


def load(path):
    rows = {}
    for line in open(os.path.join(ROOT, path)):
        r = json.loads(line)
        if r.get("termination") == "api_error":
            continue
        key = (r["label"], r.get("task") or r.get("ticker"), r.get("run", 1))
        rows[key] = r
    return list(rows.values())


def main():
    agg = {}
    lines = ["# 各题组汇总（scripts/summarize.py 生成）", ""]
    for key, label, path in SUITES:
        rows = [r for r in load(path) if (r.get("task") or r.get("ticker")) not in EXCLUDE.get(key, set())]
        by = defaultdict(list)
        for r in rows:
            by[r["label"]].append(r)
        lines += [f"## {key} {label}（共 {len(rows)} 次）", "", "| 模型 | 严格通过 | 平均耗时(s) | 平均花费($) | 平均步数 |", "|---|---|---|---|---|"]
        for m in [m for m in ORDER if m in by] + [m for m in by if m not in ORDER]:
            rs = by[m]
            ok = sum(bool(r.get("strict")) for r in rs)
            sec = st.mean(r.get("seconds") or 0 for r in rs)
            cost = st.mean(r.get("cost") or 0 for r in rs)
            steps = st.mean(r.get("steps") or 0 for r in rs)
            agg.setdefault(m, {})[key] = (ok, len(rs), sec, cost, steps)
            lines.append(f"| {m} | {ok}/{len(rs)} | {sec:.0f} | {cost:.3f} | {steps:.1f} |")
        lines.append("")
    total = sum(r.get("cost") or 0 for _, _, p in SUITES for r in load(p))
    lines.append(f"计分题组总花费：${total:.2f}")
    open(os.path.join(ROOT, "report", "tables.md"), "w").write("\n".join(lines) + "\n")
    json.dump(agg, open(os.path.join(ROOT, "report", "tables.json"), "w"), indent=1, ensure_ascii=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
