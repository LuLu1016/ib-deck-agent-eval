"""Write report/EXPERIMENT_LOG.md: every experiment so far, its source materials, how each level was designed,
and live metrics read from results/*/runs.jsonl. Re-run any time; --watch N refreshes every N seconds.

  .venv/bin/python scripts/build_experiment_log.py            # once
  .venv/bin/python scripts/build_experiment_log.py --watch 300
"""
import json, os, statistics as st, subprocess, sys, time
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "report", "EXPERIMENT_LOG.md")
ORDER = ["GPT-6.2 Sol", "Claude Sonnet 5.5", "Qwen4 Max", "Gemini 4 Hydrogen", "DeepSeek V4 Pro", "DeepSeek V4.1 Flash"]

# (key, name, runs file, excluded items, source materials, design, what is scored)
SUITES = [
    ("L1", "真实 10-K 稀释 EV", "results/pilot/runs.jsonl", set(),
     "15 家美股公司（NET ALKT PD CMRC BL ADTN SMCI RBRK BMRN LMAT TNDM TVTX GH TMDX HALO）最新 10-K 的原文摘录（资产负债表、债务附注、股权激励附注、可转债条款），取自 SEC EDGAR；标准答案逐项人工核对原文。冒烟测试 5 家已全对，计分只用其中 3 家",
     "假设收购价 = 期末收盘价 × 1.5，迫使模型逐档重算期权（库藏股法）、RSU、可转债（净股份结算）。4 条计算规则写在 system prompt 里",
     "9 个字段（报价、基本股数、期权/RSU/可转债稀释、稀释股数、股权价值、债务、EV），容差 0.5%，全对才算严格通过"),
    ("L2", "业务语言规则", "results/l2_calib/runs.jsonl", set(),
     "同 L1 的 10-K 摘录，另加真实的后一期 10-Q 当干扰",
     "规则从公式改为业务语言；8 家公司把资产负债表从千元改成百万元；6 处边界翻转（把价内期权档或可转债改成价外）",
     "同 L1"),
    ("L3", "10-K + 10-Q 长文跨文件", "results/l3_calib/runs.jsonl", {"ADTN"},
     "L1 的 10-K 摘录 + 10-K 之后第一份 10-Q 全文（约 17 万字符），全部真实披露，未改数",
     "估值日改为 10-Q 季末；股数、资产负债表取 10-Q，10-Q 没有的回 10-K 取；租赁负债流动部分藏在附注里",
     "同 L1；ADTN 因文件不披露所需数字作废"),
    ("L4", "缺失与冲突判断", "results/l4_pass1/runs.jsonl", {"P1"},
     "L1 的 10-K 摘录，按题删改",
     "12 题四类：信息缺失（删掉关键数，只有报告缺失算对）、来源冲突、规则没写到的静默口径、行业惯例。输出 status 和 assumptions",
     "9 个字段命中某个可接受答案，status 在允许集合内，声明的假设和数字一致，三条都满足才算对"),
    ("L5", "LBO 长计算链", "results/l5_pass1/runs.jsonl", {"L5-0"},
     "程序生成的 LBO 案例（目标公司、融资结构、可转债）",
     "多步链条：报价、稀释、是否转股、资金来源与用途、资金缺口判断",
     "15 个字段全对"),
    ("CH", "图表与文字核对（多模态）", "results/chart_pilot/runs.jsonl", set(),
     "程序生成的投资者演示图表（PNG）和配套文字",
     "从图上读数，并找出文字里与图不符的说法",
     "读数和假说法全部找对"),
    ("K1", "信贷契约 v1（题面有歧义）", "results/cov_pilot_v1_ambiguous/runs.jsonl", set(),
     "程序生成的信贷协议条款和财务数据",
     "契约测试、篮子归属、股权补救。v1 有两处措辞可两读",
     "10 个字段全对"),
    ("K2", "信贷契约 v2（歧义修正）", "results/cov_pilot_v2/runs.jsonl", set(),
     "同 K1，只改两处措辞，答案不变", "同 K1", "同 K1"),
    ("E2", "Excel 模型纠错", "results/err2_pilot/runs.jsonl", set(),
     "程序生成的 LBO Excel（约 956 个单元格、约 340 个公式）",
     "埋入 6 个错误和若干干扰项（看起来可疑但正确）",
     "找全 6 个错误、不误报干扰项、给出修正后的 IRR"),
    ("DR", "20 期季报口径还原", "results/drift_pilot/runs.jsonl", set(),
     "程序生成的 20 期季报（约 25 万字符）",
     "3 处静默口径变更和 1 处更正，要求还原可比口径的营业利润和 FCF",
     "40 个数（20 期 × 2）全对"),
    ("DL", "交付 Excel + 4 页 PPT", "results/deliver_pilot/runs_v2.jsonl", set(),
     "程序生成的脏数据（期权、股价、汇率）",
     "交付动态 Excel（输出必须是公式，改输入后重算）和 4 页 PPT",
     "工作簿 5 项 + PPT 8 项规则全对"),
    ("V3", "交付 Excel + 6 页 PPT（严格版式）", "results/deliver_v3_pilot/runs.jsonl", set(),
     "同 DL，规范加入投行版式要求", "增加敏感性表、数字格式、颜色、字号、安全区、备注等规则", "约 30 项规则全对"),
]

IB_CASES = [
    ("JPM-1", "案例 1", "2020 年重卡企业私有化，SC 13E-3 附件，特别委员会材料", "管理层预测对比、估值汇总（football field）、隐含收购倍数", 111),
    ("GS-1", "案例 2", "同一交易，买方顾问材料", "交易关键条款、财务预测图表、DCF 及敏感性", 141),
    ("BOFA-1", "案例 3", "同一交易，另一顾问的董事会材料", "交易摘要、可比公司、先例交易", 118),
    ("MS-1", "案例 4", "2011 年医疗 IT 企业私有化，SC 13E-3 附件 (c)(5)", "财务预测柱状图和 CAGR、历次报价分析、DCF", 127),
]


def load(path, dedupe=True):
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        return []
    rows = {}
    for i, line in enumerate(open(p)):
        r = json.loads(line)
        key = (r["label"], r.get("task") or r.get("ticker"), r.get("run", 1)) if dedupe else i
        rows[key] = r
    return list(rows.values())


def ordered(labels):
    return [m for m in ORDER if m in labels] + sorted(m for m in labels if m not in ORDER)


def fmt_s(s):
    return f"{s / 60:.1f} 分钟" if s >= 120 else f"{s:.0f} 秒"


def suite_table(rows):
    by = defaultdict(list)
    for r in rows:
        by[r["label"]].append(r)
    out = ["| 模型 | 严格通过 | 平均耗时 | 平均步数 | 平均花费 | API 错误 |", "|---|---|---|---|---|---|"]
    for m in ordered(by):
        rs = [r for r in by[m] if r.get("termination") != "api_error"]
        err = len(by[m]) - len(rs)
        if not rs:
            out.append(f"| {m} | 0/0 | | | | {err} |")
            continue
        ok = sum(bool(r.get("strict")) for r in rs)
        out.append(f"| {m} | {ok}/{len(rs)} | {fmt_s(st.mean(r.get('seconds') or 0 for r in rs))} | "
                   f"{st.mean(r.get('steps') or 0 for r in rs):.1f} | ${st.mean(r.get('cost') or 0 for r in rs):.3f} | {err} |")
    return out


def ib_table(rows, case):
    rs = [r for r in rows if r["task"] == case]
    out = ["| 模型 | 结果 | 代码检查 | 步数 | 用时 | 花费 | 未通过的检查 |", "|---|---|---|---|---|---|---|"]
    for m in ordered({r["label"] for r in rs}):
        for r in sorted((x for x in rs if x["label"] == m), key=lambda x: x["run"]):
            fails = ", ".join(r.get("fails") or [])[:160]
            out.append(f"| {m} | {r['termination']} | {r['n_ok']}/{r['n_total']} | {r['steps']} | {fmt_s(r['seconds'])} | ${r['cost']:.2f} | {fails} |")
    return out if len(out) > 2 else out + ["| 尚未完成 | | | | | | |"]


def balance():
    try:
        env = dict(l.strip().split("=", 1) for l in open(os.path.join(ROOT, ".env")) if "=" in l and not l.startswith("#"))
        key = env.get("OPENROUTER_API_KEY", "").strip().strip('"')
        out = subprocess.run(["curl", "-s", "-m", "10", "-H", f"Authorization: Bearer {key}", "https://openrouter.ai/api/v1/credits"],
                             capture_output=True, text=True).stdout
        d = json.loads(out)["data"]
        return d["total_usage"], d["total_credits"] - d["total_usage"]
    except Exception:
        return None, None


def build():
    used, left = balance()
    L = ["# 实验记录（自动生成）", "",
         f"更新时间：{time.strftime('%Y-%m-%d %H:%M')}。由 scripts/build_experiment_log.py 从 results/*/runs.jsonl 生成，重跑即可刷新。",
         (f"OpenRouter 累计花费 ${used:.2f}，余额 ${left:.2f}。" if used is not None else "OpenRouter 余额：读取失败。"), "",
         "## 1. 共同设置", "",
         "- 被测模型：GPT-6.2 Sol、Claude Sonnet 5.5、Qwen4 Max、Gemini 4 Hydrogen（各自原厂服务商，不允许 fallback），DeepSeek V4 Pro（第三方 fp8/bf16 托管；官方接口被账户隐私设置排除）。",
         "- 框架：自写 Agent loop，经 OpenRouter 调用；工具 list_files、read_file、run_python（沙盒，不能联网）；同一份 system prompt，不针对模型调优。",
         "- 判分：代码判分，标准答案由求解脚本生成；判分器上线前用参考答案（必须满分）和故意做错的样本（必须扣分）测试。",
         "- 严格通过：一道题的所有字段或规则全对。", "",
         "## 2. 各题组：素材、设计和结果", ""]
    for key, name, path, excl, src, design, scored in SUITES:
        rows = [r for r in load(path) if (r.get("task") or r.get("ticker")) not in excl]
        items = sorted({r.get("task") or r.get("ticker") for r in rows})
        L += [f"### {key} {name}", "",
              f"- 素材：{src}", f"- 设计：{design}", f"- 判分：{scored}",
              f"- 题目：{', '.join(items)}（共 {len(items)} 题，每题每模型 1 次）" + (f"；不计分：{', '.join(sorted(excl))}" if excl else ""),
              f"- 结果文件：{path}", ""] + suite_table(rows) + [""]

    L += ["## 3. 投行原版 PPT", "",
          "- 素材：SEC 公开的私有化交易文件（SC 13E-3）附件里，投行给董事会或特别委员会的原版材料。每个案例取 3 页作为标准答案。原版图片只在本地，不发布。",
          "- 输入还原：原版只有结果，没有底稿。反推隐藏输入，使原版每个数字都能由求解脚本复现；原版自身的四舍五入差异写进答案文件并给容差。",
          "- 模型拿到：模板 template.pptx（不含 logo）、CSV 和说明文件、MD 写的每页要求（00_brief.md）。要做出 board_pages.pptx 并回复一句关键结论。",
          "- 判分：代码检查（数字、表格结构、字体配色、页码、脚注、重叠）。测试版本 4 个案例均满分；逐条故意改错，只有对应检查失败。人工盲评另计。",
          "- 设置：60 步上限，单次输出上限 32,000 token，被截断时最多提醒两次分段发送（GS-1 的 GPT、Claude、Qwen 首跑为 16,000 上限，未触发）。单次花费上限 $1.20。", "",
          "| 案例 | 文档代号 | 原版材料 | 3 页内容 | 检查项 |", "|---|---|---|---|---|"]
    L += [f"| {c} | {code} | {src} | {pages} | {n} |" for c, code, src, pages, n in IB_CASES]
    ib = load("results/ib_pilot/runs.jsonl", dedupe=False)
    for c, code, *_ in IB_CASES:
        L += ["", f"### {c}（{code}）", ""] + ib_table(ib, c)
    L += ["", "GS-1 中 Gemini 首跑因两次超过 16,000 token 输出上限、未发工具调用而判为放弃（花费 $0.37），已从 runs.jsonl 移出，存于 results/ib_pilot/superseded/。", ""]

    L += ["## 4. 收尾提示实验（DeepSeek V4 Pro，GS-1）", "",
          "- 问题：DeepSeek 在 GS-1 第 35 步已做完三页，之后反复检查到 60 步用完，没有交最终答复。",
          "- 方案：第 45 步时发一条固定提示，告知已用步数，若交付物已完成就停止检查并答复。",
          "- 设置：两组各 3 次，其余设置相同；单次上限 $0.25，总上限 $1.50。", "",
          "| 组别 | 运行 | 结果 | 代码检查 | 步数 | 用时 | 花费 |", "|---|---|---|---|---|---|---|"]
    for tag, arm in (("ib_stop_ctrl", "不加提示"), ("ib_stop_notice", "加提示（第 45 步）")):
        rs = load(f"results/{tag}/runs.jsonl", dedupe=False)
        if not rs:
            L.append(f"| {arm} | 进行中 | | | | | |")
        for r in sorted(rs, key=lambda x: x["run"]):
            L.append(f"| {arm} | r{r['run']} | {r['termination']} | {r['n_ok']}/{r['n_total']} | {r['steps']} | {fmt_s(r['seconds'])} | ${r['cost']:.2f} |")

    L += ["", "## 5. 已设计、未运行", "",
          "- 能源行业首次覆盖报告（E-A、E-B）：10 份来源、10 张表、1 个工作簿、20 页 PPT，468 项检查；参考答案通过，86 个单项故意改错均被抓到。未跑，原因是预算和时间。", "",
          "## 6. 校准和冒烟测试（不计分）", ""]
    for tag, note in (("smoke", "L1 冒烟测试"), ("smoke2", "L1 冒烟测试（含 fp4 托管那次）"), ("l3_smoke", "L3 冒烟测试"),
                      ("l4_smoke", "L4 冒烟测试"), ("cov_mock", "契约题假客户端")):
        rs = load(f"results/{tag}/runs.jsonl")
        if note and rs:
            L.append(f"- {note}：results/{tag}，{len(rs)} 次，花费 ${sum(r.get('cost') or 0 for r in rs):.3f}")
    open(OUT, "w").write("\n".join(L) + "\n")
    return OUT


if __name__ == "__main__":
    if "--watch" in sys.argv:
        n = int(sys.argv[sys.argv.index("--watch") + 1])
        while True:
            build()
            time.sleep(n)
    print(build())
