"""Compact parameter fragments per company for gold extraction."""
import re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "data" / "task_files"
def frags(text, pat, w=110, n=8):
    out = []
    for m in re.finditer(pat, text, re.I):
        s = text[max(0, m.start() - w): m.end() + w].replace("\n", " ")
        if not any(s[20:80] in o for o in out):
            out.append(s)
        if len(out) >= n: break
    return out
def rows(text, pat, n=12):
    return [l[:170] for l in text.split("\n") if l.startswith("|") and re.search(pat, l, re.I)][:n]
for tk in sys.argv[1:]:
    d = R / tk
    f1 = (d / "01_cover_and_balance_sheet.md").read_text()
    f2 = (d / "02_debt_footnote.md").read_text()
    f3 = (d / "03_equity_comp_footnote.md").read_text()
    print(f"######## {tk}")
    print("COVER:", *frags(f1, r"\d{1,3}(,\d{3}){2,} shares", 90, 4), sep="\n  ")
    print("UNITS:", ", ".join(sorted(set(re.findall(r"(?i)in (thousands|millions)", f1 + f2 + f3)))))
    print("BS:", *rows(f1, r"^\| ?(cash|short-term|marketable|investments|available|convertible|long-term debt|debt|notes|term loan|current portion of (long-term )?debt|borrow|non-?controlling|redeemable|preferred stock|total current assets)", 16), sep="\n  ")
    print("DEBT ROWS:", *rows(f2, r"principal|notes due|notes|term loan|total|outstanding", 14), sep="\n  ")
    print("CONV:", *frags(f2, r"conversion rate (of|for|is|was)[^.]{0,80}?[\d.]+ shares|conversion price of (approximately )?\$\s?[\d,.]+", 100, 8), sep="\n  ")
    print("OPT:", *rows(f3, r"^\| ?(options )?outstanding|^\| ?balance|^\| ?(unvested|nonvested)|^\| ?\$ ?\d+\.\d{2} ?(-|–|to)|exercisable|vested and expected", 16), sep="\n  ")
