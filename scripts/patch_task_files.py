"""Append borrowings notes that slice_filings.py missed (debt split across two notes).

Run after slice_filings.py. Idempotent: skips if the note is already in the file.
"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRA = {  # ticker: (start heading, next heading) in data/raw/md/<TK>.md
    "SMCI": ("Note 8. Lines of Credit, Revolving Credit Facilities, and Term Loans", "Note 9. Convertible Notes"),
    "ADTN": ("Note 10 – Credit Agreement", "Note 11 – Convertible Senior Notes and Capped Calls"),
}
for tk, (start, end) in EXTRA.items():
    lines = open(os.path.join(ROOT, "data", "raw", "md", f"{tk}.md")).read().split("\n")
    i = max(k for k, l in enumerate(lines) if l.strip() == start)   # last hit = notes, not table of contents
    j = next(k for k in range(i + 1, len(lines)) if lines[k].strip() == end)
    block = "\n".join(lines[i:j]).strip()
    out = os.path.join(ROOT, "data", "task_files", tk, "02_debt_footnote.md")
    cur = open(out).read()
    if start in cur:
        print(tk, "already patched"); continue
    open(out, "w").write(cur.rstrip() + "\n\n" + block + "\n")
    print(tk, f"added {j - i} lines ({len(block)} chars)")
