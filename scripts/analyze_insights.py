"""Reproduce the numbers in section 4 of the report.

Usage: analyze_insights.py
Reads results/ib_pilot, review/human_scores.json, review/blind_key.json, report/tables.json.
"""
import json
import os

from pptx import Presentation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = ["JPM-1", "GS-1", "BOFA-1", "MS-1"]
EMU = 914400


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num / den


def load_decks():
    runs = {}
    for line in open(os.path.join(ROOT, "results/ib_pilot/runs.jsonl")):
        r = json.loads(line)
        if r["termination"] != "api_error":
            runs[(r["label"], r["task"])] = r
    key = json.load(open(os.path.join(ROOT, "review/blind_key.json")))
    hs = json.load(open(os.path.join(ROOT, "review/human_scores.json")))
    decks = []
    for deck, model in key.items():
        case = deck.rsplit("-", 1)[0]
        r = runs[(model, case)]
        errs = hs["scores"][deck]["errors"]
        decks.append(dict(deck=deck, case=case, model=model, steps=r["steps"],
                          code=r["n_ok"] / r["n_total"], rank=hs["rank"][case][deck],
                          penalty=sum(int(e["sev"]) for e in errs)))
    return decks


def correlations(decks):
    print("## 4.1 和 4.3：相关性（Spearman）")
    code = [-d["code"] for d in decks]  # higher code score should mean lower penalty
    print(f"代码检查 vs 人工扣分，20 份：{spearman(code, [d['penalty'] for d in decks]):.2f}")
    for c in CASES:
        ds = [d for d in decks if d["case"] == c]
        print(f"  {c} 代码检查 vs 人工排名：{spearman([-d['code'] for d in ds], [d['rank'] for d in ds]):.2f}")
    print(f"步数 vs 人工扣分，20 份：{spearman([d['steps'] for d in decks], [d['penalty'] for d in decks]):.2f}")


def table_margins():
    print("\n## 4.2：MS-1 第 2 页 DCF 表的单元格边距")
    base = os.path.join(ROOT, "results/ib_pilot/files")
    for model in sorted(os.listdir(base)):
        path = os.path.join(base, model, "MS-1_r1", "board_pages.pptx")
        if not os.path.exists(path):
            continue
        slide = Presentation(path).slides[1]
        for sh in slide.shapes:
            if sh.has_table:
                t = sh.table
                margin = max((c.margin_top + c.margin_bottom) / EMU for row in t.rows for c in row.cells)
                print(f"  {model:32s} 行数 {len(t.rows)}  每行上下边距合计 {margin:.2f} 英寸")


def long_suite_cost():
    print("\n## 4.4：计算题长题组每题花费（来自 report/tables.json）")
    agg = json.load(open(os.path.join(ROOT, "report/tables.json")))
    for m in ["GPT-6.2 Sol", "DeepSeek V4 Pro"]:
        vals = {k: agg[m][k][3] for k in ["K2", "E2", "DR", "DL"]}
        print(f"  {m}: " + "，".join(f"{k} ${v:.3f}" for k, v in vals.items()))


if __name__ == "__main__":
    decks = load_decks()
    correlations(decks)
    table_margins()
    long_suite_cost()
