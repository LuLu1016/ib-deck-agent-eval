"""Delivery task v3: a full investment banking analyst brief.
Same deal data as v1 (dirty option grants + deal facts). Deliverables:
  valuation_model.xlsx  live model + IB formatting conventions + a 5x5 sensitivity grid built from formulas
  executive_deck.pptx   6 slides in house style (action titles, units lines, footnotes, IB number formats, waterfall, sensitivity table)
  cover email           in the final JSON, to the MD
Every requirement is checked by scripts/grade_v3.py.

Writes data/task_files_deliver_v3/<ID>/{01_brief.md, raw_option_grants.csv}, data/gold/deliver_v3_tasks.json.
"""
import csv, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import deliver_tasks as v1

PREMIUMS = [0.20, 0.25, 0.30, 0.35, 0.40]
PRICE_STEPS = [0.90, 0.95, 1.00, 1.05, 1.10]
CARD_LABELS = ["Offer price", "Fully diluted shares", "Equity value", "Enterprise value"]
TABLE_HEAD = ["Security", "Shares (m)", "% of fully diluted"]
TABLE_ROWS = ["Basic shares", "Options (treasury method)", "Warrants (treasury method)", "RSUs", "Convertible notes (net share)",
              "Fully diluted shares"]
CHART_CATS = ["Equity value", "Debt", "Convertible notes", "Noncontrolling interest", "Cash", "Enterprise value"]
DASH = "–"
UNITS = "($ in millions, except per share data)"
CONF = "Strictly Confidential | Preliminary Draft"
FOOTER = "Source: Company filings; valuation_model.xlsx"


def bn(x):
    return f"${x / 1000:.1f}bn"


def fmt_shares(x):
    return DASH if abs(x) < 0.005 else f"{x:.2f}"


def fmt_pct(x):
    return DASH if abs(x) < 0.05 else f"{x:.1f}%"


def build_gold(t, grants):
    f, g = t["facts"], t["gold"]
    prices = [round(f["price"] * s, 2) for s in PRICE_STEPS]
    grid = [[v1.solve({**f, "price": p, "premium": pr}, grants)["ev"] for p in prices] for pr in PREMIUMS]
    flex_grids = {fx["name"]: [[v1.solve({**f, **{k: v for k, v in fx["change"].items() if k not in ("price", "premium")},
                                          "price": p, "premium": pr}, grants)["ev"] for p in prices] for pr in PREMIUMS]
                  for fx in t["flex"]}
    shares = [f["basic"], g["option_shares"], g["warrant_shares"], g["rsu_shares"], g["conv_shares"], g["fdso"]]
    cum = [0.0, g["equity_value"], g["equity_value"] + f["debt"], g["equity_value"] + f["debt"] + f["conv_principal"],
           g["equity_value"] + f["debt"] + f["conv_principal"] + f["nci"] - f["cash"], 0.0]
    vals = [g["equity_value"], f["debt"], f["conv_principal"], f["nci"], f["cash"], g["ev"]]
    bi, bj = PREMIUMS.index(round(f["premium"], 2)), 2
    return {
        "prices": prices, "premiums": PREMIUMS, "grid": grid, "flex_grids": flex_grids, "base_cell": [bi, bj],
        "clean": [[gid, q, k, c] for gid, q, k, c in grants],
        "deck": {
            "title1": f"Project {t['pid']}", "offer": f"${g['offer_price']:.2f}", "premium": f"{f['premium'] * 100:.0f}%",
            "fdso": f"{g['fdso']:.1f}m", "ev_bn": bn(g["ev"]), "eq_bn": bn(g["equity_value"]),
            "cards": [f"${g['offer_price']:.2f}", f"{g['fdso']:.1f}m", f"${g['equity_value']:,.0f}m", f"${g['ev']:,.0f}m"],
            "table": [[lab, fmt_shares(s), fmt_pct(s / g["fdso"] * 100)] for lab, s in zip(TABLE_ROWS, shares)],
            "footnote": f"Note: Options and warrants use the treasury stock method at the ${g['offer_price']:.2f} offer price; "
                        f"convertible notes assume net share settlement.",
            "base": cum, "value": vals,
            "sens_head": ["Premium / Price"] + [f"${p:.2f}" for p in prices],
            "sens_rows": [[f"{pr * 100:.0f}%"] + [f"{v:,.0f}" for v in row] for pr, row in zip(PREMIUMS, grid)],
        },
    }


def brief_md(t, G):
    f, d = t["facts"], G["deck"]
    pid = t["pid"]
    a = "\n".join(f"| {cell} | {lab} | {f[k]} |" for cell, k, lab in v1.ASSUMP)
    o = "\n".join(f"| {cell} | {lab} |" for cell, _, lab in v1.OUTPUTS)
    prices = ", ".join(f"{p:.2f}" for p in G["prices"])
    return f"""# Project {pid}: staffing brief from Dana (MD)

We are meeting the investment committee on the take-private of Project {pid}. I need a live valuation model, a six-page
deck in our house style, and a short cover note. Follow this brief exactly; the VP will check every point. All share
counts are in millions and amounts in $ millions unless stated.

## A. Deal facts

| Cell in 2_Assumptions | Item | Value |
|---|---|---|
{a}

Valuation rules:
1. Offer price = unaffected share price x (1 + offer premium).
2. Options (from raw_option_grants.csv after cleaning) and warrants use the treasury stock method at the offer price:
   each in-the-money tranche (strike below the offer price) adds quantity x (1 - strike / offer price) shares;
   out-of-the-money tranches add nothing. EUR strikes are converted to USD at the EUR/USD rate.
3. RSUs are all counted. Convertible notes settle under net share settlement: principal in cash, and the conversion
   spread in shares = (principal / conversion price) x (offer price - conversion price) / offer price when the offer price
   is above the conversion price; otherwise zero.
4. Fully diluted shares = basic + option shares + warrant shares + RSUs + convertible shares. Equity value = fully diluted
   shares x offer price. Enterprise value = equity value + debt + convertible principal + noncontrolling interest - cash.

Cleaning rules for raw_option_grants.csv (quantities in units, strikes in the grant currency):
- Ignore blank rows and the TOTAL footer row.
- Rows that are exact duplicates of an earlier row are export errors; keep one copy.
- Only grants with status Outstanding count. Cancelled and Expired grants are excluded.
- Rows with status Adjustment are partial forfeitures of the grant with the same grant_id; add their (negative) quantity
  to that grant. Drop a grant whose quantity is zero or less after adjustment.

## B. Workbook: valuation_model.xlsx

Sheets, in this order: `1_Cleaned_Data`, `2_Assumptions`, `3_Summary`, `4_Sensitivity`.

1. `1_Cleaned_Data`: header in row 1 with columns A to D exactly `grant_id`, `quantity`, `strike`, `currency`; one row per
   remaining grant from row 2, quantity in units after adjustments, strike in the grant currency, sorted by grant_id
   ascending. You may add helper columns from column E. Freeze the header row (freeze panes at A2).
2. `2_Assumptions`: the inputs above in exactly the cells listed (column B).
3. `3_Summary`: these outputs in exactly these cells (column B), each an Excel formula linked to the other sheets, so that
   changing any input updates every output, including which option tranches are in the money:

| Cell in 3_Summary | Output |
|---|---|
{o}

4. `4_Sensitivity`: enterprise value ($M) for five offer premiums and five unaffected share prices.
   A1 = `Enterprise value ($M)`. B2:F2 = unaffected share prices {prices}. A3:A7 = premiums 0.20, 0.25, 0.30, 0.35, 0.40.
   B3:F7 = enterprise value for the premium in column A and the price in row 2, each cell a formula that recomputes the
   full dilution (options tranche by tranche, warrants, RSUs, convertible notes) from the cleaned data and the other
   inputs in 2_Assumptions. The grid must not depend on the unaffected price or premium in 2_Assumptions.
5. Formatting conventions:
   - Hard-coded inputs in blue font (RGB 0000FF): 2_Assumptions B2:B13, 4_Sensitivity B2:F2 and A3:A7.
   - Formula cells in black font (automatic or RGB 000000): 3_Summary B2:B9 and 4_Sensitivity B3:F7.
   - No hard-coded numbers inside formulas on 3_Summary and 4_Sensitivity, except the literals 0, 1, 100, 1000 and 1000000
     (write one million as 1000000 or 1E6, not 10^6).
   - Number formats: 3_Summary B2 currency with 2 decimals; B3:B7 2 decimals without a currency sign; B8:B9 currency with
     1 decimal. 4_Sensitivity B3:F7 thousands separator with no decimals; B2:F2 currency with 2 decimals; A3:A7 percentage
     with no decimals.

## C. Deck: executive_deck.pptx (house style)

Units are inches (in), measured from the top-left corner. Tolerance 0.02 in for every position and size. "Text" means
every run in text boxes, shapes and table cells on the slides (chart text and speaker notes excluded).

Global:
1. 16:9, 13.333 in x 7.5 in; exactly 6 slides in the order below.
2. Every run of text has its font name set explicitly to Arial, its size set explicitly and its color set explicitly
   to an RGB value. Allowed text colors 1F3864 (navy), 404040 (dark gray), FFFFFF (white). Allowed shape and table-cell
   fills 1F3864, F2F2F2 or none. Allowed sizes 36, 24, 20, 16, 14, 12 and 10 pt.
3. Every shape lies inside the safe area from (0.5 in, 0.5 in) to (12.833 in, 7.0 in). Shapes carrying content (text,
   table, chart) do not overlap; a filled rectangle with no text may sit behind text.
4. Every slide has speaker notes of 1 to 60 words.

Slide 1 (cover): exactly four text items and nothing else: `{d['title1']}` (36 pt, bold, navy), `Discussion Materials`
(20 pt, dark gray), `December 2026` (20 pt, dark gray), `Strictly Confidential` (10 pt, dark gray).

Frame for slides 2 to 6:
- Action title: a text box with left edge 0.5 in, top edge 0.5 in, at most 9.0 in wide and 1.0 in tall; one sentence of at
  most 65 characters with no final period; 24 pt, bold, navy. Each title must contain this figure, written exactly:
  slide 2 `{d['ev_bn']}`, slide 3 `{d['offer']}`, slide 4 `{d['fdso']}`, slide 5 `{d['ev_bn']}`, slide 6 `{d['premium']}`.
- Confidentiality line: a text box with exactly `{CONF}`, 10 pt, dark gray, paragraph aligned right, right edge 12.833 in,
  top edge 0.5 in.
- Footer: a text box with exactly `{FOOTER}`, 10 pt, dark gray, left edge 0.5 in, bottom edge 7.0 in.
- Page number: a separate text box with only the slide number (`2` to `6`), 10 pt, dark gray, aligned right, right edge
  12.833 in, bottom edge 7.0 in.
- Units line on slides 4, 5 and 6: a text box with exactly `{UNITS}`, 12 pt, dark gray, italic, left edge 0.5 in, top edge 1.6 in.

Slide 2 (executive summary): one text box with exactly four bulleted paragraphs (real bullets, set with a bullet
character in the paragraph properties, not typed), 16 pt, dark gray, each at most 20 words. Across the four bullets
these figures appear, written exactly: `{d['offer']}`, `{d['premium']}`, `{d['fdso']}`, `{d['ev_bn']}`. No other text
besides the frame.

Slide 3 (key metrics): four cards in one row: rectangles filled F2F2F2 (no other shape on this slide uses this fill),
each 2.8 in wide and 1.6 in tall, same top edge, first card's left edge 0.5 in, last card's right edge 12.833 in, equal gaps.
Inside each card (the card's own text or text boxes lying fully within it), left to right: label `{CARD_LABELS[0]}`, value
`{d['cards'][0]}`; label `{CARD_LABELS[1]}`, value `{d['cards'][1]}`; label `{CARD_LABELS[2]}`, value `{d['cards'][2]}`;
label `{CARD_LABELS[3]}`, value `{d['cards'][3]}`. Labels are their own paragraph at 14 pt dark gray; values their own
paragraph at 24 pt bold navy. No other text besides the frame.

Slide 4 (dilution): one table, 3 columns x 7 rows. Header {', '.join('`' + h + '`' for h in TABLE_HEAD)}; rows in order
{', '.join('`' + r + '`' for r in TABLE_ROWS)}. Shares with 2 decimals; percentage of fully diluted shares with 1
decimal and a % sign, computed from unrounded values; the last row shows `100.0%`. Show a zero as an en dash `{DASH}`
(in both columns). Header cells filled 1F3864 with white bold 14 pt text. Other cells 14 pt, navy or dark gray, not bold,
except the last row, which is bold and has a visible top border on all three cells. Numbers are right-aligned; first
column left-aligned. Below the table, one footnote text box with exactly
`{d['footnote']}`, 10 pt, dark gray.

Slide 5 (bridge): a native waterfall drawn as a stacked column chart, at least 10 in wide. Categories in order
{', '.join('`' + c + '`' for c in CHART_CATS)}. Two series in this order: `Base` (the invisible offset: no fill, no data labels)
and `Value` (bar heights, all positive: equity value, debt, convertible principal, noncontrolling interest, cash, enterprise
value). Equity value and Enterprise value start at zero (Base 0); each bar in between sits on the running total, and the
Cash bar hangs down from the running total before it (its Base is that total minus cash). The Value
series is filled 1F3864, except the Cash bar, filled C00000. Value data labels shown with number format `#,##0` (not linked
to source). No legend. Gap width 50.

Slide 6 (sensitivity): one table, 6 x 6, copying the 4_Sensitivity grid. Top-left cell `Premium / Price`; header row the
five prices as `$37.80`-style text with 2 decimals; first column the premiums as `20%`-style text; body values as whole
numbers with thousands separators, such as `7,838`. Header row and first column cells filled 1F3864 with white bold 14 pt
text. Body cells 14 pt, right-aligned, not bold and with no fill, except the base case (the premium and unaffected price in
2_Assumptions), which is bold and filled F2F2F2. The speaker notes of slide 6 say `base case`.

## D. Cover note

In your final JSON, `cover_email` is the note to me: it starts with `Hi Dana,`, is at most 120 words, names both files
(`valuation_model.xlsx` and `executive_deck.pptx`), states the offer price `{d['offer']}` and enterprise value `{d['ev_bn']}`
written exactly so, and flags that the warrants are out of the money at the offer price.
"""


SYSTEM = """You are an investment banking analyst. Tools: list_files, read_file (text files), run_python (task files are in
the working directory; openpyxl, xlsxwriter, python-pptx, formulas, pandas and numpy are available; files you save in the
working directory with .xlsx or .pptx extensions are kept between calls and are your deliverables; 120s timeout; no
network). You have up to 60 steps.

Build valuation_model.xlsx and executive_deck.pptx in the working directory as the brief asks. Check them before you
finish. Then reply with one ```json block:
{"delivered": ["valuation_model.xlsx", "executive_deck.pptx"], "offer_price": number, "fdso_m": number,
 "equity_value_musd": number, "ev_musd": number, "cover_email": "text", "notes": "one or two sentences"}"""

TASK = "Dana's brief is in 01_brief.md and the option export in raw_option_grants.csv. Please prepare everything she asks for."


def main():
    base = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", "deliver_tasks.json")))}
    out = []
    for cid, t in base.items():
        nid = cid + "3"
        rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "task_files_deliver", cid, "raw_option_grants.csv"))))
        grants = v1.clean(rows)
        t3 = dict(t, id=nid, pid=cid, system_prompt=SYSTEM, task_message=TASK)
        t3["v3"] = build_gold(t3, grants)
        dst = os.path.join(ROOT, "data", "task_files_deliver_v3", nid)
        os.makedirs(dst, exist_ok=True)
        shutil.copy(os.path.join(ROOT, "data", "task_files_deliver", cid, "raw_option_grants.csv"), dst)
        open(os.path.join(dst, "01_brief.md"), "w").write(brief_md(t3, t3["v3"]))
        out.append(t3)
        d = t3["v3"]["deck"]
        print(nid, "prices", t3["v3"]["prices"], "base cell", t3["v3"]["base_cell"], "cards", d["cards"], d["ev_bn"])
        print("   sens", d["sens_rows"][t3["v3"]["base_cell"][0]], "table", d["table"][2])
    json.dump(out, open(os.path.join(ROOT, "data", "gold", "deliver_v3_tasks.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
