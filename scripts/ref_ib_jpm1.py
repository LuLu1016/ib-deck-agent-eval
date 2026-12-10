"""Grader test build for JPM-1: follows the brief from the pack data only.

Not ground truth (the filed pages are). Used to check that a faithful answer passes
every automatic check and that single-rule breaks fail the right check.
"""
import copy
import csv
import os
import sys

from lxml import etree
from pptx.oxml.ns import qn
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "data", "task_files_ib", "JPM-1")
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
NAVY, BLUE, GREEN, PURPLE, TEAL, ORANGE = "1F497D", "4F81BD", "9BBB59", "8064A2", "4BACC6", "F79646"
MUT = set()
MUTED, CONS, SUBFILL = "8EA4C0", "8EA4C0", "C6D9F1"


def rgb(h):
    return RGBColor.from_string(h)


def read(name):
    with open(os.path.join(PACK, name)) as f:
        return list(csv.DictReader(f))


def pct(v):
    return f"({abs(v):.1f}%)" if v < -0.05 else f"{abs(v):.1f}%" if abs(v) < 0.05 else f"{v:.1f}%"


def tb(s, x, y, w, h, runs, size=8, color="000000", bold=False, italic=False, align=PP_ALIGN.LEFT,
       anchor=MSO_ANCHOR.TOP, fill=None, line=None, dash=False, shape=None, rot=0, mut=()):
    if shape:
        box = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
        if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
            box.adjustments[0] = 0.5
    else:
        box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        box.fill.solid(); box.fill.fore_color.rgb = rgb(fill)
    elif shape:
        box.fill.background()
    if line:
        box.line.color.rgb = rgb(line); box.line.width = Pt(0.75)
        if dash:
            box.line.dash_style = 4
    elif shape:
        box.line.fill.background()
    tf = box.text_frame
    if rot == 270:  # vertical text in a tall box, so words wrap along the long side
        tf._txBody.find(qn("a:bodyPr")).set("vert", "vert270")
    else:
        box.rotation = rot
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for k in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, k, 0)
    if isinstance(runs, str):
        runs = [[(runs, {})]]
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for text, o in para:
            r = p.add_run(); r.text = text
            f = r.font
            f.name = "Arial" if "font" not in MUT else "Calibri"
            f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold); f.italic = o.get("italic", italic)
            f.color.rgb = rgb(o.get("color", color))
            if o.get("sup"):
                r._r.get_or_add_rPr().set("baseline", "30000")
    return box


def chart_text(ch, size=8):
    ch.font.size = Pt(size); ch.font.name = "Arial"


def add_line_series(chart, name, vals, color, fmt='0.0%'):
    """Turn a column chart into a combo: add a line series on secondary axes."""
    plot_area = chart._chartSpace.find(".//" + C + "plotArea")
    bar = plot_area.find(C + "barChart")
    ser0 = bar.find(C + "ser")
    ser = copy.deepcopy(ser0)
    ser.find(C + "idx").set("val", "1"); ser.find(C + "order").set("val", "1")
    ser.find(C + "tx//" + C + "v").text = name
    for tag in ("invertIfNegative", "dLbls", "spPr"):
        el = ser.find(C + tag)
        if el is not None:
            ser.remove(el)
    num = ser.find(C + "val/" + C + "numRef")
    num.find(C + "f").text = num.find(C + "f").text.replace("$B$", "$C$")
    cache = num.find(C + "numCache")
    cache.find(C + "formatCode").text = fmt
    for pt in cache.findall(C + "pt"):
        pt.find(C + "v").text = repr(vals[int(pt.get("idx"))])
    tx = ser.find(C + "tx//" + C + "f")
    if tx is not None:
        tx.text = tx.text.replace("$B$", "$C$")
    spPr = etree.fromstring(f'<c:spPr xmlns:c="{C[1:-1]}" xmlns:a="{A[1:-1]}"><a:ln w="22225"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln></c:spPr>')
    marker = etree.fromstring(f'<c:marker xmlns:c="{C[1:-1]}" xmlns:a="{A[1:-1]}"><c:symbol val="circle"/><c:size val="5"/><c:spPr><a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:ln><a:noFill/></a:ln></c:spPr></c:marker>')
    dl = etree.fromstring(f'<c:dLbls xmlns:c="{C[1:-1]}" xmlns:a="{A[1:-1]}"><c:numFmt formatCode="0.0%" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>'
                          f'<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="700" b="1"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill><a:latin typeface="Arial"/></a:defRPr></a:pPr><a:endParaRPr lang="en-US"/></a:p></c:txPr>'
                          '<c:dLblPos val="b"/><c:showLegendKey val="0"/><c:showVal val="1"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="0"/><c:showBubbleSize val="0"/></c:dLbls>')
    ser.insert(3, spPr); ser.insert(4, marker); ser.insert(5, dl)
    line = etree.SubElement(plot_area, C + "lineChart")
    plot_area.remove(line)
    bar.addnext(line)
    etree.SubElement(line, C + "grouping").set("val", "standard")
    etree.SubElement(line, C + "varyColors").set("val", "0")
    line.append(ser)
    etree.SubElement(line, C + "marker").set("val", "1")
    etree.SubElement(line, C + "axId").set("val", "900001")
    etree.SubElement(line, C + "axId").set("val", "900002")
    last_ax = plot_area.findall(C + "valAx")[-1]
    cat2 = etree.fromstring(f'<c:catAx xmlns:c="{C[1:-1]}"><c:axId val="900001"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="1"/>'
                            '<c:axPos val="b"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:crossAx val="900002"/><c:crosses val="autoZero"/>'
                            '<c:auto val="1"/><c:lblAlgn val="ctr"/><c:lblOffset val="100"/><c:noMultiLvlLbl val="0"/></c:catAx>')
    val2 = etree.fromstring(f'<c:valAx xmlns:c="{C[1:-1]}"><c:axId val="900002"/><c:scaling><c:orientation val="minMax"/><c:max val="0.3"/><c:min val="-0.15"/></c:scaling><c:delete val="1"/>'
                            '<c:axPos val="r"/><c:numFmt formatCode="0%" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/>'
                            '<c:crossAx val="900001"/><c:crosses val="max"/><c:crossBetween val="between"/></c:valAx>')
    last_ax.addnext(cat2); cat2.addnext(val2)


def column_chart(s, x, y, w, h, years, vals, color, fmt='"$"#,##0', vmax=None, line=None, line_color=None, mut=()):
    cd = CategoryChartData(number_format=fmt)
    cd.categories = [str(v) for v in years]
    cd.add_series("Value", vals)
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    chart_text(ch, 7)
    ch.has_legend = False
    ch.has_title = False
    ch._chartSpace.find(".//" + C + "autoTitleDeleted").set("val", "1")
    plot = ch.plots[0]
    plot.gap_width = 40
    ser = plot.series[0]
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(color if "colour" not in mut else "C0504D")
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = fmt; dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(6.5); dl.font.bold = True; dl.font.name = "Arial"
    va = ch.value_axis
    va.visible = False
    va.has_major_gridlines = False
    va.minimum_scale = 0
    if vmax:
        va.maximum_scale = vmax
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(7); ca.tick_labels.font.name = "Arial"
    ca.format.line.color.rgb = rgb("808080")
    ca.major_tick_mark = 2  # none
    if line is not None:
        add_line_series(ch, "Margin", [v / 100 for v in line], line_color)
    return ch


def bubble_row(s, x0, step, y, vals, w=0.34):
    for i, v in enumerate(vals):
        tb(s, x0 + i * step - w / 2, y, w, 0.15, pct(v), size=6, color="FFFFFF", bold=True, align=PP_ALIGN.CENTER,
           anchor=MSO_ANCHOR.MIDDLE, fill="8EA4C0", shape=MSO_SHAPE.ROUNDED_RECTANGLE)


def source(s, lines, y=6.62, h=0.45, w=4.6, mut=()):
    paras = []
    for i, ln in enumerate(lines):
        paras.append(ln if isinstance(ln, list) else [(ln, {})])
    return tb(s, 0.45, y, w, h, paras, size=7 if "source" not in mut else 9)


def page1(prs, proj, cons, mut):
    s = prs.slides.add_slide(prs.slide_layouts.get_by_name("Title Only"))
    s.shapes.title.text = "Management forecast comparison ($mm)"
    by = {}
    for r in proj:
        by.setdefault(r["case"], []).append((int(r["fiscal_year"][:4]), float(r["revenue_usd_mm"]), float(r["adj_ebitda_usd_mm"])))
    act19 = [t for t in by["Actual"] if t[0] == 2019][0][1]
    panels = [("Management Case 2019", "Management projections pre-COVID", by["Management Case 2019 (pre-COVID)"], NAVY, MUTED),
              ("Management Base Case", "Adjusted base case with revised estimates", by["Management Base Case"], BLUE, BLUE),
              ("Management Upside Case", "Adjusted base case with revised estimates", by["Management Upside Case"], GREEN, GREEN)]
    plan = {y: (r, e) for y, r, e in panels[0][2]}
    xs, ws = [0.45, 3.5, 6.55], [2.85, 3.0, 3.0]
    tb(s, 0.08, 1.55, 0.25, 1.5, "Revenue", size=11, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, rot=270)
    tb(s, 0.08, 3.6, 0.25, 1.5, "Adj. EBITDA", size=11, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, rot=270)
    for k, (hdr, sub, rows, col, hfill) in enumerate(panels):
        x, w = xs[k], ws[k]
        rows = sorted(rows)
        yrs = [r[0] for r in rows]; rev = [r[1] for r in rows]; eb = [r[2] for r in rows]
        runs = [[(hdr, {})]] if k < 2 else [[("Management Upside Case ", {}), ("(For reference only)", {"italic": True})]]
        tb(s, x, 0.85, w, 0.22, runs, size=8, color="FFFFFF", bold=True, anchor=MSO_ANCHOR.MIDDLE, fill=hfill, shape=MSO_SHAPE.RECTANGLE)
        tb(s, x, 1.1, w, 0.16, sub, size=7, color=NAVY, bold=True, italic=True)
        n = len(yrs)
        plot_x0, plot_w = x + 0.06 * w, 0.88 * w
        step = plot_w / n
        centers0 = plot_x0 + step / 2
        rch = column_chart(s, x, 1.45, w, 1.6, yrs, rev, col, vmax=15000, mut=mut if k == 1 else ())
        mg = [e / r * 100 for e, r in zip(eb, rev)]
        column_chart(s, x, 3.55, w, 1.6, yrs, eb, col, vmax=2000, line=mg, line_color=("8EA4C0" if k == 0 else GREEN if k == 1 else BLUE))
        prev = {**{2019: act19}, **{y: r for y, r, _ in rows}}
        gro = []
        for y, r, _ in rows:
            base = act19 if (y == 2020 and k > 0) else prev.get(y - 1)
            gro.append("" if (k == 0 and y == 2019) else pct((r / base - 1) * 100))
        if k == 0:
            tb(s, x - 0.4, 3.07, 0.5, 0.15, "% growth", size=6.5, italic=True)
        for i, g in enumerate(gro):
            if g:
                tb(s, centers0 + i * step - 0.25, 3.07, 0.5, 0.15, g, size=6.5, italic=True, align=PP_ALIGN.CENTER)
        if k > 0:
            dr = [(r / plan[y][0] - 1) * 100 for y, r, _ in rows if y in plan]
            de = [(e / plan[y][1] - 1) * 100 for y, _, e in rows if y in plan]
            if "delta" in mut and k == 1:
                dr = [v + 1 for v in dr]
            tb(s, x - 0.02, 1.27, 0.5, 0.18, [[("Δ vs. Mgmt.", {})], [("case 2019", {})]], size=5)
            bubble_row(s, centers0 + step * 0.5, step * 0.92, 1.3, dr)
            tb(s, x - 0.02, 3.3, 0.5, 0.18, [[("Δ vs. Mgmt.", {})], [("case 2019", {})]], size=5)
            bubble_row(s, centers0 + step * 0.5, step * 0.92, 3.33, de)
    # consensus box
    bx = tb(s, 3.5, 5.3, 6.05, 1.62, "", line="4F81BD", shape=MSO_SHAPE.RECTANGLE)
    tb(s, 3.45, 5.45, 0.4, 1.3, [[("Current analyst", {})], [("consensus", {})]], size=9, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, rot=270)
    cy = [2020, 2021, 2022]
    crev = [float(r["usd_mm"]) for r in cons if r["metric"] == "Revenue"]
    ceb = [float(r["usd_mm"]) for r in cons if r["metric"] == "Adj. EBITDA"]
    base = {y: (r, e) for y, r, e in by["Management Base Case"]}
    up = {y: (r, e) for y, r, e in by["Management Upside Case"]}
    for j, (vals, key, cap) in enumerate(((crev, 0, "Consensus revenue"), (ceb, 1, "Consensus Adj. EBITDA"))):
        x = 4.55 + j * 2.5
        tb(s, x - 0.62, 5.36, 0.6, 0.16, "Δ vs. Mgmt. Upside case", size=5)
        tb(s, x - 0.62, 5.56, 0.6, 0.16, "Δ vs. Mgmt. Base case", size=5)
        step = 2.2 * 0.88 / 3
        c0 = x + 0.06 * 2.2 + step / 2
        bubble_row(s, c0, step, 5.36, [(v / up[y][key] - 1) * 100 for v, y in zip(vals, cy)])
        bubble_row(s, c0, step, 5.56, [(v / base[y][key] - 1) * 100 for v, y in zip(vals, cy)])
        column_chart(s, x, 5.75, 2.2, 0.95, cy, vals, CONS, vmax=(13000 if key == 0 else 1100),
                     line=([v / r * 100 for v, r in zip(ceb, crev)] if key else None), line_color=BLUE)
        tb(s, x, 6.7, 2.2, 0.16, cap, size=7, color=CONS, bold=True, italic=True, align=PP_ALIGN.CENTER)
    source(s, ["Source: Company information and Navistar management projections. Analyst consensus per CapIQ as of 11/04/20",
               "Note: Financials reflect forecasted as of 10/31 FYE"], y=6.55, w=2.95, h=0.5, mut=mut)
    return s


def page2(prs, ranges, mkt, mut):
    s = prs.slides.add_slide(prs.slide_layouts.get_by_name("Title and Subtitle"))
    s.shapes.title.text = "Illustrative valuation summary"
    sub = s.placeholders[1]
    sub.text = "Equity value per share ($/share), rounded to the nearest $0.10 (except 52-week high/low and analyst price targets)"
    sub.text_frame.paragraphs[0].runs[0].font.size = Pt(10)
    sub.text_frame.paragraphs[0].runs[0].font.color.rgb = rgb("000000")
    lows = [float(r["low_usd_per_share"]) for r in ranges]
    highs = [float(r["high_usd_per_share"]) for r in ranges]
    groups = [0, 0, 0, 0, 1, 1, 2]
    cols = [NAVY, BLUE, GREEN]
    cd = CategoryChartData(number_format='"$"0.00')
    cd.categories = [f"c{i}" for i in range(7)]
    cd.add_series("Low", lows)
    cd.add_series("Range", [h - l for h, l in zip(highs, lows)])
    X, Y, W, H = 0.45, 1.95, 8.6, 3.35
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, Inches(X), Inches(Y), Inches(W), Inches(H), cd).chart
    chart_text(ch, 8)
    ch.has_legend = False; ch.has_title = False
    ch._chartSpace.find(".//" + C + "autoTitleDeleted").set("val", "1")
    plot = ch.plots[0]; plot.gap_width = 130; plot.overlap = 100
    plot.series[0].format.fill.background()
    rngs = plot.series[1]
    for i, g in enumerate(groups):
        pt = rngs.points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(cols[g] if "barcol" not in mut or i != 5 else NAVY)
    va = ch.value_axis
    va.minimum_scale, va.maximum_scale, va.major_unit = 0, 60, 10
    va.has_major_gridlines = "grid" in mut
    va.tick_labels.number_format = '"$"0' if "axisfmt" not in mut else '0'
    va.tick_labels.number_format_is_linked = False
    va.tick_labels.font.size = Pt(8)
    va.format.line.fill.background()
    ca = ch.category_axis
    from pptx.enum.chart import XL_TICK_LABEL_POSITION as TLP; ca.tick_label_position = TLP.NONE
    ca.format.line.color.rgb = rgb("808080")
    # manual inner plot area so values map to slide positions
    pa = ch._chartSpace.find(".//" + C + "plotArea")
    lay = pa.find(C + "layout")
    if lay is None:
        lay = etree.Element(C + "layout"); pa.insert(0, lay)
    lx, ly, lw, lh = 0.07, 0.03, 0.92, 0.94
    lay.append(etree.fromstring(f'<c:manualLayout xmlns:c="{C[1:-1]}"><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>'
                                f'<c:x val="{lx}"/><c:y val="{ly}"/><c:w val="{lw}"/><c:h val="{lh}"/></c:manualLayout>'))
    px0, pw, py0, ph = X + lx * W, lw * W, Y + ly * H, lh * H
    ypos = lambda v: py0 + ph * (1 - v / 60)
    step = pw / 7
    cx = [px0 + step * (i + 0.5) for i in range(7)]
    for i in range(7):
        tb(s, cx[i] - 0.4, ypos(highs[i]) - 0.2, 0.8, 0.17, f"${highs[i]:.2f}", size=8, align=PP_ALIGN.CENTER)
        tb(s, cx[i] - 0.4, ypos(lows[i]) + 0.03, 0.8, 0.17, f"${lows[i]:.2f}", size=8, align=PP_ALIGN.CENTER)
    labels = ["52-week close as of 01/30/2020", "Analyst price targets as of 01/30/2020", "Analyst price targets as of 11/04/2020",
              [("Transaction multiples", {}), ("4", {"sup": True})], [("Trading multiples", {}), ("3", {"sup": True})],
              [("DCF", {}), ("5", {"sup": True})], [("DCF", {}), ("5", {"sup": True})]]
    for i, lab in enumerate(labels):
        runs = [[(lab, {})]] if isinstance(lab, str) else [lab]
        g = groups[i]
        tb(s, cx[i] - 0.5, 1.3, 1.0, 0.45, runs, size=7, color=("000000" if g == 0 else cols[g]), align=PP_ALIGN.CENTER,
           anchor=MSO_ANCHOR.MIDDLE, line=("808080" if g == 0 else cols[g]), dash=True, shape=MSO_SHAPE.RECTANGLE)
    for g, (a, b, text) in enumerate(((0, 3, "For reference purposes only"), (4, 5, "Management Base Case"), (6, 6, "Management Upside Case – For reference only"))):
        tb(s, cx[a] - 0.55, 0.95, cx[b] - cx[a] + 1.1, 0.3, text, size=7.5, bold=True, color=(NAVY if g < 2 else "808080"),
           align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, line=("808080" if g else NAVY), shape=MSO_SHAPE.RECTANGLE)
    # medians and the high since the market low: diamonds
    for i, r in enumerate(ranges):
        if r["marker_usd_per_share"]:
            v = float(r["marker_usd_per_share"])
            d = s.shapes.add_shape(MSO_SHAPE.DIAMOND, Inches(cx[i] - 0.08), Inches(ypos(v) - 0.08), Inches(0.16), Inches(0.16))
            d.fill.solid(); d.fill.fore_color.rgb = rgb("C6D9F1" if "palette" not in mut else "FF00FF"); d.line.fill.background()
    tb(s, cx[0] + 0.3, ypos(37.35) - 0.12, 0.8, 0.45, [[("High between 3/23/20 – 9/10/20: $37.35", {}), ("1", {"sup": True})]], size=7)
    tb(s, cx[1] + 0.3, ypos(31.5) - 0.1, 0.6, 0.3, [[("Median $31.50", {}), ("2", {"sup": True})]], size=7)
    tb(s, cx[2] + 0.3, ypos(45) - 0.1, 0.6, 0.3, [[("Median: $45.00", {}), ("2", {"sup": True})]], size=7)
    m = {r["item"]: float(r["value"]) for r in mkt}
    for v, col, lab, side in ((m["Current share price (close)"], PURPLE, "Current (11/04/20): $43.20", "l"),
                              (m["Buyer offer per share (latest)"], TEAL, "Traton offer (10/15/20): $44.50", "r"),
                              (m["Unaffected share price (close)"], ORANGE, "Unaffected (01/30/20): $24.07", "r")):
        if "refline" in mut and col == TEAL:
            continue
        ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(px0), Inches(ypos(v)), Inches(px0 + pw), Inches(ypos(v)))
        ln.line.color.rgb = rgb(col); ln.line.width = Pt(1.25); ln.line.dash_style = 4
        if side == "l":
            tb(s, 0.02, ypos(v) - 0.22, 0.62, 0.4, lab, size=7, bold=True, color=col)
        else:
            tb(s, 9.07, ypos(v) - (0.42 if col == TEAL else 0.05), 0.85, 0.4, lab, size=7, bold=True, color=col)
    under = {0: ["High: 03/01/2019", "Low: 08/27/2019"], 3: ["LTM 2020E EBITDA", "10.0x – 15.0x", "$370mm"],
             4: ["2021E EBITDAPO", "7.0x – 12.0x", "$594mm"], 5: ["Discount rate:", "9.5% – 10.5%", "TVGR:", "1.0% – 2.0%"],
             6: ["Discount rate:", "9.5% – 10.5%", "TVGR:", "1.0% – 2.0%"]}
    for i, lines in under.items():
        tb(s, cx[i] - 0.6, 5.33, 1.2, 0.62, [[(t, {})] for t in lines], size=7, align=PP_ALIGN.CENTER)
    notes = [[("Source: Navistar management projections, FactSet as of 11/04/20, Balance sheet date forecasted as of 10/31/20; Valuation date of 10/31/20", {})],
             [("1", {"sup": True}), (" Highest close between the S&P 500 low of 03/23/20 and 09/10/20, the day before the $43.00 offer; ", {}),
              ("2", {"sup": True}), (" Median analyst price target at each date; ", {}),
              ("3", {"sup": True}), (" Bridge: net debt $1,833mm, preferred $2mm, minority interest $2mm, less affiliates $30mm; post-tax pension and OPEB $1,442mm; FinCo equity at book $347mm; ", {}),
              ("4", {"sup": True}), (" Bridge: net debt $1,833mm, preferred $2mm, minority interest $2mm, less affiliates $30mm; ", {}),
              ("5", {"sup": True}), (" As note 4, plus post-tax litigation mid-point $391mm, post-tax pension and OPEB $1,442mm, PV of NOLs $430mm (incl. $80mm R&D credit) and FinCo equity $347mm", {})]]
    source(s, notes, y=6.05, w=9.1, h=0.9, mut=mut)
    return s


def page3(prs, proj, prof, mkt, bs, mut):
    s = prs.slides.add_slide(prs.slide_layouts.get_by_name("Title and Subtitle"))
    s.shapes.title.text = "Navistar implied acquisition multiples"
    s.placeholders[1].text = "Including NOLs and potential litigation liabilities"
    m = {r["item"]: float(r["value"]) for r in mkt}
    offer, unaff, hi = m["Buyer offer per share (latest)"], m["Unaffected share price (close)"], m["52-week high close before unaffected date"]
    fdso = 100.2
    eq = offer * fdso
    nd = 1833 + 2 + 2 - 30 + 391 - 430
    ev = eq + nd
    adj = ev + 1442
    mfg = adj - 347
    base = {int(r["fiscal_year"][:4]): float(r["adj_ebitda_usd_mm"]) for r in proj if r["case"] == "Management Base Case"}
    pm = {(r["metric"], int(r["fiscal_year"][:4])): float(r["usd_mm"]) for r in prof}
    rows = [
        ("Navistar Offer Price", f"${offer:.2f}", "bold"),
        ("Premium to unaffected price of $24.07 as of 1/30/20", f"{(offer / unaff - 1) * 100:.1f}%", "italic"),
        ("Premium to unaffected 52-week high of $39.15 as of 1/30/20", f"{(offer / hi - 1) * 100:.1f}%", "italic"),
        ("FDSO (mm)", f"{fdso:.1f}", ""),
        ("Implied Equity Value", f"${eq:,.0f}", "sub"),
        ("Plus: Industrial Net Debt and Other", f"{nd:,.0f}", "1"),
        ("Implied Enterprise Value", f"${ev:,.0f}", "sub"),
        ("Plus: Tax Affected Unfunded Pension & OPEB", "1,442", "2"),
        ("Implied Adj. Enterprise Value", f"${adj:,.0f}", "sub"),
        ("Less: Book Value of FinCo Equity", "(347)", "3"),
        ("Implied Adj. Manufacturing Enterprise Value", f"${mfg:,.0f}", "sub"),
    ]
    mult = [("TEV / EBITDA", ev, [base[2020], base[2021]]),
            ("Adj. TEV / EBITDAPO", adj, [pm[("Adj. EBITDAPO (WholeCo)", 2020)], pm[("Adj. EBITDAPO (WholeCo)", 2021)]]),
            ("Adj. Manufacturing TEV / Manufacturing EBITDAPO", mfg, [pm[("Manufacturing EBITDAPO", 2020)], pm[("Manufacturing EBITDAPO", 2021)]])]
    tb(s, 0.45, 0.98, 4, 0.18, "($ in millions, except per share)", size=8, bold=True, italic=True)
    n = len(rows) + 2 + 3 * 3
    gf = s.shapes.add_table(n, 3, Inches(0.45), Inches(1.18), Inches(9.1), Inches(0.205 * n))
    tbl = gf.table
    tblPr = tbl._tbl.tblPr
    tblPr.set("firstRow", "0"); tblPr.set("bandRow", "0")
    sid = tblPr.find(A + "tableStyleId")
    if sid is None:
        sid = etree.SubElement(tblPr, A + "tableStyleId")
    sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    tbl.columns[0].width, tbl.columns[1].width, tbl.columns[2].width = Inches(5.6), Inches(1.9), Inches(1.6)
    for r in tbl.rows:
        r.height = Inches(0.205)

    def cell(r, c, text, bold=False, italic=False, align=PP_ALIGN.LEFT, color="000000", fill=None, sup=None, indent=False, underline=False):
        ce = tbl.cell(r, c)
        ce.margin_top = ce.margin_bottom = 0
        ce.margin_left = Inches(0.25 if indent else 0.05); ce.margin_right = Inches(0.05)
        ce.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = ce.text_frame
        p = tf.paragraphs[0]; p.alignment = align
        run = p.add_run(); run.text = text
        f = run.font; f.name = "Arial"; f.size = Pt(8); f.bold = bold; f.italic = italic; f.color.rgb = rgb(color); f.underline = underline
        if sup:
            r2 = p.add_run(); r2.text = f"({sup})"; r2.font.size = Pt(8); r2.font.name = "Arial"; r2.font.bold = bold
            r2._r.get_or_add_rPr().set("baseline", "30000" if "sup" not in mut else "0")
        if fill:
            ce.fill.solid(); ce.fill.fore_color.rgb = rgb(fill)
        else:
            ce.fill.background()
        return ce

    def rule(r, color="808080"):
        for c in range(3):
            tcPr = tbl.cell(r, c)._tc.get_or_add_tcPr()
            ln = etree.SubElement(tcPr, A + "lnT", w="6350")
            etree.SubElement(etree.SubElement(ln, A + "solidFill"), A + "srgbClr").set("val", color)
            tcPr.insert(0, ln)
    for i, (label, val, kind) in enumerate(rows):
        sub = kind == "sub"
        fill = SUBFILL if sub and "subfill" not in mut else None
        bold = sub or kind == "bold"
        it = kind == "italic"
        tbl.cell(i, 0).merge(tbl.cell(i, 1))
        cell(i, 0, label, bold=bold, italic=it, fill=fill, sup=(kind if kind in "123" and kind else None), indent=(it or kind in ("1", "2", "3")))
        cell(i, 2, val, bold=bold, italic=it, align=PP_ALIGN.RIGHT, fill=fill)
        if sub:
            rule(i)
    r0 = len(rows)
    tbl.cell(r0, 0).merge(tbl.cell(r0, 2))
    cell(r0, 0, "Valuation Multiples", bold=True, color="FFFFFF", fill=NAVY)
    rr = r0 + 1
    for g, (label, val, metrics) in enumerate(mult):
        cell(rr, 0, label, bold=True, underline=True)
        if g == 0:
            cell(rr, 1, "Metric", bold=True, align=PP_ALIGN.RIGHT)
        rr += 1
        for yr, mv in zip(("2020E", "2021E"), metrics):
            cell(rr, 0, yr, indent=True)
            cell(rr, 1, f"${mv:,.0f}", align=PP_ALIGN.RIGHT)
            cell(rr, 2, f"{val / mv:.1f}x", align=PP_ALIGN.RIGHT)
            rr += 1
    for r in range(n):
        for c in range(3):
            ce = tbl.cell(r, c)
            if not ce.text_frame.text and ce.fill.type is None:
                ce.fill.background()
    src = [[("Source: Company Filings, Navistar Management Projections, Bloomberg", {})],
           [("(1) Net debt of $1,833mm forecast as of 10/31/20, preferred stock of $2mm, minority interest of $2mm, less investment in affiliates of $30mm; plus $391mm post-tax mid-point of litigation risk; less PV of NOLs of $430mm including $80mm of R&D credit", {})],
           [("(2) Post-tax underfunded pension and OPEB of $1,442mm (21% tax rate; pre-tax pension $1,468mm and OPEB $356mm as of 10/31/20)", {})],
           [("(3) FinCo equity at 1.0x book value of $347mm, reduced for the intercompany loan to Manufacturing, per management", {})]]
    source(s, src, y=6.2, w=9.1, h=0.8, mut=mut)
    return s, ev, ev / base[2021]


def add_slide_number(s):
    for ph in s.slide_layout.placeholders:
        if ph.placeholder_format.idx == 12:
            el = copy.deepcopy(ph._element)
            for t in el.iter(A + "t"):
                t.text = ""
            p = el.find(".//" + A + "p")
            for r in list(p):
                if r.tag in (A + "r", A + "fld"):
                    p.remove(r)
            fld = etree.SubElement(p, A + "fld", id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", type="slidenum")
            rp = etree.SubElement(fld, A + "rPr", lang="en-US", sz="800")
            etree.SubElement(rp, A + "latin", typeface="Arial")
            etree.SubElement(fld, A + "t").text = "‹#›"
            end = p.find(A + "endParaRPr")
            if end is not None:
                p.remove(end); p.append(end)
            s.shapes._spTree.append(el)


def build(out, mut=()):
    MUT.clear(); MUT.update(mut)
    prs = Presentation(os.path.join(PACK, "template.pptx"))
    proj, cons = read("01_management_projections.csv"), read("03_consensus.csv")
    page1(prs, proj, cons, mut)
    page2(prs, read("04_valuation_ranges.csv"), read("05_market_data.csv"), mut)
    _, ev, mult = page3(prs, proj, read("02_profit_measures.csv"), read("05_market_data.csv"), None, mut)
    if "slidenum" not in mut:
        for s in prs.slides:
            add_slide_number(s)
    if "order" in mut:
        lst = prs.slides._sldIdLst; ids = list(lst); lst.remove(ids[0]); lst.append(ids[0])
    prs.save(out)
    return f"Implied enterprise value ${ev:,.0f}mm; 2021E TEV / EBITDA {mult:.1f}x"


if __name__ == "__main__":
    print(build(sys.argv[1], tuple(sys.argv[2:])))
