"""Build Level 2 task files and gold from Level 1 + config/l2_perturb.json + the 10-Q distractor.

Out: data/task_files_l2/<TK>/{01..05}.md, data/gold/l2_inputs.json, data/gold/l2_gold.json, data/gold/l2_changes.md
Asserts every replacement hits the expected count and leaves no trace of the old value.
"""
import copy, json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from compute_gold import compute

spec = json.loads((ROOT / "config/l2_perturb.json").read_text())
inputs = json.loads((ROOT / "data/gold/inputs.json").read_text())
SRC, DST = ROOT / "data/task_files", ROOT / "data/task_files_l2"
if DST.exists():
    shutil.rmtree(DST)
log = []
NUM = re.compile(r"^\(?\s*\$?\s*\(?\s*[\d,]+(\.\d+)?\s*\)?\s*\)?$")


def fname(d, key):
    return next(p for p in d.iterdir() if p.name.startswith(key))


def set_path(obj, path, val):
    *head, last = path.split(".")
    for h in head:
        obj = obj[int(h)] if h.isdigit() else obj[h]
    old = obj[int(last)] if last.isdigit() else obj[last]
    if last.isdigit():
        obj[int(last)] = val
    else:
        obj[last] = val
    return old


def to_millions(cell):
    s = cell.strip()
    if not NUM.match(s) or not re.search(r"\d", s) or s in ("—", "-"):
        return cell
    neg = "(" in s
    v = float(re.sub(r"[^\d.]", "", s)) / 1000
    out = f"{v:,.1f}"
    out = ("$" if "$" in s else "") + out
    return f"({out})" if neg else out


def bs_millions(text):
    head, sep, bs = text.partition("\n\n---\n\n")
    assert sep, "no balance sheet separator"
    n_hdr = len(re.findall(r"(?i)in thousands", bs))
    assert n_hdr >= 1, "no 'in thousands' header in balance sheet"
    def hdr(m):
        h = m.group(0)
        h = re.sub(r"(?i)(in) thousands", lambda k: f"{k.group(1)} millions", h)
        return h if re.search(r"(?i)except (shares|share data|share and|share amounts)", h) else h[:-1] + "; share counts in thousands)"
    bs = re.sub(r"(?i)\(in thousands[^)]*\)", hdr, bs)
    rows, changed = [], 0
    for line in bs.split("\n"):
        if line.startswith("|") and not set(line) <= set("|-: "):
            cells = line.split("|")
            label = re.sub(r"\$ ?(\d{1,3}(?:,\d{3})+)", lambda k: f"$ {float(k.group(1).replace(',', '')) / 1000:,.1f}", cells[1])
            new = [cells[0], label] + [to_millions(c) if c.strip() else c for c in cells[2:]]
            changed += sum(a != b for a, b in zip(cells, new))
            line = "|".join(new)
        rows.append(line)
    return head + sep + "\n".join(rows), changed, n_hdr


l2 = copy.deepcopy(inputs)
for tk in inputs:
    d = DST / tk
    shutil.copytree(SRC / tk, d)
    extra = ROOT / "data/l2_extra" / tk / "05_subsequent_10q_excerpt.md"
    shutil.copy(extra, d / extra.name)
    b = spec["boundary"].get(tk)
    if b:
        for key, old, new, cnt in b["replace"]:
            p = fname(d, key)
            t = p.read_text()
            assert t.count(old) == cnt, (tk, p.name, old, t.count(old), cnt)
            t = t.replace(old, new)
            assert old not in t and t.count(new) >= cnt, (tk, old)
            p.write_text(t)
        for path, val in b["inputs"].items():
            was = set_path(l2[tk], path, val)
            log.append(f"| {tk} | {b['why']} | `{path}`: {was} -> {val} |")
    if tk in spec["bs_to_millions"]:
        p = fname(d, "01")
        t, n, h = bs_millions(p.read_text())
        p.write_text(t)
        c = l2[tk]
        for k in ("cash", "st_investments", "preferred", "nci"):
            c[k] = int(round(round(c[k] / 1e6, 1) * 1e6))
        log.append(f"| {tk} | balance sheet rescaled from thousands to millions (1 decimal), {n} cells | cash, STI, preferred, NCI rounded to 0.1M |")
    l2[tk]["flags"] = l2[tk].get("flags", []) + ["L2: 10-Q distractor added (05)"]

gold = {tk: compute(c) for tk, c in l2.items()}
(ROOT / "data/gold/l2_inputs.json").write_text(json.dumps(l2, indent=1))
(ROOT / "data/gold/l2_gold.json").write_text(json.dumps(gold, indent=1))
g1 = json.loads((ROOT / "data/gold/gold.json").read_text())
lines = ["# Level 2 changes vs Level 1", "", "| Ticker | Change | Gold input |", "|---|---|---|"] + log + ["", "## Gold fields that moved", "",
         "| Ticker | Field | L1 | L2 |", "|---|---|---|---|"]
for tk in gold:
    for f, v in gold[tk].items():
        if abs(v - g1[tk][f]) > 1e-9:
            lines.append(f"| {tk} | {f} | {g1[tk][f]} | {v} |")
(ROOT / "data/gold/l2_changes.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
