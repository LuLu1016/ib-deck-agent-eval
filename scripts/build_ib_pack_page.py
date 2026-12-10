"""Local comparison page for a real-deck case: each real page beside its brief section,
plus the data files, house rules, automatic checks, human rubric and rounding notes.

Local only: it embeds the real filed page images, so it is never published.
Usage: build_ib_pack_page.py CASE TEST_BUILD.pptx   (CASE = JPM-1, GS-1 or BOFA-1)
"""
import base64
import csv
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade_ib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUBRIC = [
    ("格式准确性", "是否照 MD 说明做：版式、页面元素齐全、顺序、数字格式、脚注、来源行、页码。"),
    ("样式美观性", "对齐、留白、字号层次、配色是否克制统一，有没有重叠或溢出。"),
    ("信息层次", "读者能否一眼看到重点：标题、分组、小计、高亮是否起作用。"),
    ("内容正确", "数字、计算口径和文字是否正确，前后页是否一致。"),
    ("可以直接发给 MD", "不改就能放进董事会材料吗？1 = 要重做，5 = 直接可用。"),
]


def esc(s):
    return html.escape(str(s))


def md_block(text):
    """Very small markdown: headings, lists, tables, paragraphs."""
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[-| ]+\|$", lines[i]):
                    rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            out.append("<table>" + "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows) + "</table>")
            continue
        if ln.startswith("#"):
            n = len(ln) - len(ln.lstrip("#"))
            out.append(f"<h{min(n + 2, 6)}>{esc(ln.lstrip('# '))}</h{min(n + 2, 6)}>")
        elif re.match(r"^\s*(\d+\.|-)\s", ln):
            items = []
            while i < len(lines) and (re.match(r"^\s*(\d+\.|-)\s", lines[i]) or (lines[i].startswith("   ") and items)):
                if re.match(r"^\s*(\d+\.|-)\s", lines[i]):
                    items.append(re.sub(r"^\s*(\d+\.|-)\s", "", lines[i]))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            out.append("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul>")
            continue
        elif ln.strip():
            para = [ln]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(#|\||\s*(\d+\.|-)\s)", lines[i + 1]):
                i += 1
                para.append(lines[i])
            out.append(f"<p>{esc(' '.join(para))}</p>")
        i += 1
    return "\n".join(out)


def main(case, test_build):
    gold = json.load(open(os.path.join(ROOT, "data", "gold", grade_ib.CASES[case])))
    pack = os.path.join(ROOT, "data", "task_files_ib", case)
    brief = open(os.path.join(pack, "00_brief.md")).read()
    parts = re.split(r"(?m)^## ", brief)
    head, rules, pages = parts[0], "", []
    for p in parts[1:]:
        if p.startswith("Page"):
            pages.append("## " + p)
        elif p.startswith("House rules"):
            rules = "## " + p
    tail = ""
    if pages and "When you are done" in pages[-1]:
        k = pages[-1].index("When you are done")
        pages[-1], tail = pages[-1][:k], pages[-1][k:]
    checks = grade_ib.grade(test_build, gold, "")
    by_page = {}
    for g, n, ok, d in checks:
        by_page.setdefault(g, []).append(n)

    body = [f"<h1>{esc(case)}：真实页面与题面对照</h1>",
            f"<p class=note>来源：{esc(gold['source']['filing'])}。本页嵌入了真实申报页面截图，只在本地使用，不发布。</p>",
            "<h2>给模型的材料</h2><ul>"]
    for f in sorted(os.listdir(pack)):
        body.append(f"<li><code>{esc(f)}</code></li>")
    body.append("</ul>")
    body.append(f"<div class=brief>{md_block(head)}</div>")
    body.append(f"<h2>公司规则（每页适用）</h2><div class=brief>{md_block(rules)}</div>")
    for i, (img, sec) in enumerate(zip(gold["images"], pages)):
        b64 = base64.b64encode(open(os.path.join(ROOT, img), "rb").read()).decode()
        ck = by_page.get(f"page{i + 1}", [])
        glob = [n for n in by_page.get("global", []) if n.startswith(f"P{i + 1}_")]
        body.append(f"<h2>第 {i + 1} 页</h2><div class=row><div class=img><img src='data:image/jpeg;base64,{b64}'>"
                    f"<p class=cap>真实页面（标准答案）</p></div><div class=brief>{md_block(sec)}"
                    f"<details><summary>自动检查 {len(ck) + len(glob)} 项</summary><ul>"
                    + "".join(f"<li><code>{esc(n)}</code></li>" for n in glob + ck) + "</ul></details></div></div>")
    if tail:
        body.append(f"<div class=brief>{md_block(tail)}</div>")
    body.append("<h2>数据文件</h2>")
    for f in sorted(os.listdir(pack)):
        path = os.path.join(pack, f)
        if f.endswith(".csv"):
            rows = list(csv.reader(open(path)))
            body.append(f"<h3><code>{esc(f)}</code></h3><table>" + "".join(
                "<tr>" + "".join(f"<{'th' if k == 0 else 'td'}>{esc(c)}</{'th' if k == 0 else 'td'}>" for c in r) + "</tr>"
                for k, r in enumerate(rows)) + "</table>")
        elif f.endswith(".md") and f != "00_brief.md":
            body.append(f"<h3><code>{esc(f)}</code></h3><div class=brief>{md_block(open(path).read())}</div>")
    body.append("<h2>人工打分（每项 1 到 5 分，对照真实页面）</h2><table><tr><th>维度</th><th>看什么</th></tr>" +
                "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for a, b in RUBRIC) + "</table>"
                "<p>另做两两比较：两个模型的同一页并排，选更接近真实页面的一个。</p>")
    body.append(f"<h2>答案回复检查</h2><p>{esc(json.dumps(gold.get('answer', {'all_of': [['6,227'], ['8.9x']]}), ensure_ascii=False))}</p>")
    if gold.get("rounding_notes"):
        notes = gold["rounding_notes"]
        if isinstance(notes, dict):
            notes = [f"{k}: {v}" for k, v in notes.items()]
        body.append("<h2>和真实页面对不上的地方（取整）</h2><ul>" + "".join(f"<li>{esc(n)}</li>" for n in notes) + "</ul>")
    body.append(f"<p class=note>自动检查合计 {len(checks)} 项。测试版本只用来检验判分器，不是标准答案。</p>")

    css = """body{font-family:-apple-system,Helvetica,Arial,sans-serif;max-width:1400px;margin:24px auto;padding:0 20px;color:#222;line-height:1.45}
h1{font-size:24px}h2{margin-top:36px;border-bottom:1px solid #ddd;padding-bottom:4px}
.row{display:flex;gap:24px;align-items:flex-start}.img{flex:0 0 58%}.img img{width:100%;border:1px solid #ccc}
.brief{flex:1;font-size:14px}.cap{font-size:12px;color:#666;text-align:center}.note{color:#666;font-size:13px}
table{border-collapse:collapse;font-size:12px;margin:8px 0}td,th{border:1px solid #ddd;padding:3px 6px;text-align:left}
code{font-size:12px}details{margin-top:12px}summary{cursor:pointer;color:#345}"""
    out = os.path.join(ROOT, "review", f"ib_{case.lower().replace('-', '')}_pack.html")
    with open(out, "w") as f:
        f.write(f"<!DOCTYPE html><html lang=zh><head><meta charset=utf-8><title>{esc(case)} 对照</title><style>{css}</style></head><body>"
                + "\n".join(body) + "</body></html>")
    print(out, os.path.getsize(out) // 1024, "KB,", len(checks), "checks")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
