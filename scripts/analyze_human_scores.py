"""Unblind and summarise the human review.

Inputs:  review/human_scores.json (exported from review/score.html), review/blind_key.json,
         review/blind_meta.json, results/ib_pilot/runs.jsonl
Output:  report/human_eval_summary.md (Chinese tables ready for the Feishu report)

Usage: .venv/bin/python scripts/analyze_human_scores.py [path/to/human_scores.json]
"""
import json
import os
import statistics
import sys
from collections import Counter, defaultdict
from itertools import combinations

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = ["GPT-6.2 Sol", "Claude Sonnet 5.5", "Gemini 4 Hydrogen", "Qwen4 Max", "DeepSeek V4 Pro"]
GROUPS = {"C": "内容", "L": "版面", "F": "格式", "G": "图表", "X": "文件"}


def load(rel):
    return json.load(open(os.path.join(ROOT, rel)))


def page_match(a, b):
    return a in ("", "全部") or b in ("", "全部") or a == b


def spearman(xs, ys):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    rx, ry = ranks(xs), ranks(ys)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else float("nan")


def main():
    hs = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "review/human_scores.json")))
    key, meta = load("review/blind_key.json"), {d["id"]: d for d in load("review/blind_meta.json")}
    runs = {}
    for line in open(os.path.join(ROOT, "results/ib_pilot/runs.jsonl")):
        r = json.loads(line)
        if r["termination"] != "api_error":
            runs[(r["label"], r["task"])] = r
    scores, rank = hs["scores"], hs.get("rank", {})

    def pen(did):
        return sum(int(e.get("sev") or 0) for e in scores.get(did, {}).get("errors", []))

    per = defaultdict(lambda: defaultdict(list))
    cat_pen = defaultdict(Counter)
    for did, model in key.items():
        s, case = scores.get(did, {}), meta[did]["case"]
        p = per[model]
        p["answered"].append(runs[(model, case)]["termination"] == "answered")
        p["vs"].append(s.get("vs"))
        p["grade"].append(s.get("grade"))
        if s.get("minutes") is not None:
            p["minutes"].append(s["minutes"])
        p["pen"].append(pen(did))
        p["crit"].append(sum(1 for e in s.get("errors", []) if e.get("sev") == "25"))
        if rank.get(case, {}).get(did):
            p["rank"].append(rank[case][did])
        if s.get("guess"):
            p["guess"].append(s["guess"] == model)
        for e in s.get("errors", []):
            if e.get("cat"):
                cat_pen[model][e["cat"][0]] += int(e.get("sev") or 0)

    # pairwise wins from the forced ranking
    wins, games = Counter(), Counter()
    for case, r in rank.items():
        ids = [i for i in r if r[i]]
        for a, b in combinations(ids, 2):
            ma, mb = key[a], key[b]
            games[ma] += 1
            games[mb] += 1
            wins[ma if r[a] < r[b] else mb] += 1

    out = ["# 人工盲评结果（自动生成）", "",
           f"评分导出时间：{hs.get('saved', '未知')}。每个模型 4 份 PPT，评分人 1 名。", "",
           "## 总表", "",
           "| 模型 | 按时交付 | 打平或胜过原版 | 平均排名 | 两两胜率 | 平均错误扣分 | 致命错误 | 交付等级 | 修改分钟中位数 |",
           "|---|---|---|---|---|---|---|---|---|"]
    for m in MODELS:
        p = per[m]
        n = len(p["vs"])
        tie_win = sum(v in ("更好", "差不多") for v in p["vs"])
        grades = Counter(g for g in p["grade"] if g)
        out.append("| {} | {}/{} | {}/{} | {} | {} | {:.1f} | {} | {} | {} |".format(
            m, sum(p["answered"]), n, tie_win, n,
            f"{statistics.mean(p['rank']):.1f}" if p["rank"] else "-",
            f"{wins[m]}/{games[m]}（{100 * wins[m] / games[m]:.0f}%）" if games[m] else "-",
            statistics.mean(p["pen"]) if p["pen"] else 0, sum(p["crit"]),
            " ".join(f"{g}{grades[g]}" for g in "ABCDE" if grades[g]) or "-",
            statistics.median(p["minutes"]) if p["minutes"] else "-"))

    out += ["", "## 错误扣分按大类", "", "| 模型 | " + " | ".join(f"{v}（{k}）" for k, v in GROUPS.items()) + " |",
            "|---|" + "---|" * len(GROUPS)]
    for m in MODELS:
        out.append(f"| {m} | " + " | ".join(str(cat_pen[m][k]) for k in GROUPS) + " |")

    # do the signals agree? rank vs MQM penalty within each case
    rhos = []
    for case, r in rank.items():
        ids = [i for i in r if r[i]]
        if len(ids) >= 3:
            rhos.append(spearman([r[i] for i in ids], [pen(i) for i in ids]))
    out += ["", "## 各项信号是否一致", "",
            f"- 案例内排序和错误扣分的 Spearman 相关（越接近 1 越一致）：" +
            ("、".join(f"{x:.2f}" for x in rhos) if rhos else "无数据")]

    # automatic checks vs human tags, matched on (deck, category, page)
    stats = {src: defaultdict(lambda: [0, 0, 0, 0]) for src in ("code", "render", "all")}  # hum_hit, hum_tot, auto_hit, auto_tot
    for did, d in meta.items():
        hum = [e for e in scores.get(did, {}).get("errors", []) if e.get("cat")]
        auto = {"code": [f for f in d["fails"] if f["cat"]], "render": [f for f in d["observed"] if f["cat"]]}
        auto["all"] = auto["code"] + auto["render"]
        for src, items in auto.items():
            for e in hum:
                hit = any(f["cat"] == e["cat"] and page_match(f["page"], e.get("page", "")) for f in items)
                st = stats[src][e["cat"][0]]
                st[1] += 1
                st[0] += hit
            for f in items:
                hit = any(f["cat"] == e["cat"] and page_match(f["page"], e.get("page", "")) for e in hum)
                st = stats[src][f["cat"][0]]
                st[3] += 1
                st[2] += hit
    out += ["", "## 自动检查和人工标注对比", "",
            "以人工标注为准，同一份 PPT、同一类错误、同一页算命中。查全率：人工找到的错误里，自动检查也查到的比例。查准率：自动检查报出的问题里，人工也标了的比例。",
            "注意：人工可能不记很小的问题（比如缺页码），所以查准率会偏低；代码检查到错误类别的对应是人为设定的。", "",
            "| 大类 | 人工标注数 | 代码查全率 | 代码+渲染查全率 | 代码查准率 |", "|---|---|---|---|---|"]
    for k, v in GROUPS.items():
        c, a = stats["code"][k], stats["all"][k]
        def r(x, y):
            return f"{x}/{y}（{100 * x / y:.0f}%）" if y else "-"
        out.append(f"| {v}（{k}） | {c[1]} | {r(c[0], c[1])} | {r(a[0], a[1])} | {r(c[2], c[3])} |")

    review = hs.get("review", {})
    if review:
        vc = Counter(v.get("verdict") for v in review.values() if v.get("verdict"))
        out += ["", f"第二部分对我检查结果的判断：" + "，".join(f"{k} {n} 份" for k, n in vc.items())]

    basis = defaultdict(Counter)
    for did, model in key.items():
        for e in scores.get(did, {}).get("errors", []):
            if e.get("sev") and e["sev"] != "0":
                basis[model][e.get("basis") or "spec"] += int(e["sev"])
    out += ["", "## 扣分来源：违反题面，还是违反行业惯例", "",
            "行业惯例指题面没写、但合格分析师不用提醒也会做到的事（清单见评分页）。", "",
            "| 模型 | 违反题面扣分 | 违反行业惯例扣分 | 惯例扣分占比 |", "|---|---|---|---|"]
    for m in MODELS:
        sp, cv = basis[m]["spec"], basis[m]["conv"]
        out.append(f"| {m} | {sp} | {cv} | " + (f"{100 * cv / (sp + cv):.0f}%" if sp + cv else "-") + " |")
    src = defaultdict(Counter)
    for did, model in key.items():
        for e in scores.get(did, {}).get("errors", []):
            src[model][e.get("src") or "human"] += int(e.get("sev") or 0)
    out += ["", "## 扣分来源：评分人标注，还是 Claude 补充", "",
            "Claude 补充指评分人没有提到、由 Claude 从文件检查或同类问题推及其他样本后记下的条目，经评分人认可后保留。", "",
            "| 模型 | 评分人标注扣分 | Claude 补充扣分 |", "|---|---|---|"]
    for m in MODELS:
        out.append(f"| {m} | {src[m]['human']} | {src[m]['claude']} |")
    design = Counter((e.get("cat") or "")[:1] for d in scores.values() for e in d.get("errors", []) if e.get("sev") == "0")
    out += ["", f"## 题面或原版原因造成的差异（不扣分）", "",
            f"- 共 {sum(design.values())} 处：" + ("，".join(f"{GROUPS.get(k, k)} {n}" for k, n in design.items()) or "无")]
    g = [x for m in MODELS for x in per[m]["guess"]]
    out += ["", "## 盲评是否失效", "",
            f"- 猜模型 {len(g)} 次，猜对 {sum(g)} 次" + (f"（{100 * sum(g) / len(g):.0f}%，随机猜约 20%）" if g else "")]

    path = os.path.join(ROOT, "report/human_eval_summary.md")
    open(path, "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
