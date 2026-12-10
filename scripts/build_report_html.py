"""Convert report/feishu_draft.md to a self-contained HTML file (images inlined as base64).

Handles only what the report uses: headings, paragraphs, lists, tables, images, bold, inline code, links.
Usage: python scripts/build_report_html.py [out.html]
"""
import base64
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "report/feishu_draft.md"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "report/report_final.html"

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2" target="_blank">\1</a>', t)
    return t

def img(alt, path):
    p = (SRC.parent / path).resolve()
    mime = "image/png" if p.suffix == ".png" else "image/jpeg"
    data = base64.b64encode(p.read_bytes()).decode()
    return f'<figure><img alt="{html.escape(alt)}" src="data:{mime};base64,{data}"></figure>'

def table(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    head, body = cells[0], cells[2:]
    out = ["<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"]
    for r in body:
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)

def convert(md):
    lines, out, i = md.splitlines(), [], 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1; continue
        m = re.match(r"(#{1,4}) (.*)", ln)
        if m:
            n = len(m.group(1)); out.append(f"<h{n}>{inline(m.group(2))}</h{n}>"); i += 1; continue
        m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", ln)
        if m:
            out.append(img(m.group(1), m.group(2))); i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i]); i += 1
            out.append(table(rows)); continue
        if re.match(r"(- |\d+\. )", ln):
            tag = "ol" if ln[0].isdigit() else "ul"
            items = []
            while i < len(lines) and re.match(r"(- |\d+\. )", lines[i]):
                items.append(re.sub(r"^(- |\d+\. )", "", lines[i])); i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"); continue
        cls = ' class="caption"' if re.match(r"图 \d", ln) else ""
        out.append(f"<p{cls}>{inline(ln)}</p>"); i += 1
    return "\n".join(out)

CSS = """
body{font-family:-apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;max-width:980px;margin:40px auto;padding:0 24px;color:#1f1f1f;line-height:1.75;font-size:15px}
h1{font-size:26px;line-height:1.35;margin-bottom:6px}
h2{font-size:20px;margin-top:40px;border-bottom:1px solid #e5e5e5;padding-bottom:6px}
h3{font-size:16px;margin-top:28px}
table{border-collapse:collapse;width:100%;margin:12px 0 16px;font-size:14px}
th,td{border:1px solid #dcdcdc;padding:6px 9px;text-align:left;vertical-align:top}
th{background:#f4f6fa}
figure{margin:18px 0 4px}
figure img{width:100%;border:1px solid #eee}
p.caption{color:#555;font-size:13.5px;margin-top:2px}
code{background:#f3f3f3;padding:1px 4px;border-radius:3px;font-size:13px}
a{color:#257de0;text-decoration:none}
a:hover{text-decoration:underline}
"""

md = SRC.read_text()
title = re.search(r"^# (.*)", md, re.M).group(1)
doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>{CSS}</style></head>
<body>
{convert(md)}
</body></html>
"""
OUT.write_text(doc)
print(OUT, f"{OUT.stat().st_size/1e6:.1f} MB")
