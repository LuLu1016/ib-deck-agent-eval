"""Download the first 10-Q filed after each company's 10-K and cut a distractor excerpt:
cover + condensed balance sheet + debt note(s) + equity comp note(s).
Output: data/raw/html10q/<TK>.htm, data/raw/md10q/<TK>.md, data/l2_extra/<TK>/05_subsequent_10q_excerpt.md
"""
import json, re, sys, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from html_to_md import convert
import slice_filings as S

UA = {"User-Agent": "comps-eval research script admin@example.org"}
filings = json.loads((ROOT / "config" / "filings.json").read_text())
H, M, X = ROOT / "data/raw/html10q", ROOT / "data/raw/md10q", ROOT / "data/l2_extra"
for d in (H, M, X):
    d.mkdir(parents=True, exist_ok=True)
meta = {}


def bs(lines):
    for i, l in enumerate(lines):
        if re.fullmatch(r"(?i)\s*(condensed )?consolidated balance sheets?( \(unaudited\))?\s*", l.strip()):
            if "|" in "\n".join(lines[i:i + 15]):
                end = next((k for k in range(i + 1, min(len(lines), i + 400))
                            if re.match(r"(?i)\s*(condensed )?consolidated statements? of", lines[k]) and len(lines[k]) < 110), i + 150)
                return "\n".join(lines[i:end]).strip()
    return ""


for tk, f in filings.items():
    sub = requests.get(f"https://data.sec.gov/submissions/CIK{f['cik']:010d}.json", headers=UA, timeout=30).json()
    r = sub["filings"]["recent"]
    cands = [(r["filingDate"][i], r["accessionNumber"][i], r["primaryDocument"][i], r["reportDate"][i])
             for i in range(len(r["form"])) if r["form"][i] == "10-Q" and r["filingDate"][i] > f["filed"]]
    if not cands:
        print(tk, "no later 10-Q"); continue
    fd, accn, doc, rep = sorted(cands)[0]
    url = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{accn.replace('-', '')}/{doc}"
    hp = H / f"{tk}.htm"
    if not hp.exists():
        hp.write_bytes(requests.get(url, headers=UA, timeout=60).content); time.sleep(0.3)
    md = convert(hp.read_text(errors="ignore"))
    (M / f"{tk}.md").write_text(md)
    lines = md.split("\n")
    notes = S.find_notes(lines)
    debt = [S.section(lines, notes, k) for k, n in enumerate(notes) if S.DEBT.search(n[2]) and not S.NOT_DEBT.search(n[2])]
    eq = [S.section(lines, notes, k) for k, n in enumerate(notes) if S.EQUITY.search(n[2]) and not S.NOT_EQUITY.search(n[2])]
    body = "\n\n---\n\n".join(x for x in [S.cover(lines), bs(lines)] + debt + eq if x)
    (X / tk).mkdir(exist_ok=True)
    (X / tk / "05_subsequent_10q_excerpt.md").write_text(body)
    meta[tk] = {"url": url, "filed": fd, "period": rep, "chars": len(body), "bs": bool(bs(lines)), "n_debt": len(debt), "n_eq": len(eq)}
    print(tk, rep, fd, len(body), "bs" if meta[tk]["bs"] else "NO-BS", len(debt), len(eq))
(ROOT / "config" / "filings_10q.json").write_text(json.dumps(meta, indent=1))
