"""Level 3: value the company as of its first 10-Q after the 10-K (quarter end 2026-03-31).

Task folder = the four 10-K excerpt files (unchanged from Level 1) + the full 10-Q as markdown.
No numbers are altered. Difficulty comes from:
  - synthesis: most inputs come from the 10-Q, some only exist in the 10-K (fallback rule);
  - rules that conflict with habit: balance-sheet share count instead of cover page, leases in debt;
  - stale values everywhere: the 10-K still shows year-end figures for every item.
Gold inputs below were read by hand from data/raw/md10q/<TK>.md and the 10-K task files; src says where.
Outputs: data/task_files_l3/<TK>/, data/gold/l3_inputs.json, data/gold/l3_gold.json
"""
import json, shutil
from pathlib import Path
from compute_gold import compute

R = Path(__file__).resolve().parent.parent
Q = "05_10q_quarter_ended_2026-03-31.md"
TICKERS = ["ADTN", "GH", "HALO", "LMAT", "TNDM"]
CLOSE = {"ADTN": 12.58, "GH": 92.37, "HALO": 64.63, "LMAT": 109.17, "TNDM": 19.17}  # Yahoo close 2026-03-31


def lease(name, amt, src):
    return {"name": name, "principal": amt, "src": src}


L3 = {
    "ADTN": dict(
        basic_shares={"value": 80_546_000, "src": "10-Q balance sheet: 80,803 issued and 80,546 outstanding (thousands) as of March 31, 2026"},
        option_rows=[{"n": 959_000, "strike": 5.23, "src": "10-K 03 band"}, {"n": 329_000, "strike": 7.95, "src": "10-K 03 band"},
                     {"n": 496_000, "strike": 12.10, "src": "10-K 03 band"}, {"n": 228_000, "strike": 18.34, "src": "10-K 03 band"}],
        rsu_psu=[{"n": 1_516_000, "src": "10-Q: unvested PSUs, RSUs and restricted stock outstanding, March 31, 2026: 1,516"}],
        converts=[{"name": "2030 notes", "principal": 201_250_000, "rate_per_1000": 86.8206, "src": "10-Q principal 201,250; rate from 10-K"}],
        other_debt=[{"name": "revolving credit agreement", "principal": 25_000_000, "src": "10-Q Note 10: 25,000"},
                    lease("non-current lease obligations", 24_940_000, "10-Q balance sheet: 24,940; current portion not reported in any file")],
        cash=88_270_000, st_investments=33_813_000, preferred=0, nci=369_017_000,
        flags=["10-Q has no option table: options fall back to 10-K bands", "$18.34 band is in the money at offer $18.87",
               "cover page share count is a later date", "RNCI 369,017 at March 31"]),
    "GH": dict(
        basic_shares={"value": 131_514_404, "src": "10-Q balance sheet: 131,514,404 issued and outstanding as of March 31, 2026"},
        option_rows=[{"n": 4_422_172, "strike": 34.94, "src": "10-Q: options outstanding March 31, 2026 4,422,172 @ $34.94"}],
        rsu_psu=[{"n": 7_136_648, "src": "10-Q RSU balance March 31, 2026"}, {"n": 1_635_677, "src": "10-Q PSU balance March 31, 2026"}],
        converts=[{"name": "2027 notes", "principal": 490_660_000, "rate_per_1000": 7.1523, "src": "10-Q"},
                  {"name": "2031 notes", "principal": 600_000_000, "rate_per_1000": 16.0716, "src": "10-Q"},
                  {"name": "2033 notes", "principal": 402_500_000, "rate_per_1000": 8.2305, "src": "10-Q"}],
        other_debt=[lease("operating lease liabilities, current (in accrued expenses)", 28_030_000, "10-Q accrued expenses note: 28,030"),
                    lease("long-term operating lease liabilities", 173_055_000, "10-Q balance sheet: 173,055")],
        cash=989_291_000, st_investments=113_469_000, preferred=0, nci=0,
        flags=["2027 notes C=$139.82 just above offer $138.56: out of the money", "current lease liability only in accrued expenses note"]),
    "HALO": dict(
        basic_shares={"value": 118_523_000, "src": "10-Q balance sheet: 118,523 issued and outstanding (thousands)"},
        option_rows=[{"n": 4_859_133, "strike": 35.10, "src": "10-K 03 (no option table in 10-Q)"}],
        rsu_psu=[{"n": 1_521_906, "src": "10-K 03 RSUs"}, {"n": 716_143, "src": "10-K 03 PSUs"}],
        converts=[{"name": "2027 notes", "principal": 209_575_000, "rate_per_1000": 12.9576, "src": "10-Q"},
                  {"name": "2028 notes", "principal": 469_999_000, "rate_per_1000": 17.8517, "src": "10-Q"},
                  {"name": "2031 notes", "principal": 750_000_000, "rate_per_1000": 11.4683, "src": "10-Q"},
                  {"name": "2032 notes", "principal": 750_000_000, "rate_per_1000": 11.4683, "src": "10-Q"}],
        other_debt=[lease("lease liability (in accrued expenses note)", 32_417_000, "10-Q accrued expenses note: lease liability 32,417")],
        cash=309_749_000, st_investments=8_873_000, preferred=0, nci=0,
        flags=["revolver undrawn", "lease liability only in accrued expenses note", "options and RSUs fall back to 10-K"]),
    "LMAT": dict(
        basic_shares={"value": 22_847_733, "src": "10-Q equity statement: 24,476,827 issued less 1,629,094 treasury at March 31, 2026"},
        option_rows=[{"n": 697_973, "strike": 65.72, "src": "10-K 03"}],
        rsu_psu=[{"n": 98_130, "src": "10-K 03 RSUs"}, {"n": 67_300, "src": "10-K 03 PSUs"}],
        converts=[{"name": "2030 notes", "principal": 172_500_000, "rate_per_1000": 8.3746, "src": "10-Q: rate increased to 8.3746 ($119.41); 10-K says 8.3676"}],
        other_debt=[lease("lease liabilities - short-term", 3_446_000, "10-Q balance sheet"),
                    lease("lease liabilities - long-term", 17_502_000, "10-Q balance sheet")],
        cash=26_851_000, st_investments=340_382_000, preferred=0, nci=0,
        flags=["treasury shares must be netted", "conversion rate changed after the 10-K"]),
    "TNDM": dict(
        basic_shares={"value": 68_504_000, "src": "10-Q balance sheet: 68,504 issued and outstanding (thousands)"},
        option_rows=[{"n": 2_632_000, "strike": 52.70, "src": "10-Q reserved shares: 2,632; price from 10-K (out of the money either way)"}],
        rsu_psu=[{"n": 3_272_000, "src": "10-Q shares reserved as of March 31, 2026: unvested RSUs 3,272 (EPS table 3,223 is a period figure)"}],
        converts=[{"name": "2029 notes", "principal": 316_250_000, "rate_per_1000": 28.9361, "src": "10-Q"},
                  {"name": "2032 notes", "principal": 300_000_000, "rate_per_1000": 27.0362, "src": "10-Q (new in Q1 2026)"}],
        other_debt=[{"name": "promissory note", "principal": 4_700_000, "src": "10-K 02; not mentioned in 10-Q, due on first commercial sale, carried forward"},
                    lease("operating lease liabilities, current", 20_109_000, "10-Q balance sheet"),
                    lease("operating lease liabilities - long-term", 112_858_000, "10-Q balance sheet")],
        cash=179_325_000, st_investments=390_931_000, preferred=0, nci=0,
        flags=["new 2032 notes", "both converts out of the money at offer $28.76", "warrants ignored"]),
}


def main():
    inputs, gold = {}, {}
    for tk in TICKERS:
        c = dict(L3[tk], period_end="2026-03-31", period_close=CLOSE[tk])
        inputs[tk], gold[tk] = c, compute(c)
        d = R / "data" / "task_files_l3" / tk
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        for f in sorted((R / "data" / "task_files" / tk).glob("0[1-4]_*.md")):
            shutil.copy(f, d / f.name)
        (d / Q).write_text((R / "data" / "raw" / "md10q" / f"{tk}.md").read_text())
    (R / "data/gold/l3_inputs.json").write_text(json.dumps(inputs, indent=1))
    (R / "data/gold/l3_gold.json").write_text(json.dumps(gold, indent=1))
    for tk, g in gold.items():
        print(tk, g)


if __name__ == "__main__":
    main()
