"""Print only the lines of each slice that carry an input parameter (for gold extraction)."""
import re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "data" / "task_files"
P = {
 "01": r"(?i)(shares of .{0,80}outstanding|outstanding .{0,40}shares|^\| (cash and cash equivalents|short-term investments|marketable securities|investments|available-for-sale)|convertible|notes, net|long-term debt|term loan|borrowings|current portion|noncontrolling|non-controlling|preferred stock|in thousands|in millions)",
 "02": r"(?i)(aggregate principal|principal amount|conversion (rate|price)|^\| .{0,60}(notes|loan|total)|repurchas|redeem|matur|settled|in thousands|in millions)",
 "03": r"(?i)(^\| *(outstanding|balance|unvested|nonvested|exercisable|vested and expected)|options outstanding|range of exercise|exercise price|^\| \$|restricted stock units|performance|in thousands|shares in)",
}
def show(tk, cut=230, maxn=45):
    for f, pat in P.items():
        path = next(R.joinpath(tk).glob(f + "_*"))
        lines = [l for l in path.read_text().split("\n") if re.search(pat, l)]
        print(f"### {tk} {path.name} ({len(lines)} hits)")
        for l in lines[:maxn]:
            print("  " + l[:cut])
for tk in sys.argv[1:]:
    show(tk)
