"""The research head's brief (English) for the energy initiation task. Every rule here has a check in grade_energy.py.
The house style follows conventions seen in bank board materials filed with the SEC (see report/bank_deck_conventions.md),
under a fictional firm name."""
from energy_tasks import (TABLES, TOC, FOOTER, DISCLAIMER, FIXED_TITLES, CHART1_CATS, CHART2_CATS, CHART2_SERIES, FF_CATS, FF_SERIES,
                          UNITS, HIGHLIGHT, SIGN_COLORED, SECTION_BAR, FOOTNOTES, FIRM, CONFIDENTIAL, NO_STYLE, section_of)

KIND = {"n0": "integer", "n1": "1 decimal", "n2": "2 decimals", "p1": "percent, 1 decimal", "x1": "multiple, 1 decimal (e.g. `4.2x`)",
        "x2": "multiple, 2 decimals (e.g. `1.37x`)"}


def q(x):
    return f"`{x}`"


def spec_block(k, company):
    s = TABLES[k]
    rows = s["rows"] or [company, "(the Active peers in S08, in S08 order, with their S08 names)", "Peer median"]
    cols = "; ".join(f"{q(h)}: {KIND[s['fmt'][i]]}" for i, h in enumerate(s["head"][1:]))
    if s.get("row_fmt"):
        cols += "; " + "; ".join(f"row {q(r)}: {KIND[v]}" for r, v in s["row_fmt"].items())
    tot = ", ".join(q(t) for t in s["totals"]) or "none"
    r, c = HIGHLIGHT[k]
    lab = rows[r] if s["rows"] else company
    return (f"- Header row, left to right: {', '.join(q(h) for h in s['head'])}\n"
            f"- Row labels, top to bottom: {', '.join(x if x.startswith('(') else q(x) for x in rows)}\n"
            f"- Display: {cols}\n- Total rows: {tot}\n- Shaded key cell: row {q(lab)}, column {q(s['head'][c + 1])}")


def brief_md(c, gold):
    n, t = c["name"], c["ticker"]
    toc = ", ".join(f"{q(a)} page {p}" for a, p in TOC)
    B = {k: spec_block(k, n) for k in TABLES}
    sec = "; ".join(f"page {i}: {q(section_of(i))}" for i in [2, 3, 4, 5, 7, 9, 11, 12, 15, 17, 18])
    units = "\n".join(f"   - page {i}: {q(u)}" for i, u in UNITS.items())
    colored = ", ".join(f"{k} {q(TABLES[k]['head'][ci + 1])}" for k, cs in SIGN_COLORED.items() for ci in cs)
    foot = "\n".join(f"   - {k} (page {TABLES[k]['slide']}): row {q(lab or n)}; footnote {q(txt)}" for k, (lab, txt) in FOOTNOTES.items())
    return f"""# {n} ({t}) initiation of coverage: work instructions

From: Head of Energy Research
To: Research associate

We publish our initiation on {n} next week. Using the ten sources S01 to S10, build one Excel workbook and one 20-page deck in our
house style. The house style below is the one our desk uses for every external deck. Each rule is checked one by one, so follow
it exactly. Example numbers in this brief only show the format; they are not answers.

## A. Data rules

1. The fiscal year runs from 1 July to 30 June. FY2026 is 2025-07-01 to 2026-06-30; FY2025 is 2024-07-01 to 2025-06-30.
2. Tables may use only company disclosures (annual report, quarterly data, pricing supplement, guidance releases, reserves report)
   and market data. Third-party views and spoken remarks may not be a data source for any table and may not appear in any source line.
3. Where one metric for one period has several versions (preliminary and final, original and restated), use the final or restated one.
4. Conversions: 6 Mcf of gas = 1 boe; 1 Mcf = 1.037 MMBtu; 365 days in every fiscal year; 1 Bcf = 1,000,000 Mcf.
5. A fiscal-year benchmark price is the simple average of that year's 12 monthly values. A fiscal-year FX rate or carbon price is the
   simple average of its 4 quarterly averages. Period-end FX uses the 2026Q2 end value. USDCAD is quoted as Canadian dollars per US dollar.
6. Amounts are in US$ millions unless a header says otherwise.

## B. The ten tables

**T01 Production**: gas kboe/d = MMcf/d / 6. YoY = FY2026 / FY2025 - 1.
{B['T01']}

**T02 Realized versus benchmark prices (FY2026)**: the oil benchmark is Brent; the gas benchmark is Henry Hub. Convert the realized gas
price to $/MMBtu first. Spread = realized - benchmark; Spread (%) = spread / benchmark.
{B['T02']}

**T03 Unit costs**: unit cost = cost for the year (US$m) / production for the year (kboe/d x 365), in $/boe. Upstream G&A = group G&A x
the Upstream share (see the annual report notes). Cash cost = sum of the first four rows; Total cost = cash cost + DD&A.
{B['T03']}

**T04 EBITDA bridge (FY2025 to FY2026)**: product revenue = production x realized price x 365 (do not back prices out of the combined
revenue line). Upstream costs = LOE + transportation + production taxes + Upstream G&A. Renewables EBITDA = renewables revenue -
renewables operating costs - renewables G&A. EBITDA = oil revenue + gas revenue - Upstream costs + Renewables EBITDA.
Volume = sum over products of (production change x FY2025 realized price) x 365; Price = sum of (realized price change x FY2026
production) x 365; Upstream costs = -(FY2026 Upstream costs - FY2025 Upstream costs); Renewables = FY2026 Renewables EBITDA -
FY2025 Renewables EBITDA. The five items must add up to FY2026 EBITDA.
{B['T04']}

**T05 Reserves and reserve life**: use only proved (1P) reserves at 2026-06-30. FY2026 production is full-year production (oil MMbbl,
gas Bcf). The total row is in MMboe. R/P = reserves / production.
{B['T05']}

**T06 Capex versus guidance (FY2026)**: Original guidance = the budget published at the start of the fiscal year; Revised guidance =
the latest guidance issued during the fiscal year. Variance = actual - revised; Variance (%) = variance / revised.
{B['T06']}

**T07 Trading comparables**: the peer group is the S08 companies with status Active. Convert peer market cap (price x shares) and net
debt to US$ at the 2026-06-30 period-end rates, and EBITDA at FY2026 average rates. For {n}: market cap = 2026-06-30 close x shares
outstanding at period end; net debt = total borrowings - cash; EBITDA = FY2026 EBITDA from T04. EV = market cap + net debt. The
`Peer median` row fills only EV/EBITDA (median of the peers, excluding {n}); its other cells show `–` (en dash) in the deck and are
blank in the workbook.
{B['T07']}

**T08 Net asset value**: oil reserves value = 1P oil reserves x value per bbl; gas reserves value = 1P gas reserves x value per Mcf;
renewables value = FY2026 year-end operating capacity x value per MW. Values: oil ${c['oil_v']:.2f}/bbl, gas ${c['gas_v']:.2f}/Mcf,
renewables ${c['ren_v']:.2f}m/MW. Gross asset value = sum of the three; `Less: net debt` is shown as a negative; NAV = gross asset value -
net debt; shares are ordinary shares outstanding at period end; NAV per share = NAV / shares.
Price target = NAV per share rounded to the nearest $0.50. Upside = price target / latest close (the 2026-12-04 close in S08) - 1.
Rating: `Overweight` if upside is above 15%, `Underweight` if below -10%, otherwise `Equal-weight`.
{B['T08']}

**T09 Carbon cost (FY2026)**: Scope 1 only. Intensity (kgCO2e/boe) = emissions (kt) x 1,000,000 / full-year production (boe). Carbon
cost = emissions (t) x FY2026 average EUA price (EUR/t) x FY2026 average EURUSD. Unit cost = carbon cost / full-year production (boe).
The total row uses total emissions and total production.
{B['T09']}

**T10 Dividend cover**: EBITDA from T04. Interest and tax = sum of the fiscal year's 4 quarters of cash interest and cash taxes, shown
as a negative. Capex = Upstream + Renewables, shown as a negative. FCF = EBITDA + interest and tax + capex. Dividends = dividends paid
in the year (positive). Cover = FCF / dividends.
{B['T10']}

**Valuation range (page 14 chart)**: three ranges of value per share, in this order:
1. {q(FF_CATS[0])}: the 52-week low and high in S08.
2. {q(FF_CATS[1])}: (peer EV/EBITDA x {n} FY2026 EBITDA - net debt) / shares, at the lowest and the highest Active peer multiple in T07.
3. {q(FF_CATS[2])}: (gross asset value x 0.9 - net debt) / shares and (gross asset value x 1.1 - net debt) / shares.

## C. Workbook energy_model.xlsx

1. Exactly 10 sheets, named `T01` to `T10` in that order, and no others.
2. Each sheet starts at A1: row 1 is the header row and column A holds the row labels, worded exactly as in part B (no footnote
   markers, no section rows).
3. Value cells hold numbers, not text; extra decimals are fine. Negatives are stored as negatives. Percentages are stored as fractions
   (e.g. 0.043) with a number format that contains `%`. Multiples are plain numbers.

## D. Deck research_report.pptx: house style

**Global**

1. Exactly 20 slides, 13.333 x 7.5 in. Blank layout only; no placeholders anywhere.
2. Typeface: every text run, including table cells and footnote markers, explicitly sets the Latin typeface `Arial`. Chart text is
   set through each chart's own text properties (see Charts).
3. Text colors (explicit on every run): black 000000, navy 0B2D5B, gray 595959, white FFFFFF (only on navy fills), red C00000,
   green 00843D. No other text colors.
4. Font sizes: 28, 22, 14, 12, 10, 9 and 8 pt only.
5. Every shape sits inside the safe area: left >= 0.5 in, right <= 12.833 in, top >= 0.25 in, bottom <= 7.25 in.
6. Shapes that carry content (text, tables, charts, filled shapes with text) do not overlap. Lines are exempt.
7. Every slide has non-empty speaker notes.

**Page frame (pages 2 to 20)**. Positions are in inches; a tolerance of 0.03 in applies.

1. Confidentiality mark: a text box with its right edge at 12.833 and its top at 0.25, text exactly {q(CONFIDENTIAL)}, 9 pt bold red,
   right aligned.
2. Section tracker: a rectangle at left 0.5, top 0.55, width 12.333, height 0.25, solid navy fill, containing the section name in capitals,
   9 pt bold white, left aligned. Section names by page: {sec} (each name runs until the next one starts; pages 18 to 20 are `APPENDIX`).
3. Title: one text box at left 0.5, top 0.9, height <= 0.6, one paragraph, 22 pt bold black, at most 90 characters, no full stop at the end.
4. Title rule: a straight line (connector) from (0.5, 1.55) to (12.833, 1.55), color 4A7EBB, 1.5 pt.
5. Units line (pages 5 to 16 only): a text box at left 0.5, top 1.62, one paragraph, 12 pt bold black, with exactly this text:
{units}
6. Source block (pages 5 to 16): one text box at left 0.5, with its top at or below the bottom of every table and chart on the page and its
   bottom <= 6.8. First paragraph: `Source: S01, S04` style, listing every source the page's numbers use directly or through other tables,
   in ascending order, separated by comma and space, and nothing else. Pages with a footnote (see Tables) add the footnote as the second
   paragraph. All 8 pt gray.
7. Footer rule: a straight line from (0.5, 6.85) to (12.833, 6.85), color A6A6A6, 0.75 pt.
8. Footer note: a text box at left 0.5 with its bottom at 7.25, text exactly {q(FOOTER)}, 8 pt italic gray.
9. Firm name: a text box centered horizontally on the slide (center at 6.667) with its bottom at 7.25, text exactly {q(FIRM)}, 9 pt bold
   navy, centered.
10. Page number: a text box with its right edge at 12.833 and its bottom at 7.25, the page number only (e.g. `7`), 9 pt gray, right aligned.

**Bullets**

- Level 1: a real bullet in the paragraph properties (not a typed character): character `▪` (U+25AA), bullet color navy, paragraph level 0.
- Level 2: character `–` (U+2013), bullet color gray, paragraph level 1. Level-2 text is 12 pt gray.

**Number display (deck)**

1. Thousands separators; decimals as set for each table in part B.
2. Negatives in parentheses, e.g. `(12.3)` or `(4.3%)`, never with a minus sign.
3. No currency symbols or units inside table cells (units sit in headers or row labels).

**Tables (the data tables on pages 5 to 10, 12, 13, 15, 16)**

1. One table per page. Table style `No Style, No Grid` (style id `{NO_STYLE}`). Position and size are up to you.
2. Header row: no fill, 10 pt bold black; every header cell has a solid black 1 pt bottom border. First column left aligned, the others
   right aligned.
3. Body: 10 pt, no fill, first column left aligned, number columns right aligned. Text is black, except in these sign-colored columns:
   {colored}, where a positive value is green, a negative value red, and a value that shows as zero black.
4. Total rows (part B): every cell bold with a solid black 0.75 pt top border. Other body rows are not bold.
5. Shaded key cell: exactly one cell per table, the one named in part B, has the fill DCE6F1. Its value is the number in the page title.
6. T07 section row: directly under the {n} row, one row merged across all six columns with the text {q(SECTION_BAR)}, navy fill,
   10 pt bold white, left aligned. The peers follow it.
7. Footnote markers: in these rows the label cell ends with a superscript `(1)` as its own run (superscript set on the run, not a smaller
   font), and the page's source block carries the footnote as its second paragraph, exactly:
{foot}

**Charts**

All charts: chart-level text properties set to Arial 9 pt; no chart title (including the automatic title a one-series chart gets); no
legend; no major gridlines on the value axis.

**Pages**

1. Cover: exactly 4 text boxes and 1 straight line, nothing else. Top to bottom: {q(gold['cover'][0])} 28 pt bold black;
   `Rating: <rating> | Price target: $<target, 2 decimals>` 14 pt navy; {q(gold['cover'][2])} 14 pt italic gray; {q(FIRM)} 14 pt bold
   navy, centered. The line is gray A6A6A6 and sits above the firm name.
2. Table of contents: title `Table of contents`. List the 10 sections with page numbers: {toc}. Each section name and its page
   number sit in the same paragraph or the same table row.
3. Investment summary: title `Investment summary`. One text box with exactly 9 paragraphs: three level-1 bullets, each followed by two
   level-2 bullets. Level-1 text is 14 pt black, at most 80 characters; level-2 at most 90 characters. Together they state the rating, the
   price target (e.g. `$12.50`), FY2026 EBITDA (e.g. `$1,234m`, whole US$ millions), {n} EV/EBITDA (e.g. `4.2x`), FY2026 dividend cover
   (e.g. `1.37x`) and the upside (e.g. `18.4%`, negatives in parentheses).
4. Company overview: title `Company overview`. Sidebar layout: a left text box at left 0.5, width <= 3.2, whose first paragraph is
   `Key facts` (12 pt bold navy, no bullet) followed by exactly 4 level-1 bullets in 12 pt black, stating FY2026 total production (kboe/d,
   1 decimal) and FY2026 year-end operating capacity (MW, integer with thousands separator); a vertical gray (A6A6A6) straight line to its
   right; and a right text box starting at left >= 4.0 with exactly 3 level-1 bullets in 14 pt black. Nothing else in the body.
5. Titles of pages 5 to 16 are takeaways that contain these numbers (format as in the examples; percentages and spreads as absolute values,
   no parentheses):
   - page 5 T01: FY2026 total production (`123.4`)
   - page 6 T02: absolute oil spread % (`4.3%`)
   - page 7 T03: FY2026 cash cost (`$12.34`)
   - page 8 T04 and bridge: FY2026 EBITDA (`$1,234m`)
   - page 9 T05: total R/P (`10.2`)
   - page 10 T06: absolute total variance % (`3.1%`)
   - page 11 renewables: FY2026 year-end operating capacity (`1,234`)
   - page 12 T07: {n} EV/EBITDA (`4.2x`)
   - page 13 T08: NAV per share (`$12.34`)
   - page 14 valuation: price target (`$12.50`)
   - page 15 T09: total carbon cost (`$12.3m`)
   - page 16 T10: FY2026 dividend cover (`1.37x`)
6. Page 8: the T04 table on the left and the bridge chart on the right, not overlapping. The bridge is a stacked column chart with
   categories {', '.join(q(x) for x in CHART1_CATS)} and two series in order: `Base` (no fill, no data labels) and `Value` (bar heights,
   all positive). The first and last bars have Base 0; for each bar in between, an increase has Base = the running total before it, and a
   decrease has Base = the running total before it minus its absolute value. Value point fills: first and last navy 0B2D5B, increases
   green 00843D, decreases red C00000. Value shows data labels with number format `#,##0` (not linked to source). Value axis number
   format `#,##0` (not linked to source).
7. Page 11: clustered column chart, categories {', '.join(q(x) for x in CHART2_CATS)}, one series named {q(CHART2_SERIES)} holding year-end
   operating capacity, navy fill, data labels `#,##0` (not linked). Value axis number format `#,##0` (not linked).
8. Page 14: the valuation range chart on the left and a text box on the right, not overlapping. The chart is a stacked bar chart
   (horizontal) with categories {', '.join(q(x) for x in FF_CATS)} and two series in order: {q(FF_SERIES[0])} (the low end, no fill) and
   {q(FF_SERIES[1])} (high minus low, navy fill); no data labels. The categories must read top to bottom in the order listed. The value
   axis starts at 0 (fixed minimum) and uses number format `$#,##0` (not linked). The text box has exactly 3 paragraphs:
   `Rating: <rating>`, `Price target: $<target, 2 decimals>` and `Upside: <upside, 1 decimal>%` (negatives in parentheses), 14 pt bold navy.
9. Page 17: title `Key risks`. One text box with exactly 10 paragraphs: five level-1 bullets (14 pt black, at most 60 characters), each
   followed by one level-2 bullet that starts with `Mitigant: `.
10. Page 18: title `Appendix: data sources`. One table, 11 rows x 2 columns, header `Source`, `Description`, then S01 to S10 in order, each
    with a non-empty description. Same table style and header rules as the data tables.
11. Page 19: title `Appendix: key assumptions`. One table, 7 rows x 2 columns, header `Assumption`, `Value`, then in order:
    {'; '.join(q(a) + ' ' + q(v) for a, v in gold['assumptions'])}. Same table style and header rules as the data tables.
12. Page 20: title `Analyst certification and disclosures`. One text box with exactly two paragraphs, 10 pt gray:
    {q(DISCLAIMER[0])} and {q(DISCLAIMER[1])}

**Cross-page consistency**

The same number must agree across pages, the workbook and the final JSON (within display precision): rating, price target, FY2026
EBITDA, {n} EV/EBITDA, dividend cover, and every title number with its page's table or chart.
"""
