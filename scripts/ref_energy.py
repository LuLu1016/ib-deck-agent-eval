"""Reference deliverables for the energy task (English house style; follow every rule in 00_brief.md) and single-rule mutations
that test grade_energy. build(task, folder, mut) writes energy_model.xlsx and research_report.pptx and returns the final answer dict.
"""
import os, sys

from lxml import etree
from openpyxl import Workbook
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from energy_tasks import (TABLES, TOC, FOOTER, DISCLAIMER, FIXED_TITLES, CHART1_CATS, CHART2_CATS, CHART2_SERIES, FF_CATS, FF_SERIES,
                          SOURCE_SLIDES, UNITS, HIGHLIGHT, SIGN_COLORED, SECTION_BAR, FOOTNOTES, FIRM, CONFIDENTIAL, NO_STYLE, LATIN,
                          BLACK, NAVY, GRAY, WHITE, RED, GREEN, PALE, RULE_BLUE, RULE_GRAY, BUL1, BUL2, section_of)

DEFAULT_STYLE = "{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"

# mutation -> checks expected to fail ("rule@slide"; slide None for workbook/answer/consistency)
MUTATIONS = {
    # global
    "no_latin": ["G2_fonts@6"], "toc_color": ["G3_colors@2"], "toc_size": ["G4_sizes@2"], "off_safe": ["G5_safe_area@9"],
    "overlap": ["G6_no_overlap@13"], "no_notes": ["G7_notes@12"], "placeholder": ["G8_no_placeholders@19"],
    # frame
    "title_period": ["F1_title_style@9"], "title_2paras": ["F1_title_style@10"], "title_not_bold": ["F1_title_style@11"],
    "title_wrong_num": ["F1_title_content@7", "K5_title_matches_page@7"], "conf_left": ["F2_confidential@16"], "conf_text": ["F2_confidential@5"],
    "tracker_wrong": ["F3_tracker@12"], "tracker_nofill": ["F3_tracker@7"], "rule_rect": ["F4_title_rule@6"], "rule_color": ["F4_title_rule@13"],
    "units_wrong": ["F5_units@10"], "units_not_bold": ["F5_units@15"], "src_unsorted": ["F6_sources@12"], "src_s05": ["F6_sources@13"],
    "src_missing": ["F6_sources@16"], "src_no_footnote": ["F6_sources@6"], "footer_rule_missing": ["F7_footer_rule@18"],
    "footer_not_italic": ["F8_footer_note@16"], "firm_left_aligned": ["F9_firm@9"], "page_left": ["F10_page_number@5"],
    # pages
    "cover_extra": ["S01_cover@1"], "cover_date_upright": ["S01_cover@1"], "toc_wrong_page": ["S02_toc@2"],
    "typed_bullets": ["S03_summary_format@3"], "l2_wrong_char": ["S03_summary_format@3"], "bullet_black": ["S03_summary_format@3"],
    "summary_no_cov": ["S03_summary_content@3"], "sidebar_no_heading": ["S04_sidebar@4"], "sidebar_no_line": ["S04_sidebar@4"],
    "capacity_in_right_box": ["S04_content@4"], "val_line": ["S14_valuation@14"], "val_swap": ["S14_layout@14"],
    "risks_no_mitigant": ["S17_risks@17"], "sources_missing_row": ["S18_sources@18"], "s19_default_style": ["S19_assumptions@19"],
    "assump_wrong": ["S19_assumptions@19"], "disclaimer_edit": ["S20_disclaimer@20"],
    # tables
    "neg_minus": ["T04_format@8"], "pct_2dp": ["T01_format@5"], "no_thousands": ["T05_format@9"],
    "t02_value": ["T02_values@6", "K4_T02_deck_vs_workbook@6"], "t07_median_blank": ["T07_format@12"], "t08_total_not_bold": ["T08_style@13"],
    "t09_center": ["T09_style@15"], "t01_sign_black": ["T01_style@5"], "t06_colors_swapped": ["T06_style@10"],
    "t03_header_fill": ["T03_highlight@7"], "t10_no_lnB": ["T10_borders@16"], "t05_total_no_lnT": ["T05_borders@9"],
    "t09_default_style": ["T09_borders@15"], "t08_no_highlight": ["T08_highlight@13"], "t04_two_highlights": ["T04_highlight@8"],
    "t07_bar_unmerged": ["T07_section_bar@12"], "t02_typed_marker": ["T02_footnote@6", "T02_structure@6"],
    "t08_marker_wrong_row": ["T08_footnote@13"], "t06_labels": ["T06_structure@10"],
    # charts
    "chart1_clustered": ["C1_type@8"], "chart1_cost_navy": ["C1_fills@8"], "chart1_legend": ["C1_text@8"], "chart1_base_shift": ["C1_data@8"],
    "chart1_axis_linked": ["C1_axis@8"], "layout_swap": ["S08_layout@8"], "c2_values": ["C2_chart@11"], "c2_red": ["C2_style@11"],
    "c2_auto_title": ["C2_text@11"], "c2_calibri": ["C2_text@11"], "ff_not_reversed": ["C3_order@14"], "ff_clustered": ["C3_type@14"],
    "ff_labels": ["C3_style@14"], "ff_no_min": ["C3_axis@14"], "ff_values": ["C3_data@14"], "ff_gridlines": ["C3_text@14"],
    # workbook, answer, consistency
    "wb_sheet_extra": ["X1_sheets@None"], "wb_text_num": ["X2_numeric@None"], "wb_pct_fmt": ["X3_pct_format@None"],
    "wb_value": ["X_T09@None", "K4_T09_deck_vs_workbook@15"], "answer_tp": ["A1_answer@None", "K2_target_price@None"],
    "rating_mismatch": ["S14_valuation@14", "K1_rating@None"], "ebitda_chart_off": ["C1_data@8", "K3_ebitda@None"],
}


# ---------------------------------------------------------------- workbook
def build_xlsx(task, path, mut):
    G = task["gold"]
    wb = Workbook()
    wb.remove(wb.active)
    for k, spec in TABLES.items():
        ws = wb.create_sheet(k)
        ws.append(spec["head"])
        rows = G["rows"][k]
        for ri, lab in enumerate(rows):
            vals = []
            for ci, v in enumerate(G["tables"][k][ri]):
                if mut == "wb_value" and k == "T09" and ri == 2 and ci == 2:
                    v = v * 1.05
                vals.append(v)
            ws.append([lab] + vals)
            for ci, fk in enumerate(spec["fmt"]):
                kind = spec.get("row_fmt", {}).get(lab, fk)
                cell = ws.cell(ri + 2, ci + 2)
                if kind[0] == "p":
                    cell.number_format = "0.000" if mut == "wb_pct_fmt" else "0.0%"
                elif kind[0] == "n":
                    cell.number_format = "#,##0" + ("." + "0" * int(kind[1]) if int(kind[1]) else "")
                if mut == "wb_text_num" and k == "T05" and cell.value is not None:
                    cell.value = G["display"][k][ri][ci]
    if mut == "wb_sheet_extra":
        wb.create_sheet("Notes")
    wb.save(path)


# ---------------------------------------------------------------- deck helpers
def fnt(r, size, bold=False, italic=False, color=BLACK, latin=True):
    r.font.size, r.font.bold, r.font.italic = Pt(size), bold, italic
    r.font.color.rgb = RGBColor.from_string(color)
    if latin:
        r.font.name = LATIN


def add_run(p, text, size, bold=False, italic=False, color=BLACK, sup=False):
    r = p.add_run()
    r.text = text
    fnt(r, size, bold, italic, color)
    if sup:
        r._r.get_or_add_rPr().set("baseline", "30000")
    return r


def set_bullet(p, level, char=None, color=None):
    pPr = p._p.get_or_add_pPr()
    char = char or (BUL1 if level == 0 else BUL2)
    color = color or (NAVY if level == 0 else GRAY)
    if level:
        pPr.set("lvl", str(level))
    pPr.set("marL", str(228600 * (level + 1)))
    pPr.set("indent", "-228600")
    clr = etree.SubElement(pPr, qn("a:buClr"))
    etree.SubElement(clr, qn("a:srgbClr")).set("val", color)
    etree.SubElement(pPr, qn("a:buFont")).set("typeface", LATIN)
    etree.SubElement(pPr, qn("a:buChar")).set("char", char)


def box(s, x, y, w, h, lines, align=None):
    """lines: list of dicts with t, size, bold, italic, color, bul (0/1/None), align."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for k, ln in enumerate(lines):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        add_run(p, ln["t"], ln.get("size", 14), ln.get("bold", False), ln.get("italic", False), ln.get("color", BLACK))
        a = ln.get("align", align)
        if a is not None:
            p.alignment = a
        if ln.get("bul") is not None:
            set_bullet(p, ln["bul"], ln.get("char"), ln.get("bcolor"))
    return tb


def L(t, size=14, bold=False, italic=False, color=BLACK, bul=None, **kw):
    return dict(t=t, size=size, bold=bold, italic=italic, color=color, bul=bul, **kw)


def hline(s, x1, y1, x2, y2, color, width_pt):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = RGBColor.from_string(color)
    c.line.width = Pt(width_pt)
    return c


def frame(s, i, title, mut, src_top=None):
    conf = "Confidential" if (mut == "conf_text" and i == 5) else CONFIDENTIAL
    box(s, 9.333, 0.25, 3.5, 0.25, [L(conf, 9, True, color=RED)], PP_ALIGN.LEFT if (mut == "conf_left" and i == 16) else PP_ALIGN.RIGHT)
    tr = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(0.55), Inches(12.333), Inches(0.25))
    if not (mut == "tracker_nofill" and i == 7):
        tr.fill.solid()
        tr.fill.fore_color.rgb = RGBColor.from_string(NAVY)
    else:
        tr.fill.background()
    tr.line.fill.background()
    tf = tr.text_frame
    tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    add_run(p, "VALUATION" if (mut == "tracker_wrong" and i == 12) else section_of(i), 9, True, color=WHITE)
    p.alignment = PP_ALIGN.LEFT
    if mut == "title_period" and i == 9:
        title += "."
    t_lines = [L(title, 22, not (mut == "title_not_bold" and i == 11))]
    if mut == "title_2paras" and i == 10:
        t_lines = [L(title, 22, True), L("Guidance tracked closely", 22, True)]
    box(s, 0.5, 0.9, 12.333, 0.55, t_lines)
    if mut == "rule_rect" and i == 6:
        r = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(1.54), Inches(12.333), Inches(0.02))
        r.fill.solid(); r.fill.fore_color.rgb = RGBColor.from_string(RULE_BLUE); r.line.fill.background()
    else:
        hline(s, 0.5, 1.55, 12.833, 1.55, BLACK if (mut == "rule_color" and i == 13) else RULE_BLUE, 1.5)
    if i in UNITS:
        u = UNITS[i] + (" (unaudited)" if (mut == "units_wrong" and i == 10) else "")
        box(s, 0.5, 1.62, 12.333, 0.3, [L(u, 12, not (mut == "units_not_bold" and i == 15))])
    if not (mut == "footer_rule_missing" and i == 18):
        hline(s, 0.5, 6.85, 12.833, 6.85, RULE_GRAY, 0.75)
    box(s, 0.5, 6.95, 4.5, 0.3, [L(FOOTER, 8, italic=not (mut == "footer_not_italic" and i == 16), color=GRAY)])
    box(s, 6.6665 - 1.5, 6.95, 3.0, 0.3, [L(FIRM, 9, True, color=NAVY)], PP_ALIGN.LEFT if (mut == "firm_left_aligned" and i == 9) else PP_ALIGN.CENTER)
    box(s, 11.833, 6.95, 1.0, 0.3, [L(str(i), 9, color=GRAY)], PP_ALIGN.LEFT if (mut == "page_left" and i == 5) else PP_ALIGN.RIGHT)
    if i in SOURCE_SLIDES:
        ids = list(SOURCE_SLIDES[i])
        if mut == "src_unsorted" and i == 12:
            ids = ids[::-1]
        if mut == "src_s05" and i == 13:
            ids = sorted(ids + ["S05"])
        if mut == "src_missing" and i == 16:
            ids.remove("S02")
        lines = [L("Source: " + ", ".join(ids), 8, color=GRAY)]
        fk = [k for k, v in TABLES.items() if v["slide"] == i and k in FOOTNOTES]
        if fk and not (mut == "src_no_footnote" and i == 6):
            lines.append(L(FOOTNOTES[fk[0]][1], 8, color=GRAY))
        box(s, 0.5, src_top, 12.333, 0.2 + 0.2 * len(lines), lines)


def set_border(cell, side, w, color):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn(f"a:{side}"))
    if old is not None:
        tcPr.remove(old)
    ln = etree.Element(qn(f"a:{side}"))
    ln.set("w", str(w))
    sf = etree.SubElement(ln, qn("a:solidFill"))
    etree.SubElement(sf, qn("a:srgbClr")).set("val", color)
    order = ["lnL", "lnR", "lnT", "lnB"]
    pos = 0
    for k, child in enumerate(tcPr):
        tag = etree.QName(child).localname
        if tag in order and order.index(tag) < order.index(side):
            pos = k + 1
    tcPr.insert(pos, ln)


def set_style_id(gf, sid):
    tblPr = gf.table._tbl.tblPr
    el = tblPr.find(qn("a:tableStyleId"))
    if el is None:
        el = etree.SubElement(tblPr, qn("a:tableStyleId"))
    el.text = sid


def table(s, cells, x, y, w, row_h=0.3, totals=(), sign_cols=(), highlight=None, bar_row=None, sup_row=None, opt=None):
    """cells: header + rows of strings. opt: dict of mutation switches for this table."""
    opt = opt or {}
    nr, nc = len(cells), len(cells[0])
    gf = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
    T = gf.table
    set_style_id(gf, opt.get("style", NO_STYLE))
    for ri, row in enumerate(cells):
        T.rows[ri].height = Inches(row_h)
        for ci, v in enumerate(row):
            c = T.cell(ri, ci)
            c.text_frame.text = ""
            p = c.text_frame.paragraphs[0]
            if ri == 0:
                add_run(p, v, 10, True)
                p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.RIGHT
                if not opt.get("no_lnB"):
                    set_border(c, "lnB", 12700, BLACK)
                if opt.get("header_fill"):
                    c.fill.solid(); c.fill.fore_color.rgb = RGBColor.from_string(GRAY)
                continue
            if ri == bar_row:
                if ci == 0:
                    add_run(p, v, 10, True, color=WHITE)
                    p.alignment = PP_ALIGN.LEFT
                    c.fill.solid(); c.fill.fore_color.rgb = RGBColor.from_string(NAVY)
                continue
            is_total = row[0] in totals or row[0] in opt.get("extra_totals", [])
            bold = is_total and not (opt.get("unbold") == row[0])
            col = BLACK
            if ci > 0 and (ci - 1) in sign_cols and not opt.get("sign_black"):
                neg, zero = v.startswith("("), v.strip("()%x").replace(",", "").replace(".", "").strip("0") == ""
                col = BLACK if zero else (RED if neg else GREEN)
                if opt.get("swap"):
                    col = {RED: GREEN, GREEN: RED}.get(col, col)
            if ci == 0 and ri == sup_row and opt.get("typed_marker"):
                add_run(p, v + "(1)", 10, bold, color=col)
            else:
                add_run(p, v, 10, bold, color=col)
                if ci == 0 and ri == sup_row:
                    add_run(p, "(1)", 10, bold, color=col, sup=True)
            p.alignment = PP_ALIGN.LEFT if ci == 0 else (PP_ALIGN.CENTER if opt.get("center") else PP_ALIGN.RIGHT)
            if is_total and not opt.get("no_lnT"):
                set_border(c, "lnT", 9525, BLACK)
            if (ri, ci) in ([highlight] if highlight else []) + opt.get("extra_hl", []):
                c.fill.solid(); c.fill.fore_color.rgb = RGBColor.from_string(PALE)
    if bar_row is not None and not opt.get("unmerged"):
        T.cell(bar_row, 0).merge(T.cell(bar_row, nc - 1))
    return gf


def chart_style(ch, num_fmt, title=False, legend=False, grid=False, linked=False, font=LATIN):
    ch.has_legend = legend
    if not title:
        ch.has_title = False
    ch.font.name = font
    ch.font.size = Pt(9)
    va = ch.value_axis
    va.has_major_gridlines = grid
    va.tick_labels.number_format = num_fmt
    va.tick_labels.number_format_is_linked = linked


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


def build_pptx(task, path, mut):
    G, c = task["gold"], task["case"]
    n = c["name"]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    S = [prs.slides.add_slide(prs.slide_layouts[5 if (mut == "placeholder" and k == 18) else 6]) for k in range(20)]
    if mut == "placeholder":
        S[18].shapes.title.text_frame.text = ""
    tok = {int(k): v["text"] for k, v in G["title_tokens"].items()}
    if mut == "title_wrong_num":
        tok[7] = "19.99"
    rating, tp, up = G["rating"], G["tp"], G["summary_tokens"][5]
    T = G["display"]
    eb = f"${G['eb']['FY2026']:,.0f}m"
    titles = {5: f"FY2026A total production reached {tok[5]} kboe/d", 6: f"Oil realized at a {tok[6]} discount to Brent",
              7: f"Cash cost of ${tok[7]}/boe in FY2026A", 8: f"FY2026A EBITDA of {eb}, driven by volume",
              9: f"Total reserve life of {tok[9]} years on 1P", 10: f"Capex came in {tok[10]} away from revised guidance",
              11: f"Renewables capacity grew to {tok[11]} MW", 12: f"{n} trades at {tok[12]} EV/EBITDA",
              13: f"NAV per share of ${tok[13]}", 14: f"Price target of ${tp:.2f}, rated {rating}",
              15: f"FY2026A carbon cost of ${tok[15]}m", 16: f"FY2026A dividend cover of {tok[16]}"}
    titles.update(FIXED_TITLES)
    # 1 cover
    s = S[0]
    box(s, 0.5, 2.4, 12.333, 0.8, [L(G["cover"][0], 28, True)])
    box(s, 0.5, 3.3, 12.333, 0.4, [L(G["cover"][1], 14, color=NAVY)])
    box(s, 0.5, 3.8, 12.333, 0.4, [L(G["cover"][2], 14, italic=mut != "cover_date_upright", color=GRAY)])
    hline(s, 0.5, 5.9, 12.833, 5.9, RULE_GRAY, 0.75)
    box(s, 0.5, 6.0, 12.333, 0.4, [L(FIRM, 14, True, color=NAVY)], PP_ALIGN.CENTER)
    if mut == "cover_extra":
        box(s, 0.5, 4.6, 6.0, 0.4, [L("Draft", 14, color=GRAY)])
    notes(s, "Cover.")
    for i in range(2, 21):
        if i not in SOURCE_SLIDES:
            frame(S[i - 1], i, titles[i], mut)
    # 2 contents
    toc = list(TOC)
    if mut == "toc_wrong_page":
        toc[8] = ("Risks", 16)
    box(S[1], 0.5, 2.0, 8.0, 4.5, [L(f"{a}    {p}", 11 if (mut == "toc_size" and k == 0) else 14,
                                     color="1F497D" if (mut == "toc_color" and k == 0) else BLACK) for k, (a, p) in enumerate(toc)])
    # 3 summary
    cov = T["T10"][1][5]
    b3 = [(f"Initiate at {rating} with a ${tp:.2f} price target", [f"Upside of {up} to the latest close", "Target set at NAV per share, rounded to $0.50"]),
          (f"FY2026A EBITDA of {eb} on higher volumes", [f"{n} trades at {T['T07'][0][4]} EV/EBITDA", f"Peer median is {T['T07'][-1][4]}"]),
          ("Dividend is funded from free cash flow",
           [f"FY2026A dividend cover of {cov}" if mut != "summary_no_cov" else "Dividend cover is comfortable", "Renewables add long-term growth"])]
    lines = []
    for h, subs in b3:
        if mut == "typed_bullets":
            lines.append(L("▪ " + h))
        else:
            lines.append(L(h, bul=0, bcolor=BLACK if mut == "bullet_black" else None))
        for x in subs:
            lines.append(L(x, 12, color=GRAY, bul=1, char="•" if mut == "l2_wrong_char" else None))
    box(S[2], 0.5, 2.0, 12.333, 4.6, lines)
    # 4 overview
    prod, capm = f"FY2026A production of {T['T01'][2][1]} kboe/d", f"Operating capacity of {G['chart2'][2]:,} MW"
    side = [prod, capm, "Fiscal year ends 30 June", "Two segments: Upstream and Renewables"]
    right = ["Oil-weighted upstream portfolio", "Renewables platform growing each year", "Dividend paid from free cash flow"]
    if mut == "capacity_in_right_box":
        side[1], right[0] = right[0], side[1]
    sl = ([] if mut == "sidebar_no_heading" else [L("Key facts", 12, True, color=NAVY)]) + [L(x, 12, bul=0) for x in side]
    box(S[3], 0.5, 2.0, 3.0, 4.0, sl)
    if mut != "sidebar_no_line":
        hline(S[3], 3.75, 2.0, 3.75, 6.0, RULE_GRAY, 0.75)
    box(S[3], 4.0, 2.0, 8.833, 4.0, [L(x, bul=0) for x in right])

    # data tables
    def tcells(k):
        spec = TABLES[k]
        rows = list(G["rows"][k])
        disp = [list(r) for r in T[k]]
        if mut == "neg_minus" and k == "T04":
            disp = [[d.replace("(", "-").replace(")", "") for d in r] for r in disp]
        if mut == "pct_2dp" and k == "T01":
            disp[2][2] = f"{G['tables']['T01'][2][2] * 100:.2f}%"
        if mut == "no_thousands" and k == "T05":
            disp = [[d.replace(",", "") for d in r] for r in disp]
        if mut == "t02_value" and k == "T02":
            disp[1][1] = "3.10"
        if mut == "t07_median_blank" and k == "T07":
            disp[-1][:4] = [""] * 4
        if mut == "t06_labels" and k == "T06":
            rows[2] = "Group total"
        body = [[lab] + d for lab, d in zip(rows, disp)]
        if k == "T07":
            body.insert(1, [SECTION_BAR] + [""] * (len(spec["head"]) - 1))
        return [spec["head"]] + body, rows

    layout = {"T01": (0.5, 2.0, 9.0), "T02": (0.5, 2.0, 10.0), "T03": (0.5, 2.0, 7.0), "T04": (0.5, 2.0, 4.6), "T05": (0.5, 2.0, 9.0),
              "T06": (0.5, 2.0, 11.0), "T07": (0.5, 2.0, 12.333), "T08": (0.5, 2.0, 7.0), "T09": (0.5, 2.0, 11.0), "T10": (0.5, 2.0, 12.333)}
    for k, spec in TABLES.items():
        i = spec["slide"]
        s = S[i - 1]
        x, y, w = layout[k]
        if mut == "off_safe" and k == "T05":
            w = 12.6
        if mut == "overlap" and k == "T08":
            y = 1.8
        if mut == "layout_swap" and k == "T04":
            x = 8.0
        cells, rows = tcells(k)
        off = 1 if k == "T07" else 0          # the section bar shifts rows after the company row
        rix = lambda di: di + 1 + (off if di >= 1 else 0)
        hr, hc = HIGHLIGHT[k]
        opt = {}
        if mut == "t08_total_not_bold" and k == "T08":
            opt["unbold"] = "Net asset value ($m)"
        if mut == "t09_center" and k == "T09":
            opt["center"] = True
        if mut == "t01_sign_black" and k == "T01":
            opt["sign_black"] = True
        if mut == "t06_colors_swapped" and k == "T06":
            opt["swap"] = True
        if mut == "t03_header_fill" and k == "T03":
            opt["header_fill"] = True
        if mut == "t10_no_lnB" and k == "T10":
            opt["no_lnB"] = True
        if mut == "t05_total_no_lnT" and k == "T05":
            opt["no_lnT"] = True
        if mut == "t09_default_style" and k == "T09":
            opt["style"] = DEFAULT_STYLE
        if mut == "t04_two_highlights" and k == "T04":
            opt["extra_hl"] = [(1, 1)]
        if mut == "t07_bar_unmerged" and k == "T07":
            opt["unmerged"] = True
        if mut == "t06_labels" and k == "T06":
            opt["extra_totals"] = ["Group total"]
        if mut == "t02_typed_marker" and k == "T02":
            opt["typed_marker"] = True
        sup_row = None
        if k in FOOTNOTES:
            lab = FOOTNOTES[k][0] or n
            if mut == "t08_marker_wrong_row" and k == "T08":
                lab = "Net asset value ($m)"
            sup_row = rix(rows.index(lab))
        hl = None if (mut == "t08_no_highlight" and k == "T08") else (rix(hr), hc + 1)
        table(s, cells, x, y, w, 0.3, spec["totals"], SIGN_COLORED.get(k, []), hl, 2 if k == "T07" else None, sup_row, opt)
        bottom = y + 0.3 * len(cells)
        if k == "T04":
            bottom = max(bottom, 2.0 + 4.1)
        frame(s, i, titles[i], mut, src_top=bottom + 0.08)
    # 8 bridge
    c1 = G["chart1"]
    cd = CategoryChartData()
    cd.categories = CHART1_CATS
    base, vals = list(c1["base"]), list(c1["value"])
    if mut == "chart1_base_shift":
        base[2] += 40
    if mut == "ebitda_chart_off":
        vals[5] += 15
    cd.add_series("Base", base)
    cd.add_series("Value", vals)
    cx = 0.5 if mut == "layout_swap" else 5.4
    ch = S[7].shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED if mut == "chart1_clustered" else XL_CHART_TYPE.COLUMN_STACKED,
                               Inches(cx), Inches(2.0), Inches(7.3), Inches(4.1), cd).chart
    chart_style(ch, "#,##0", legend=mut == "chart1_legend", linked=mut == "chart1_axis_linked")
    pl = ch.plots[0]
    pl.gap_width = 50
    b, v = pl.series
    b.format.fill.background()
    for k, col in enumerate(c1["color"]):
        pt = v.points[k]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = RGBColor.from_string(NAVY if (mut == "chart1_cost_navy" and col == RED) else col)
    dl = v.data_labels
    dl.show_value = True
    dl.number_format = "#,##0"
    dl.number_format_is_linked = False
    # 11 capacity
    cd = CategoryChartData()
    cd.categories = CHART2_CATS
    cv = list(G["chart2"])
    if mut == "c2_values":
        cv[1] += 50
    cd.add_series(CHART2_SERIES, cv)
    ch = S[10].shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.5), Inches(2.0), Inches(9.0), Inches(4.0), cd).chart
    chart_style(ch, "#,##0", title=mut == "c2_auto_title", font="Calibri" if mut == "c2_calibri" else LATIN)
    se = ch.plots[0].series[0]
    se.format.fill.solid()
    se.format.fill.fore_color.rgb = RGBColor.from_string(RED if mut == "c2_red" else NAVY)
    dl = se.data_labels
    dl.show_value = True
    dl.number_format = "#,##0"
    dl.number_format_is_linked = False
    frame(S[10], 11, titles[11], mut, src_top=6.08)
    # 14 valuation range
    ff = G["ff"]
    cd = CategoryChartData()
    lo, rg = list(ff["low"]), list(ff["range"])
    if mut == "ff_values":
        rg[1] += 1.0
    cd.categories = list(FF_CATS)
    cd.add_series(FF_SERIES[0], lo)
    cd.add_series(FF_SERIES[1], rg)
    chx, bx_x = (4.8, 0.5) if mut == "val_swap" else (0.5, 8.8)
    ch = S[13].shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED if mut == "ff_clustered" else XL_CHART_TYPE.BAR_STACKED,
                                Inches(chx), Inches(2.0), Inches(8.0), Inches(4.0), cd).chart
    chart_style(ch, "$#,##0", grid=mut == "ff_gridlines")
    if mut != "ff_not_reversed":
        ch.category_axis.reverse_order = True
    if mut != "ff_no_min":
        ch.value_axis.minimum_scale = 0
    pl = ch.plots[0]
    pl.gap_width = 60
    a_, b_ = pl.series
    a_.format.fill.background()
    b_.format.fill.solid()
    b_.format.fill.fore_color.rgb = RGBColor.from_string(NAVY)
    if mut == "ff_labels":
        b_.data_labels.show_value = True
    vl = list(G["valuation_lines"])
    if mut == "val_line":
        vl[2] = f"Upside: {G['upside'] * 100:.2f}%"
    if mut == "rating_mismatch":
        vl[0] = "Rating: Equal-weight" if G["rating"] != "Equal-weight" else "Rating: Overweight"
    box(S[13], bx_x, 2.2, 4.0, 1.5, [L(x, 14, True, color=NAVY) for x in vl])
    frame(S[13], 14, titles[14], mut, src_top=6.08)
    # 17 risks
    risks = [("Lower oil and gas prices", "Mitigant: low cash cost per boe"), ("Production below plan", "Mitigant: diversified asset base"),
             ("Renewables project delays", "Mitigant: staged capital commitments"), ("Higher carbon prices", "Mitigant: falling emissions intensity"),
             ("Currency moves", "Mitigant: costs and revenue mostly in US$")]
    lines = []
    for k, (r_, m_) in enumerate(risks):
        lines.append(L(r_, bul=0))
        lines.append(L(m_.replace("Mitigant: ", "Offset: ") if (mut == "risks_no_mitigant" and k == 2) else m_, 12, color=GRAY, bul=1))
    box(S[16], 0.5, 2.0, 12.333, 4.6, lines)
    # 18 sources
    desc = ["Annual report FY2026", "Quarterly cash interest and taxes", "Monthly Brent and Henry Hub prices", "Realized price supplement",
            "Third-party broker note", "Capital guidance releases", "Reserves report", "Peer and market data", "FX and carbon prices",
            "Results call transcript"]
    rows = [["Source", "Description"]] + [[f"S{k:02d}", d] for k, d in enumerate(desc, 1)]
    if mut == "sources_missing_row":
        rows = rows[:-1]
    table(S[17], rows, 0.5, 2.0, 10.0, 0.33)
    rows = [["Assumption", "Value"]] + [list(x) for x in G["assumptions"]]
    if mut == "assump_wrong":
        rows[2][1] = "1.04"
    table(S[18], rows, 0.5, 2.0, 9.0, 0.33, opt={"style": DEFAULT_STYLE} if mut == "s19_default_style" else None)
    # 20 disclosures
    dz = list(DISCLAIMER)
    if mut == "disclaimer_edit":
        dz[1] = dz[1].replace("nothing in it is investment advice", "it is for reference only")
    box(S[19], 0.5, 2.0, 12.333, 2.0, [L(x, 10, color=GRAY) for x in dz])
    for i, s in enumerate(S, 1):
        if i > 1 and not (mut == "no_notes" and i == 12):
            notes(s, f"Speaker notes for page {i}.")
    if mut == "no_latin":  # drop the Latin typeface from one table run on slide 6
        for sh in S[5].shapes:
            if sh.has_table:
                la = sh._element.find(".//" + qn("a:latin"))
                la.getparent().remove(la)
                break
    prs.save(path)


def answer(task, mut):
    a = dict(task["gold"]["answer"])
    if mut == "answer_tp":
        a["target_price"] += 0.5
    return {"delivered": ["energy_model.xlsx", "research_report.pptx"], **a, "notes": "reference"}


def build(task, folder, mut=None):
    os.makedirs(folder, exist_ok=True)
    build_xlsx(task, os.path.join(folder, "energy_model.xlsx"), mut)
    build_pptx(task, os.path.join(folder, "research_report.pptx"), mut)
    return answer(task, mut)
