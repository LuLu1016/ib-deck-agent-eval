"""Build the human review workbook data/gold/review_sheet.xlsx (and gold_summary.md).

Sheet 1 "1 数字核对": one question per input number: what it is, as of which date,
  where in which 10-K section to find it, which formula it feeds.
Sheet 2 "2 需要你判断": rule judgment calls, one per row.
Sheet 3 "3 计算过程": per company, each formula with the numbers plugged in.
Sheet 4 "公式说明": the formulas.
Keeps answers already typed (matched on 编号).
"""
import json, os, re
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "data", "gold")
TF = os.path.join(ROOT, "data", "task_files")
inputs = json.load(open(os.path.join(G, "inputs.json")))
gold = json.load(open(os.path.join(G, "gold.json")))
filings = json.load(open(os.path.join(ROOT, "config", "filings.json")))
policy = json.load(open(os.path.join(ROOT, "config", "policy.json")))
order = [t for t in policy["companies"]["tech"] + policy["companies"]["health"] if t in inputs]
OUT = os.path.join(G, "review_sheet.xlsx")

F_OFFER = "F1 收购价 = 1.5 × 收盘价"
F_FD = "F2 完全稀释股数 = 基本股数 + 期权稀释 + RSU/PSU + 可转债稀释"
F_OPT = "F3 期权稀释 = 数量 × (收购价 − 行权价) / 收购价，仅当行权价 < 收购价"
F_RSU = "F4 RSU/PSU 稀释 = 未归属数量（1:1）"
F_CONV = "F5 可转债稀释：C = 1000 / 转换率；若收购价 > C，则 本金/C − 本金/收购价，否则 0"
F_DEBT = "F6 总债务 = 所有借款本金之和（可转债 + 其他借款）"
F_CASH = "F7 现金 = 现金及等价物 + 流动短期投资"
F_EV = "F8 EV = 收购价 × 完全稀释股数 + 总债务 + 优先股 + 少数股东权益 − 现金"
FORMULAS = [F_OFFER, F_FD, F_OPT, F_RSU, F_CONV, F_DEBT, F_CASH, F_EV]

# Judgment calls (rule interpretation, not lookup)
JUDGE = [
    ("NET", "NET 约 2.5M 份绩效期权是否已包含在期权总表的 5,661k 里？我们假设已包含，没有另加。", "Note 10 股权激励", "performance", "若未包含，期权稀释会偏少"),
    ("TVTX", "TVTX 短期投资用资产负债表的 229.761M，而不是 XBRL 标签里的 145M，对吗？", "资产负债表", "Short-term investments", "影响现金和 EV 约 85M"),
    ("SMCI", "SMCI 的 7% 强制可转换优先股，按账面价值 4,226.258M 加进 EV，对吗？（规则写的是优先股按账面计入）", "资产负债表 / Note 12", "Mandatory Convertible Preferred", "EV 差约 4,226M"),
    ("SMCI", "SMCI 银行借款用 Note 8 表中各授信的未偿金额合计 4,056.148M（等于资产负债表两行之和）。Note 8 已补进模型的债务文件，可以接受吗？", "Note 8 / 资产负债表", "Total lines of credit and term loans", "总债务和 EV 差约 4,056M"),
    ("SMCI", "SMCI 2023 CEO 绩效期权（5,000,000 份 @ $45.00）是否已包含在期权区间表里？我们假设已包含。", "Note 12 股权激励", "2023 CEO Performance", "期权稀释"),
    ("ADTN", "ADTN「Short-term investments - deferred compensation」35.174M 是递延薪酬信托资产。按规则字面算进现金，对吗？", "资产负债表", "deferred compensation", "现金和 EV 差约 35M"),
    ("ADTN", "ADTN 未归属数 1,967k 里含限制性股票（可能已算进封面股数），但报表没有拆分。整数计入 1:1，可以接受吗？", "股权激励附注", "Unvested PSUs, RSUs and restricted stock", "可能重复计算一小部分"),
    ("ADTN", "ADTN 可赎回少数股东权益 373.328M 计入 EV，对吗？", "资产负债表", "Redeemable non-controlling interest", "EV 差约 373M"),
    ("CMRC", "CMRC 封面只给了四舍五入的「82.2 million」股，直接用 82,200,000，可以接受吗？", "封面页", "82.2 million", "误差 < 0.1%，在 0.5% 容差内"),
    ("BL", "BL 的 RSU/PSU 分在 5 张表里（3,267k + 218k + 235k + 377k + 19k = 4,116k），这 5 张表之间没有重叠，对吗？", "股权激励附注", "Unvested", "RSU 稀释"),
    ("GH", "GH 期权表第一列 13,181,189 是「可授予股数」，第二列 4,548,494 才是期权数量，对吗？", "股权激励附注", "Balance as of December 31, 2025", "期权稀释"),
    ("LMAT", "LMAT 可转债用调整后的转换率 8.3676（因分红调整），而不是初始的 8.3521，对吗？", "债务附注", "8.3676", "转换价 119.51 vs 119.73，结果都在价内"),
]


def note_title(t, f):
    p = os.path.join(TF, t, f)
    return open(p).readline().strip().lstrip("#").strip() if os.path.exists(p) else ""


def cover_date(t):
    s = open(os.path.join(TF, t, "01_cover_and_balance_sheet.md")).read()[:20000]
    for sent in re.split(r"(?<=\.)\s", s):
        if "outstanding" in sent.lower() and re.search(r"[\d,]{7,}", sent):
            for d in re.findall(r"([A-Z][a-z]+ \d{1,2}, 20\d\d)", sent):
                if not d.startswith(("June 30", "December 31")):
                    return d
    return ""


def n(x):
    return f"{x:,.0f}"


def m(x):
    return f"${x / 1e6:,.3f}M"


rows = []  # dict per check
for t in order:
    c, g = inputs[t], gold[t]
    pe = c["period_end"]
    url = filings[t]["url"]
    debt_note = note_title(t, "02_debt_footnote.md")
    eq_note = note_title(t, "03_equity_comp_footnote.md")
    k = 0

    def add(q, val, where, find, formula):
        nonlocal_k[0] += 1
        rows.append(dict(id=f"{t}-{nonlocal_k[0]:02d}", t=t, q=q, val=val, where=where, find=find, f=formula, url=url))

    nonlocal_k = [0]
    add(f"{t} 在 {pe}（财年末，若休市取之前最后交易日）的收盘价是多少？", f"${c['period_close']}",
        "Yahoo Finance / Nasdaq 历史价格（不在财报里）", "Historical data", F_OFFER)
    cd = cover_date(t) or "封面日期"
    add(f"{t} 10-K 封面页上，截至 {cd} 的普通股流通股数是多少？（多类别要相加）", n(c["basic_shares"]["value"]),
        "10-K 封面页（第 1 页）", "outstanding", F_FD)
    for i, r in enumerate(c["option_rows"]):
        if len(c["option_rows"]) > 1:
            q = f"{t} 截至 {pe} 期权按行权价区间表第 {i + 1} 行：未行权期权数量和加权平均行权价是多少？"
        else:
            q = f"{t} 截至 {pe} 未行权期权（outstanding，非仅可行权）数量和加权平均行权价是多少？"
        add(q, f"{n(r['n'])} 份 @ ${r['strike']}", f"{eq_note}（期权变动表 / 区间表）",
            "Outstanding as of / Balance as of", F_OPT)
    for r in c["rsu_psu"]:
        add(f"{t} 截至 {pe} 未归属的 RSU/PSU 数量是多少？（来源：{r['src'].split(': ', 1)[-1]}）", n(r["n"]),
            f"{eq_note}（RSU / PSU 变动表）", "Unvested / Nonvested / Balance", F_RSU)
    for s in c["converts"]:
        add(f"{t} 截至 {pe}，{s['name']} 的未偿本金是多少？", m(s["principal"]),
            f"{debt_note}（本金表或正文）", "principal", F_CONV + "；" + F_DEBT)
        add(f"{t} {s['name']} 的转换率（每 $1,000 本金可换股数）是多少？", f"{s['rate_per_1000']}（C = ${1000 / s['rate_per_1000']:.2f}）",
            f"{debt_note}（正文）", "conversion rate", F_CONV)
    for s in c["other_debt"]:
        add(f"{t} 截至 {pe}，{s['name']} 的未偿本金是多少？", m(s["principal"]), "资产负债表 / 债务附注", s["name"], F_DEBT)
    add(f"{t} 截至 {pe} 资产负债表上的现金及现金等价物是多少？", m(c["cash"]), "资产负债表（流动资产）", "Cash and cash equivalents", F_CASH)
    add(f"{t} 截至 {pe} 资产负债表上流动的短期投资 / 有价证券是多少？", m(c["st_investments"]),
        "资产负债表（流动资产）", "investments / marketable securities", F_CASH)
    if c["preferred"]:
        add(f"{t} 截至 {pe} 资产负债表上优先股的账面价值是多少？", m(c["preferred"]), "资产负债表（股东权益）", "Preferred", F_EV)
    if c["nci"]:
        add(f"{t} 截至 {pe} 资产负债表上少数股东权益是多少？", m(c["nci"]), "资产负债表", "noncontrolling / non-controlling", F_EV)

# keep answers already typed
prev = {}
if os.path.exists(OUT):
    try:
        wb0 = load_workbook(OUT)
        for name in wb0.sheetnames[:2]:
            ws0 = wb0[name]
            hdr = [c.value for c in ws0[1]]
            if "编号" in hdr and "对吗？(y/n)" in hdr:
                i, a, b = hdr.index("编号") + 2, hdr.index("对吗？(y/n)"), hdr.index("备注")  # key on question text (column C), IDs shift when rows are added
                for r in ws0.iter_rows(min_row=2, values_only=True):
                    prev[r[i]] = (r[a], r[b])
    except Exception:
        pass

wb = Workbook()
HEAD = Font(bold=True, color="FFFFFF")
FILL = PatternFill("solid", fgColor="305496")
WRAP = Alignment(wrap_text=True, vertical="top")


def sheet(ws, header, data, widths):
    ws.append(header)
    for c in ws[1]:
        c.font, c.fill, c.alignment = HEAD, FILL, WRAP
    for r in data:
        ws.append(r)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = WRAP
    ws.freeze_panes = "C2"


ws = wb.active
ws.title = "1 数字核对"
data = []
for r in rows:
    ok, cm = prev.get(r["q"], (None, None))
    data.append([r["id"], r["t"], r["q"], r["val"], r["where"], r["find"], r["f"], r["url"], ok, cm])
sheet(ws, ["编号", "公司", "要核对的问题（数字名称 + 时间）", "我们的数值", "去哪里找（10-K 哪部分）", "Ctrl+F 搜索词", "用在哪个公式", "10-K 链接", "对吗？(y/n)", "备注"],
      data, [10, 7, 60, 22, 34, 24, 46, 30, 10, 30])

ws2 = wb.create_sheet("2 需要你判断")
data = []
for i, (t, q, where, find, impact) in enumerate(JUDGE, 1):
    jid = f"J{i:02d}"
    ok, cm = prev.get(q, (None, None))
    data.append([jid, t, q, where, find, impact, filings[t]["url"], ok, cm])
sheet(ws2, ["编号", "公司", "需要你判断的问题（我们当前的做法）", "去哪里看", "Ctrl+F 搜索词", "如果改，会影响什么", "10-K 链接", "对吗？(y/n)", "备注"],
      data, [7, 7, 70, 22, 26, 30, 30, 10, 30])

ws3 = wb.create_sheet("3 计算过程")
data = []
for t in order:
    c, g = inputs[t], gold[t]
    o = round(c["period_close"] * 1.5, 4)
    data.append([t, "F1 收购价", f"1.5 × {c['period_close']}", f"${o}"])
    opt = " + ".join(f"{r['n'] / 1e6:.3f}×({o}−{r['strike']})/{o}" for r in c["option_rows"] if r["strike"] < o) or "全部价外 = 0"
    data.append([t, "F3 期权稀释（M 股）", opt, g["option_dilution_m"]])
    data.append([t, "F4 RSU/PSU（M 股）", " + ".join(f"{r['n'] / 1e6:.3f}" for r in c["rsu_psu"]), g["rsu_dilution_m"]])
    parts = []
    for s in c["converts"]:
        C = 1000 / s["rate_per_1000"]
        P = s["principal"] / 1e6
        parts.append(f"{s['name']}: C={C:.2f} {'< 收购价，' + f'{P:.2f}/{C:.2f}−{P:.2f}/{o}' if o > C else '≥ 收购价，0'}")
    data.append([t, "F5 可转债稀释（M 股）", "；".join(parts) or "无", g["convert_dilution_m"]])
    data.append([t, "F2 完全稀释股数（M）", f"{g['basic_shares_m']} + {g['option_dilution_m']} + {g['rsu_dilution_m']} + {g['convert_dilution_m']}", g["fully_diluted_shares_m"]])
    debts = [s["principal"] / 1e6 for s in c["converts"]] + [s["principal"] / 1e6 for s in c["other_debt"]]
    data.append([t, "F6 总债务（$M）", " + ".join(f"{d:,.2f}" for d in debts) or "0", g["total_debt_musd"]])
    data.append([t, "F7 现金（$M）", f"{c['cash'] / 1e6:,.3f} + {c['st_investments'] / 1e6:,.3f}", g["cash_and_sti_musd"]])
    pn = (c["preferred"] + c["nci"]) / 1e6
    data.append([t, "F8 EV（$M）", f"{o} × {g['fully_diluted_shares_m']} + {g['total_debt_musd']:,.2f} + {pn:,.2f} − {g['cash_and_sti_musd']:,.2f}", g["ev_musd"]])
sheet(ws3, ["公司", "步骤", "代入数字", "结果"], data, [7, 22, 90, 14])

ws4 = wb.create_sheet("公式说明")
sheet(ws4, ["公式"], [[f] for f in FORMULAS] + [["容差：每个字段相对误差 ≤ 0.5%"],
      ["忽略：capped call、note hedge 及其认股权证、其他认股权证、ESPP"],
      ["单位：金额 $M 保留 2 位小数；股数 M 保留 3 位小数"]], [100])
wb.save(OUT)

# markdown summary
hdr = "| Ticker | Offer $ | Basic M | Options M | RSU/PSU M | Convert M | Fully diluted M | Debt $M | Cash+STI $M | Pref+NCI $M | EV $M |\n|---|---|---|---|---|---|---|---|---|---|---|\n"
lines = []
for t in order:
    g = gold[t]
    pn = (inputs[t]["preferred"] + inputs[t]["nci"]) / 1e6
    lines.append(f"| {t} | {g['offer_price']} | {g['basic_shares_m']} | {g['option_dilution_m']} | {g['rsu_dilution_m']} | {g['convert_dilution_m']} | "
                 f"{g['fully_diluted_shares_m']} | {g['total_debt_musd']:,.2f} | {g['cash_and_sti_musd']:,.2f} | {pn:,.2f} | {g['ev_musd']:,.2f} |")
open(os.path.join(G, "gold_summary.md"), "w").write(hdr + "\n".join(lines) + "\n")
print(len(rows), "number checks;", len(JUDGE), "judgment calls ->", OUT)
