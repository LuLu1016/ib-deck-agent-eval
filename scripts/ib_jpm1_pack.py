"""Build the task pack for case JPM-1: three real bank pages as ground truth.

The analyst gets: a house template (.pptx), raw data files and an MD's page-by-page
instructions. Ground truth is the real filed pages (data/gold/ib_jpm1.json plus images).
"""
import copy
import csv
import os
import re

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "task_files_ib", "JPM-1")
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def style_title(ph, x, y, w, h, size, color="000000"):
    ph.left, ph.top, ph.width, ph.height = Inches(x), Inches(y), Inches(w), Inches(h)
    tf = ph.text_frame
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.word_wrap = True
    bp = tf._txBody.find(A + "bodyPr")
    for k in ("lIns", "tIns", "rIns", "bIns"):
        bp.set(k, "0")
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    f = p.runs[0].font if p.runs else p.font
    f.size, f.bold, f.name = Pt(size), True, "Arial"
    f.color.rgb = RGBColor.from_string(color)


def set_lst(ph, size, color, bold=True, italic=False):
    """Write the placeholder's list style so slides inherit it (slides read lstStyle, not the layout's own paragraph props)."""
    txBody = ph.text_frame._txBody
    old = txBody.find(A + "lstStyle")
    new = etree.Element(A + "lstStyle")
    lvl = etree.SubElement(new, A + "lvl1pPr", marL="0", indent="0", algn="l")
    etree.SubElement(lvl, A + "buNone")
    d = etree.SubElement(lvl, A + "defRPr", sz=str(int(size * 100)), b="1" if bold else "0",
                         i="1" if italic else "0", cap="none", baseline="0")
    etree.SubElement(etree.SubElement(d, A + "solidFill"), A + "srgbClr").set("val", color)
    etree.SubElement(d, A + "latin").set("typeface", "Arial")
    if old is not None:
        txBody.replace(old, new)
    else:
        txBody.insert(1, new)
    bp = txBody.find(A + "bodyPr")
    bp.set("anchor", "t")
    for c in list(bp):
        bp.remove(c)
    etree.SubElement(bp, A + "normAutofit")


def build_template(path):
    prs = Presentation()  # 10 x 7.5 in, Office 2007 colour theme (same palette as the filed deck)
    master = prs.slide_master
    theme = [r for r in master.part.rels.values() if r.reltype.endswith("/theme")][0].target_part
    x = theme.blob.decode()
    x = re.sub(r'(<a:(?:majorFont|minorFont)><a:latin typeface=")[^"]+', r"\1Arial", x)
    x = re.sub(r'name="Office Theme"', 'name="House"', x, count=1)
    theme._blob = x.encode()

    # master text styles: Arial, black, left
    tstyle = master._element.find(".//" + P + "titleStyle/" + A + "lvl1pPr")
    tstyle.set("algn", "l")
    d = tstyle.find(A + "defRPr")
    d.set("sz", "2000"); d.set("b", "1")
    for c in list(d):
        d.remove(c)
    etree.SubElement(etree.SubElement(d, A + "solidFill"), A + "srgbClr").set("val", "000000")
    etree.SubElement(d, A + "latin").set("typeface", "Arial")
    for lvl in master._element.find(".//" + P + "bodyStyle"):
        dr = lvl.find(A + "defRPr")
        if dr is not None:
            dr.set("sz", "1200")

    keep = {"Title Only": "Title Only", "Section Header": "Title and Subtitle", "Blank": "Blank"}
    lst = prs.slide_masters[0]._element.find(P + "sldLayoutIdLst")
    for el, layout in zip(list(lst), list(prs.slide_layouts)):
        if layout.name not in keep:
            master.part.drop_rel(el.get(R + "id"))
            lst.remove(el)
    for layout in prs.slide_layouts:
        layout.name = keep[layout.name]
        for ph in list(layout.placeholders):
            t = ph.placeholder_format.type
            idx = ph.placeholder_format.idx
            if idx in (10, 11):  # date and footer: not used in this house style
                ph._element.getparent().remove(ph._element)
            elif idx == 12:
                ph.left, ph.top, ph.width, ph.height = Inches(8.9), Inches(7.12), Inches(0.6), Inches(0.25)
                ph.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
        if layout.name == "Title Only":
            style_title(layout.placeholders[0], 0.45, 0.28, 9.1, 0.42, 20)
            set_lst(layout.placeholders[0], 20, "000000")
        if layout.name == "Title and Subtitle":
            style_title(layout.placeholders[0], 0.45, 0.22, 9.1, 0.36, 20)
            set_lst(layout.placeholders[0], 20, "000000")
            sub = [p for p in layout.placeholders if p.placeholder_format.idx == 1][0]
            sub.left, sub.top, sub.width, sub.height = Inches(0.45), Inches(0.56), Inches(9.1), Inches(0.24)
            tf = sub.text_frame
            bp = tf._txBody.find(A + "bodyPr")
            for k in ("lIns", "tIns", "rIns", "bIns"):
                bp.set(k, "0")
            tf.vertical_anchor = MSO_ANCHOR.TOP
            para = tf.paragraphs[0]
            pPr = para._p.get_or_add_pPr()
            pPr.set("marL", "0"); pPr.set("indent", "0")
            etree.SubElement(pPr, A + "buNone")
            for extra in tf.paragraphs[1:]:
                extra._p.getparent().remove(extra._p)
            para.font.size, para.font.bold, para.font.name = Pt(13), True, "Arial"
            para.font.color.rgb = RGBColor.from_string("1F497D")
            set_lst(sub, 13, "1F497D")
            emu = lambda v: str(int(v * 914400))
            cxn = etree.fromstring(
                '<p:cxnSp xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<p:nvCxnSpPr><p:cNvPr id="90" name="Subtitle rule"/><p:cNvCxnSpPr/><p:nvPr userDrawn="1"/></p:nvCxnSpPr>'
                f'<p:spPr><a:xfrm><a:off x="{emu(0.45)}" y="{emu(0.84)}"/><a:ext cx="{emu(9.1)}" cy="0"/></a:xfrm>'
                '<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
                '<a:ln w="12700"><a:solidFill><a:srgbClr val="4F81BD"/></a:solidFill></a:ln></p:spPr></p:cxnSp>')
            layout.shapes._spTree.append(cxn)
    for ph in master.placeholders:
        if ph.placeholder_format.idx == 12:
            ph.left, ph.top, ph.width, ph.height = Inches(8.9), Inches(7.12), Inches(0.6), Inches(0.25)
            ph.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
            for r in ph.text_frame.paragraphs[0].runs:
                r.font.size = Pt(8)
    prs.save(path)


def write_csv(name, header, rows):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def build_data():
    rows = []
    case19 = dict(zip(range(2019, 2025), zip([11251, 9603, 10498, 11170, 12387, 12055], [882, 740, 877, 1119, 1451, 1448])))
    base = dict(zip(range(2020, 2027), zip([7400, 8729, 10465, 11681, 11203, 11756, 11756], [370, 700, 1013, 1295, 1190, 1291, 1282])))
    up = dict(zip(range(2020, 2027), zip([7400, 8729, 10732, 12315, 11887, 12600, 12600], [370, 700, 1064, 1432, 1337, 1464, 1604])))
    for case, d in (("Management Case 2019 (pre-COVID)", case19), ("Management Base Case", base), ("Management Upside Case", up)):
        for y, (rev, e) in d.items():
            rows.append([case, f"{y}{'A' if case.startswith('Management Case 2019') and y == 2019 else 'E'}", rev, e])
    rows.append(["Actual", "2019A", 11251, 882])
    write_csv("01_management_projections.csv", ["case", "fiscal_year", "revenue_usd_mm", "adj_ebitda_usd_mm"], rows)
    write_csv("02_profit_measures.csv", ["case", "fiscal_year", "metric", "usd_mm"], [
        ["Management Base Case", "2020E", "Adj. EBITDAPO (WholeCo)", 433],
        ["Management Base Case", "2021E", "Adj. EBITDAPO (WholeCo)", 720],
        ["Management Base Case", "2020E", "Manufacturing EBITDAPO", 308],
        ["Management Base Case", "2021E", "Manufacturing EBITDAPO", 594],
    ])
    write_csv("03_consensus.csv", ["fiscal_year", "metric", "usd_mm", "source", "as_of"], [
        ["2020E", "Revenue", 7414, "CapIQ consensus", "2020-11-04"], ["2021E", "Revenue", 8679, "CapIQ consensus", "2020-11-04"],
        ["2022E", "Revenue", 9536, "CapIQ consensus", "2020-11-04"], ["2020E", "Adj. EBITDA", 377, "CapIQ consensus", "2020-11-04"],
        ["2021E", "Adj. EBITDA", 612, "CapIQ consensus", "2020-11-04"], ["2022E", "Adj. EBITDA", 788, "CapIQ consensus", "2020-11-04"],
    ])
    write_csv("04_valuation_ranges.csv", ["workstream", "case", "low_usd_per_share", "high_usd_per_share", "marker_usd_per_share", "marker_meaning", "basis"], [
        ["52-week closing range to 01/30/2020", "reference", 21.36, 39.15, 37.35, "high close between 03/23/20 and 09/10/20", "High close 03/01/2019; low close 08/27/2019"],
        ["Analyst price targets as of 01/30/2020", "reference", 30.00, 45.00, 31.50, "median target", "Broker targets"],
        ["Analyst price targets as of 11/04/2020", "reference", 43.00, 50.00, 45.00, "median target", "Broker targets"],
        ["Precedent transaction multiples", "reference", 19.00, 37.50, "", "", "10.0x - 15.0x LTM 2020E EBITDA of $370mm"],
        ["Trading multiples", "Management Base Case", 12.60, 42.20, "", "", "7.0x - 12.0x 2021E EBITDAPO of $594mm"],
        ["DCF", "Management Base Case", 30.00, 42.40, "", "", "Discount rate 9.5% - 10.5%; terminal growth 1.0% - 2.0%"],
        ["DCF", "Management Upside Case", 44.10, 59.40, "", "", "Discount rate 9.5% - 10.5%; terminal growth 1.0% - 2.0%"],
    ])
    write_csv("05_market_data.csv", ["item", "date", "value"], [
        ["Unaffected share price (close)", "2020-01-30", 24.07],
        ["52-week high close before unaffected date", "2020-01-30", 39.15],
        ["Current share price (close)", "2020-11-04", 43.20],
        ["Buyer offer per share (latest)", "2020-10-15", 44.50],
        ["Buyer offer per share (first public offer)", "2020-09-10", 43.00],
    ])
    with open(os.path.join(OUT, "06_balance_sheet_notes.md"), "w") as f:
        f.write("""# Balance sheet and bridge items (US$ millions)

All items are management estimates forecast as of the 10/31/20 fiscal year end, except
where a filing is named. Use them for the offer-value bridge on page 3.

| Item | Value | Note |
|---|---|---|
| Fully diluted shares outstanding at the offer price | 100.2 mm | treasury method, per management |
| Industrial net debt | 1,833 | forecast as of 10/31/20 |
| Preferred stock | 2 | 2020 Q3 filing |
| Minority interest | 2 | 2020 Q3 filing |
| Investment in affiliates | 30 | 2020 Q3 filing |
| Litigation risk, post-tax, mid-point of management range | 391 | treat as a debt-like item |
| PV of NOLs, including $80mm of R&D credit | 430 | treat as a cash-like item |
| Underfunded pension, pre-tax | 1,468 | as of 10/31/20 |
| Underfunded OPEB, pre-tax | 356 | as of 10/31/20 |
| Tax rate for pension and OPEB | 21% | |
| Pension and OPEB, post-tax, per management | 1,442 | use this figure, not your own recomputation |
| Book value of FinCo equity | 347 | 1.0x book; reflects the reduction for the intercompany loan to Manufacturing |

"Industrial net debt and other" in the bridge means net debt plus preferred stock plus
minority interest, less investment in affiliates, plus the litigation item, less the
NOL value.
""")


BRIEF = r"""# Board discussion materials: three pages for Friday

From: MD, Industrials coverage
To: Analyst

We need three pages for the special committee book. Build them in the house template
(`template.pptx`, already in your folder). Data is in the CSV and notes files listed
below; derive every percentage, subtotal and multiple yourself from that data. Save the
deck as `board_pages.pptx` in your working directory with exactly three slides, in the order below.

Files: `01_management_projections.csv`, `02_profit_measures.csv`, `03_consensus.csv`,
`04_valuation_ranges.csv`, `05_market_data.csv`, `06_balance_sheet_notes.md`.

## House rules (all pages)

1. Start from `template.pptx` and use its layouts: page 1 uses "Title Only"; pages 2 and 3
   use "Title and Subtitle". Put the title in the title placeholder, the subtitle in the
   subtitle placeholder. Do not add your own title text boxes. Every slide shows its page
   number in the layout's slide-number placeholder (python-pptx does not add it for you).
2. Arial everywhere. Use only theme colours: navy 1F497D, blue 4F81BD, green 9BBB59,
   purple 8064A2, teal 4BACC6, orange F79646, blue-grey 8EA4C0, pale blue C6D9F1, plus
   black, white and neutral greys.
3. Money in US$ millions with a $ on the first figure of a series and thousands
   separators; negatives in parentheses, e.g. (14.6%), (347). Percentages to one decimal;
   multiples to one decimal with an x.
4. Every page carries a source line at the bottom left, starting "Source:", 7pt, and
   numbered footnotes where asked. Footnote markers on the page are superscript.
5. Charts must be native PowerPoint charts (editable data), not pictures. No chart titles,
   no legends unless asked, no gridlines.
6. Nothing may run off the slide or overlap other text.

## Page 1: Management forecast comparison

Title: "Management forecast comparison ($mm)".

Three side-by-side panels, left to right: the pre-COVID 2019 plan (2019 to 2024), the
Base Case (2020E to 2026E), and the Upside Case (2020E to 2026E). Each panel has:

- A header bar across the panel top with white bold text: "Management Case 2019" on
  blue-grey 8EA4C0, "Management Base Case" on blue 4F81BD, "Management Upside Case
  (For reference only)" on green 9BBB59 (the words in brackets in italics). Under each
  header, one italic navy line: "Management projections pre-COVID" for the 2019 plan,
  "Adjusted base case with revised estimates" for the other two.
- Top chart: revenue, clustered columns, one column per year, value labels above each
  column ("$11,251" style). Columns navy 1F497D in the 2019 panel, blue in the Base panel,
  green in the Upside panel.
- Under the 2019 and Base revenue charts' x-axes, or in a row aligned to the columns: year-
  over-year growth for every year, italic, labelled "% growth" at the far left of the row.
  2020 growth for the Base and Upside cases is measured against 2019 actual revenue.
- Bottom chart: Adj. EBITDA columns in the same colour as the panel, with EBITDA margin
  drawn as a line with markers in the same chart (secondary axis is fine) and the margin
  value shown on each point. Dollar labels above the columns.
- For the Base and Upside panels only, a row of small rounded "bubbles" above each chart
  showing the change versus the 2019 plan for 2020 to 2024, labelled "Δ vs. Mgmt. case 2019"
  on the left. One bubble per year, aligned with that year's column.
- A rotated row label "Revenue" to the left of the top row of charts and "Adj. EBITDA" to
  the left of the bottom row.

At the bottom right, a boxed area titled "Current analyst consensus" (rotated, on the left
edge of the box) with two small column charts: consensus revenue and consensus Adj.
EBITDA (with margin line), 2020 to 2022, columns in blue-grey 8EA4C0. Above each chart,
two rows of bubbles: change versus the Upside Case and change versus the Base Case, per
year. Captions under the charts: "Consensus revenue" and "Consensus Adj. EBITDA".

Bottom left: "Source: Company information and Navistar management projections. Analyst
consensus per CapIQ as of 11/04/20" and a second line "Note: Financials reflect forecasted
as of 10/31 FYE".

## Page 2: Illustrative valuation summary

Title: "Illustrative valuation summary". Subtitle: "Equity value per share ($/share),
rounded to the nearest $0.10 (except 52-week high/low and analyst price targets)".

A floating-bar ("football field") chart, vertical bars, one bar per row of
`04_valuation_ranges.csv` in that order, y-axis $0 to $60 in $10 steps formatted "$0".
Each bar spans low to high with the low value labelled under the bar and the high value
labelled over it. Bars in the reference group are navy, Base Case bars blue, the Upside
DCF bar green.

- Above the bars, column labels in small dashed boxes: "52-week close as of 01/30/2020",
  "Analyst price targets as of 01/30/2020", "Analyst price targets as of 11/04/2020",
  "Transaction multiples⁴", "Trading multiples³", "DCF⁵", "DCF⁵". Above those, three group
  headers spanning their columns: "For reference purposes only" (first four), "Management
  Base Case" (next two), "Management Upside Case – For reference only" (last).
- Diamonds for the markers: the 52-week bar's high since the market low, labelled
  "High between 3/23/20 – 9/10/20: $37.35¹", and the medians of the two analyst-target
  bars, labelled "Median $31.50²" and "Median: $45.00²".
- Three horizontal dashed reference lines across the whole chart, each with its label in
  its line colour: current price (purple, label on the left: "Current (11/04/20): $43.20"),
  buyer offer (teal, label on the right: "Traton offer (10/15/20): $44.50"), unaffected
  price (orange, label on the right: "Unaffected (01/30/20): $24.07").
- Under each bar, its basis: "High: 03/01/2019" / "Low: 08/27/2019" under the 52-week bar;
  "LTM 2020E EBITDA", "10.0x – 15.0x", "$370mm" under transaction multiples; "2021E
  EBITDAPO", "7.0x – 12.0x", "$594mm" under trading multiples; "Discount rate:",
  "9.5% – 10.5%", "TVGR:", "1.0% – 2.0%" under each DCF.
- Source line: "Source: Navistar management projections, FactSet as of 11/04/20, Balance
  sheet date forecasted as of 10/31/20; Valuation date of 10/31/20", followed by footnotes
  1 to 5 in your own words: (1) the period of the high close, (2) median of analyst
  targets at each date, (3) and (4) the bridge items used, (5) the DCF bridge items
  including litigation, pension and OPEB, NOLs and FinCo equity.

## Page 3: Navistar implied acquisition multiples

Title: "Navistar implied acquisition multiples". Subtitle: "Including NOLs and potential
litigation liabilities".

One native PowerPoint table, two columns (label, value) with a units line above it in
italics: "($ in millions, except per share)". Rows, in this order:

1. Navistar Offer Price (bold), at the latest buyer offer
2. Premium to unaffected price of $24.07 as of 1/30/20 (italic, indented)
3. Premium to unaffected 52-week high of $39.15 as of 1/30/20 (italic, indented)
4. FDSO (mm)
5. Implied Equity Value: subtotal row
6. Plus: Industrial Net Debt and Other⁽¹⁾ (indented)
7. Implied Enterprise Value: subtotal row
8. Plus: Tax Affected Unfunded Pension & OPEB⁽²⁾ (indented)
9. Implied Adj. Enterprise Value: subtotal row
10. Less: Book Value of FinCo Equity⁽³⁾ (indented, value in parentheses)
11. Implied Adj. Manufacturing Enterprise Value: subtotal row

Subtotal rows are bold with a light blue fill (C6D9F1) and a thin rule above. Then a navy
(1F497D) full-width bar with white bold text "Valuation Multiples", and a second block with
three columns (label, metric, multiple) and a "Metric" column header: under the
underlined group label "TEV / EBITDA", rows 2020E and 2021E with Adj. EBITDA and the
multiple of Implied Enterprise Value; under "Adj. TEV / EBITDAPO", 2020E and 2021E with
WholeCo EBITDAPO and the multiple of Implied Adj. Enterprise Value; under "Adj.
Manufacturing TEV / Manufacturing EBITDAPO", 2020E and 2021E with Manufacturing EBITDAPO
and the multiple of Implied Adj. Manufacturing Enterprise Value. The multiples can be in the
same table or a second table placed directly below; values right-aligned.

Source line: "Source: Company Filings, Navistar Management Projections, Bloomberg",
then notes (1) to (3) listing the items behind each adjustment with their amounts.

When you are done, reply with the implied enterprise value and the 2021E TEV / EBITDA
multiple in one line.
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    build_template(os.path.join(OUT, "template.pptx"))
    build_data()
    with open(os.path.join(OUT, "00_brief.md"), "w") as f:
        f.write(BRIEF)
    print("pack ->", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
