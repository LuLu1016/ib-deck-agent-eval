"""Convert a 10-K HTML (inline XBRL) document into line-oriented Markdown.

Text blocks become paragraphs; <table> elements become Markdown tables with the
'$', ')' and '%' fragments that SEC filings put in separate cells merged back.
"""
import re
import sys
import warnings

from bs4 import BeautifulSoup, NavigableString, Tag, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "br", "tr"}


def clean(s):
    s = s.replace("\xa0", " ").replace("​", "")
    return re.sub(r"\s+", " ", s).strip()


def table_to_md(tbl):
    rows = []
    for tr in tbl.find_all("tr"):
        cells = [clean(td.get_text(" ")) for td in tr.find_all(["td", "th"])]
        merged = []
        for c in cells:
            if not c:
                continue
            if c in (")", "%", ")%") and merged:
                merged[-1] += c
            elif merged and merged[-1] in ("$", "(", "$(", "($"):
                merged[-1] = (merged[-1] + c).replace("$(", "($")
            else:
                merged.append(c)
        if merged:
            rows.append(merged)
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    if width == 1:
        return "\n".join(r[0] for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    out = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
    out += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(out)


def convert(html):
    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style"]):
        t.decompose()
    hidden = soup.find_all(style=re.compile(r"display:\s*none"))
    for h in hidden:
        h.decompose()
    body = soup.body or soup
    lines = []
    buf = []

    def flush():
        txt = clean("".join(buf))
        if txt:
            lines.append(txt)
        buf.clear()

    def walk(node):
        for child in node.children:
            if isinstance(child, NavigableString):
                buf.append(str(child))
            elif isinstance(child, Tag):
                if child.name == "table":
                    flush()
                    md = table_to_md(child)
                    if md:
                        lines.append("")
                        lines.append(md)
                        lines.append("")
                elif child.name in BLOCK:
                    flush()
                    walk(child)
                    flush()
                else:
                    walk(child)

    walk(body)
    flush()
    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text)


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, "rb") as fh:
        md = convert(fh.read())
    with open(dst, "w") as fh:
        fh.write(md)
    print(dst, len(md))
