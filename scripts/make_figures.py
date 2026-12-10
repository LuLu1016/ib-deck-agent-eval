"""Draw the report figures from the run records and the human scores.

Inputs:  results/ib_pilot/runs.jsonl, review/human_scores.json, review/blind_key.json
Outputs: report/figures/fig1_key_metrics.png (and _en for the README), fig2_penalty_source.png, fig3_cost_quality.png, fig4_trajectory.png
"""
import json
import os
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "report", "figures")

ORDER = ["GPT-6.2 Sol", "Claude Sonnet 5.5", "Gemini 4 Hydrogen", "Qwen4 Max", "DeepSeek V4 Pro"]
SHORT = {"GPT-6.2 Sol": "GPT", "Claude Sonnet 5.5": "Claude", "Gemini 4 Hydrogen": "Gemini",
         "Qwen4 Max": "Qwen", "DeepSeek V4 Pro": "DeepSeek"}
HIGHLIGHT = "#257de0"   # DeepSeek
MUTED = "#a6a6a6"       # other models
LAYOUT = "#f47230"      # layout penalty in figure 2
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"


def set_font():
    for name in ["Hiragino Sans GB", "PingFang SC", "Heiti SC", "Arial Unicode MS"]:
        if any(name == f.name for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.family"] = name
            return
    path = "/System/Library/Fonts/Hiragino Sans GB.ttc"
    if os.path.exists(path):
        font_manager.fontManager.addfont(path)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=path).get_name()


def load():
    runs = {}
    for line in open(os.path.join(ROOT, "results", "ib_pilot", "runs.jsonl")):
        r = json.loads(line)
        if r["termination"] == "api_error":
            continue
        runs[(r["label"], r["task"])] = r
    m = defaultdict(lambda: defaultdict(float))
    for (label, _), r in runs.items():
        m[label]["ok"] += r["n_ok"]
        m[label]["total"] += r["n_total"]
        m[label]["cost"] += r["cost"]
        m[label]["minutes"] += r["seconds"] / 60
    key = json.load(open(os.path.join(ROOT, "review", "blind_key.json")))
    scores = json.load(open(os.path.join(ROOT, "review", "human_scores.json")))["scores"]
    for deck, s in scores.items():
        label = key[deck]
        for e in s["errors"]:
            sev = int(e["sev"])
            m[label]["penalty"] += sev
            if e["cat"].startswith("L"):
                m[label]["layout"] += sev
    for label in m:
        m[label]["acc"] = 100 * m[label]["ok"] / m[label]["total"]
        m[label]["penalty_avg"] = m[label]["penalty"] / 4
    return m


def style(ax):
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors=TEXT2, labelsize=9, length=0)
    ax.tick_params(axis="y", colors=TEXT, labelsize=11, length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def hbar(ax, values, title, fmt, xmax):
    names = [SHORT[l] for l in ORDER]
    colors = [HIGHLIGHT if l == "DeepSeek V4 Pro" else MUTED for l in ORDER]
    y = list(range(len(ORDER)))[::-1]
    ax.barh(y, values, color=colors, height=0.62, edgecolor="white", linewidth=2)
    ax.set_yticks(y, names)
    ax.set_xlim(0, xmax)
    ax.set_title(title, loc="left", fontsize=12, color=TEXT, pad=8)
    for yi, v in zip(y, values):
        ax.text(v + xmax * 0.015, yi, fmt(v), va="center", fontsize=10, color=TEXT)
    style(ax)


FIG1_TEXT = {
    "zh": dict(acc="代码检查准确率（%，越高越好）", pen="人工盲评平均扣分（每份，越低越好）",
               cost="总成本（4 个案例，美元）", min="总耗时（4 个案例，分钟）",
               title="5 个模型在 4 个投行 board deck 案例上的表现（每个案例 1 次）",
               note="数据：results/ib_pilot/runs.jsonl，review/human_scores.json。扣分按 MQM：轻微 1、严重 5、致命 25。",
               out="fig1_key_metrics.png"),
    "en": dict(acc="Code-check pass rate (%, higher is better)", pen="Mean human penalty per deck (lower is better)",
               cost="Total cost, 4 cases (USD)", min="Total time, 4 cases (minutes)",
               title="5 models on 4 investment-bank board deck cases (1 run per case)",
               note="Data: results/ib_pilot/runs.jsonl, review/human_scores.json. MQM-style penalties: minor 1, major 5, critical 25.",
               out="fig1_key_metrics_en.png"),
}


def fig1(m, lang="zh"):
    t = FIG1_TEXT[lang]
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.4), dpi=200)
    get = lambda k: [m[l][k] for l in ORDER]
    hbar(axes[0, 0], get("acc"), t["acc"], lambda v: f"{v:.1f}%", 112)
    hbar(axes[0, 1], get("penalty_avg"), t["pen"], lambda v: f"{v:.1f}", 66)
    hbar(axes[1, 0], get("cost"), t["cost"], lambda v: f"${v:.2f}", 3.8)
    hbar(axes[1, 1], get("minutes"), t["min"], lambda v: f"{v:.1f}", 196)
    fig.suptitle(t["title"], x=0.02, ha="left", fontsize=13, color=TEXT)
    fig.text(0.02, 0.005, t["note"], fontsize=8.5, color=TEXT2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(os.path.join(OUT, t["out"]), facecolor="white")


def fig2(m):
    fig, ax = plt.subplots(figsize=(10, 3.9), dpi=200)
    names = [SHORT[l] for l in ORDER]
    y = list(range(len(ORDER)))[::-1]
    layout = [m[l]["layout"] for l in ORDER]
    other = [m[l]["penalty"] - m[l]["layout"] for l in ORDER]
    ax.barh(y, layout, color=LAYOUT, height=0.62, edgecolor="white", linewidth=2, label="layout（超出页面、重叠、对齐）")
    ax.barh(y, other, left=layout, color=MUTED, height=0.62, edgecolor="white", linewidth=2, label="其他（内容、格式、图表、文件）")
    for yi, a, b in zip(y, layout, other):
        ax.text(a + b + 4, yi, f"{a + b:.0f}（layout {a:.0f}）", va="center", fontsize=10, color=TEXT)
    ax.set_yticks(y, names)
    ax.set_xlim(0, 290)
    ax.set_title("人工盲评扣分来源（4 份合计）", loc="left", fontsize=12, color=TEXT, pad=8)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1.0), ncol=2, frameon=False, fontsize=9.5, labelcolor=TEXT)
    style(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig2_penalty_source.png"), facecolor="white")


def traj(label, case):
    import glob
    slug = {"GPT-6.2 Sol": "openai", "Claude Sonnet 5.5": "anthropic", "Gemini 4 Hydrogen": "google",
            "Qwen4 Max": "qwen", "DeepSeek V4 Pro": "deepseek"}[label]
    f = glob.glob(os.path.join(ROOT, "results", "ib_pilot", "traj", slug + "__*", case + "_r1.json"))[0]
    return json.load(open(f))


def fig3(m):
    """Cost against quality: up and left is better."""
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=200)
    for l in ORDER:
        x, y = m[l]["cost"], m[l]["penalty_avg"]
        ds = l == "DeepSeek V4 Pro"
        ax.scatter(x, y, s=60 + 2.2 * m[l]["minutes"], color=HIGHLIGHT if ds else MUTED, alpha=0.9, zorder=3,
                   edgecolor="white", linewidth=1.5)
        ax.annotate(f"{SHORT[l]}  {m[l]['minutes']:.0f} 分钟", (x, y), xytext=(10, -4), textcoords="offset points",
                    fontsize=10, color=HIGHLIGHT if ds else TEXT)
    ax.invert_yaxis()
    ax.set_xlim(0, 3.6)
    ax.set_ylim(64, 0)
    ax.set_xlabel("总成本（4 个案例，美元）", color=TEXT2, fontsize=10)
    ax.set_ylabel("人工盲评平均扣分（越靠上越好）", color=TEXT2, fontsize=10)
    for side in ["top", "right"]:
        ax.spines[side].set_visible(False)
    for side in ["left", "bottom"]:
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=TEXT2, labelsize=9, length=0)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title("成本与质量（点的大小表示总耗时）", loc="left", fontsize=12, color=TEXT, pad=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig3_cost_quality.png"), facecolor="white")


def fig4(m):
    """Left: GS-1 elapsed time by step. Right: total steps and seconds per step over 4 cases."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.4), dpi=200, gridspec_kw={"width_ratios": [1.55, 1]})
    for l in ORDER:
        t = traj(l, "GS-1")
        xs = [s["step"] for s in t["steps"]]
        ys = [s["t"] / 60 for s in t["steps"]]
        ds = l == "DeepSeek V4 Pro"
        a.plot(xs, ys, color=HIGHLIGHT if ds else MUTED, linewidth=2.2 if ds else 1.6, zorder=3 if ds else 2)
        end = "上限，无答复" if t["termination"] == "max_steps" else "答复"
        a.annotate(f"{SHORT[l]} {end}", (xs[-1], ys[-1]), xytext=(4, 2), textcoords="offset points",
                   fontsize=9, color=HIGHLIGHT if ds else TEXT)
        if ds:
            st = {s["step"]: s["t"] / 60 for s in t["steps"]}
            a.annotate("第 33 步：单步 25.6 分钟", (33, st[33]), xytext=(-150, 12), textcoords="offset points",
                       fontsize=9, color=HIGHLIGHT, arrowprops=dict(arrowstyle="-", color=HIGHLIGHT, lw=0.8))
            a.scatter([35], [st[35]], color=HIGHLIGHT, zorder=4, s=22)
            a.annotate("第 35 步：三页已保存", (35, st[35]), xytext=(-40, 22), textcoords="offset points",
                       fontsize=9, color=HIGHLIGHT, arrowprops=dict(arrowstyle="-", color=HIGHLIGHT, lw=0.8))
    a.set_xlim(0, 75)
    a.set_xlabel("步数", color=TEXT2, fontsize=10)
    a.set_ylabel("累计用时（分钟）", color=TEXT2, fontsize=10)
    a.set_title("(a) 案例 2（GS-1）每步累计用时", loc="left", fontsize=12, color=TEXT, pad=8)
    names = [SHORT[l] for l in ORDER]
    steps, sps = [], []
    for l in ORDER:
        n = sum(len(traj(l, c)["steps"]) for c in ["JPM-1", "GS-1", "BOFA-1", "MS-1"])
        steps.append(n)
        sps.append(m[l]["minutes"] * 60 / n)
    y = list(range(len(ORDER)))[::-1]
    colors = [HIGHLIGHT if l == "DeepSeek V4 Pro" else MUTED for l in ORDER]
    b.barh(y, steps, color=colors, height=0.62, edgecolor="white", linewidth=2)
    for yi, n, sp in zip(y, steps, sps):
        b.text(n + 4, yi, f"{n} 步 × {sp:.0f} 秒/步", va="center", fontsize=9.5, color=TEXT)
    b.set_yticks(y, names)
    b.set_xlim(0, 330)
    b.set_title("(b) 4 个案例总步数与每步用时", loc="left", fontsize=12, color=TEXT, pad=8)
    for ax in (a, b):
        for side in ["top", "right"]:
            ax.spines[side].set_visible(False)
        ax.spines["left"].set_color(GRID)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(colors=TEXT2, labelsize=9, length=0)
        ax.grid(True, axis="x" if ax is b else "both", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    b.spines["left"].set_visible(False)
    b.tick_params(axis="y", colors=TEXT, labelsize=11)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig4_trajectory.png"), facecolor="white")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    set_font()
    m = load()
    for l in ORDER:
        d = m[l]
        print(f"{SHORT[l]:9s} acc {d['acc']:.1f}  penalty {d['penalty_avg']:.1f}  layout {d['layout']:.0f}  cost {d['cost']:.2f}  min {d['minutes']:.0f}")
    fig1(m)
    fig1(m, "en")
    fig2(m)
    fig3(m)
    fig4(m)
