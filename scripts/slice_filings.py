"""Cut each company's 10-K Markdown into the 4 files the agent sees.

data/tasks_files/<TICKER>/
  01_cover_and_balance_sheet.md
  02_debt_footnote.md
  03_equity_comp_footnote.md
  04_eps_footnote.md
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MD = ROOT / "data" / "raw" / "md"
OUT = ROOT / "data" / "task_files"

HEAD = re.compile(r"^(?:note\s*)?\(?(\d{1,2})\)?\s*[\.\:\-–—]?\s+([A-Za-z][^|]{2,95})$", re.I)
DEBT = re.compile(r"debt|convertible|borrow|financing arrangement|notes payable|indebtedness", re.I)
NOT_DEBT = re.compile(r"marketable|investments|securities", re.I)
EQUITY = re.compile(r"stock-based|share-based|stockholders|shareholders|equity incentive|compensation plan|^equity$|stock incentive|stock plans", re.I)
NOT_EQUITY = re.compile(r"non-marketable|securities|offerings|method|per share|earnings", re.I)
EPS = re.compile(r"per share|per common share|earnings per|loss per", re.I)
EPS_LINE = re.compile(r"^(net (income|loss|income \(loss\)|\(loss\) income)|basic and diluted|earnings( \(loss\))?)[^|]{0,40}per (common )?share", re.I)


def find_notes(lines):
    """Return [(line_index, number, title)] for note headings inside the financial statements."""
    bs = [i for i, l in enumerate(lines) if re.fullmatch(r"(?i)\s*consolidated balance sheets?\s*", l)]
    start = bs[0] if bs else 0
    heads = []
    for i in range(start, len(lines)):
        l = lines[i].strip()
        if re.fullmatch(r"\(?\d{1,2}\)?\.?", l) and i + 1 < len(lines) and 2 < len(lines[i + 1].strip()) < 95:
            l = l + " " + lines[i + 1].strip()  # number and title on separate lines
        m = HEAD.match(l)
        if m and len(l) < 110 and not l.endswith(".") or (m and re.match(r"(?i)note", l)):
            heads.append((i, int(m.group(1)), m.group(2).strip()))
    # keep the longest increasing run of note numbers (drops stray numbered lines)
    best, cur = [], []
    for h in heads:
        if cur and cur[-1][1] < h[1] <= cur[-1][1] + 2 and h[0] > cur[-1][0]:
            cur.append(h)
        elif h[1] == 1:
            cur = [h]
        else:
            continue
        if len(cur) > len(best):
            best = list(cur)
    return best


def section(lines, notes, idx):
    i = notes[idx][0]
    j = notes[idx + 1][0] if idx + 1 < len(notes) else min(len(lines), i + 400)
    return "\n".join(lines[i:j]).strip()


def balance_sheet(lines):
    for i, l in enumerate(lines):
        if re.fullmatch(r"(?i)\s*consolidated balance sheets?\s*", l):
            window = "\n".join(lines[i:i + 15])
            if "|" in window:
                end = next((k for k in range(i + 1, min(len(lines), i + 400))
                            if re.match(r"(?i)\s*consolidated statements? of", lines[k]) and len(lines[k]) < 90), i + 150)
                return "\n".join(lines[i:end]).strip()
    return ""


def cover(lines):
    end = next((k for k, l in enumerate(lines[:600]) if re.search(r"(?i)documents incorporated by reference", l)), 150)
    return "\n".join(lines[:end + 3]).strip()


def build(tk):
    lines = open(MD / f"{tk}.md").read().split("\n")
    notes = find_notes(lines)
    debt = [section(lines, notes, k) for k, n in enumerate(notes) if DEBT.search(n[2]) and not NOT_DEBT.search(n[2])]
    eq = [section(lines, notes, k) for k, n in enumerate(notes) if EQUITY.search(n[2]) and not NOT_EQUITY.search(n[2])]
    eps = [section(lines, notes, k) for k, n in enumerate(notes) if EPS.search(n[2])]
    if not eps:  # EPS described inside the accounting policies note
        for i, l in enumerate(lines):
            if EPS_LINE.match(l.strip()) and len(l) < 120 and i > len(lines) * 0.4:
                eps.append("\n".join(lines[i:i + 40]).strip())
                break
    files = {
        "01_cover_and_balance_sheet.md": cover(lines) + "\n\n---\n\n" + balance_sheet(lines),
        "02_debt_footnote.md": "\n\n---\n\n".join(debt),
        "03_equity_comp_footnote.md": "\n\n---\n\n".join(eq),
        "04_eps_footnote.md": "\n\n---\n\n".join(eps),
    }
    d = OUT / tk
    d.mkdir(parents=True, exist_ok=True)
    report = {}
    for name, body in files.items():
        (d / name).write_text(body)
        report[name] = len(body)
    titles = {"debt": [n[2][:40] for n in notes if DEBT.search(n[2]) and not NOT_DEBT.search(n[2])],
              "equity": [n[2][:40] for n in notes if EQUITY.search(n[2]) and not NOT_EQUITY.search(n[2])]}
    return report, len(notes), titles


if __name__ == "__main__":
    pol = json.loads((ROOT / "config" / "policy.json").read_text())
    for tk in pol["companies"]["tech"] + pol["companies"]["health"]:
        rep, n, titles = build(tk)
        total = sum(rep.values())
        print(f"{tk:5} notes:{n:2} | " + " ".join(f"{k[:2]}:{v//1000}k" for k, v in rep.items())
              + f" | total ~{total//4000}k tokens | debt={titles['debt']} equity={titles['equity']}")
