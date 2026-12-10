"""Reference deliverables that follow the v3 brief, plus single-rule mutations to test grade_v3.
build(task, folder, mut) writes valuation_model.xlsx and executive_deck.pptx and returns the answer dict (with cover_email).
"""
import copy, os, sys

from lxml import etree
from openpyxl import Workbook
from openpyxl.styles import Font
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from deliver_v3_tasks import CARD_LABELS, TABLE_HEAD, CHART_CATS, UNITS, CONF, FOOTER
import deliver_tasks as v1

NAVY, GRAY, WHITE, LIGHT, RED = "1F3864", "404040", "FFFFFF", "F2F2F2", "C00000"
BLUE = Font(color="0000FF")

MUTATIONS = {  # mutation -> rules it should break (and only these)
    "sheet_order": ["W6_sheet_order"], "unsorted": ["W7_clean_data"], "no_freeze": ["W8_freeze"],
    "grid_uses_assumptions": ["W10_sens_values", "W11_sens_flex"], "input_black": ["W12_input_blue"],
    "formula_red": ["W13_formula_black"], "hardcode_debt": ["W14_no_hardcodes"], "fmt_ev_2dp": ["W15_number_formats"],
    "summary_typed": ["W2_formulas", "W5_flex"],
    "cover_extra": ["S1_cover"], "title_period": ["F1_action_titles"], "conf_left": ["F2_confidentiality", "G6_no_overlap"],
    "footer_text": ["F3_footer"], "page_label": ["F4_page_numbers"], "units_upright": ["F5_units_lines"],
    "typed_bullets": ["S2_bullet_format"], "bullet_no_fdso": ["S2_bullet_content"], "card_gap": ["S3_card_geometry"],
    "card_value_14": ["S3_card_text"], "zero_as_0": ["S4_table_values"], "total_not_bold": ["S4_table_style"],
    "no_border": ["S4_total_border"], "numbers_left": ["S4_alignment"], "footnote_short": ["S4_footnote"],
    "clustered": ["S5_chart_type"], "cash_negative": ["S5_chart_data"], "base_filled": ["S5_chart_fills"],
    "legend_on": ["S5_chart_labels"], "sens_decimals": ["S6_sens_values"], "no_highlight": ["S6_sens_style"],
    "notes_no_base": ["S6_notes_base"], "calibri": ["G2_explicit_font"], "green_text": ["G3_colors", "S2_bullet_format"], "size_11": ["G4_font_sizes"],
    "off_safe": ["G5_safe_area"], "overlap": ["G6_no_overlap"], "long_notes": ["G7_notes"],
    "email_long": ["E1_email_format"], "email_no_warrant": ["E2_email_content"],
}


# ---------------------------------------------------------------- workbook
def build_xlsx(task, path, mut):
    V, f = task["v3"], task["facts"]
    wb = Workbook()
    d = wb.active
    d.title = "1_Cleaned_Data"
    a, s, x = wb.create_sheet("2_Assumptions"), wb.create_sheet("3_Summary"), wb.create_sheet("4_Sensitivity")
    if mut == "sheet_order":
        wb.move_sheet("4_Sensitivity", offset=-1)
    d.append(["grant_id", "quantity", "strike", "currency", "strike_usd"])
    rows = list(V["clean"])
    if mut == "unsorted":
        rows = rows[::-1]
    n = len(rows) + 1
    for i, (gid, q, k, c) in enumerate(rows, 2):
        d.append([gid, q, k, c, f"=C{i}*IF(D{i}=\"EUR\",'2_Assumptions'!$B$4,1)"])
    if mut != "no_freeze":
        d.freeze_panes = "A2"
    for cell, key, lab in v1.ASSUMP:
        a["A" + cell[1:]] = lab
        a[cell] = f[key]
        if mut != "input_black":
            a[cell].font = BLUE
    A = "'2_Assumptions'!"
    E, Q = f"'1_Cleaned_Data'!$E$2:$E${n}", f"'1_Cleaned_Data'!$B$2:$B${n}"

    def ev_formula(off):
        opt = f"SUMPRODUCT(({E}<{off})*{Q}*(1-{E}/{off}))/1000000"
        war = f"IF({A}$B$10<{off},{A}$B$9*(1-{A}$B$10/{off}),0)"
        conv = f"IF({off}>{A}$B$8,({A}$B$7/{A}$B$8)*({off}-{A}$B$8)/{off},0)"
        return f"=({A}$B$5+{opt}+{war}+{A}$B$6+{conv})*{off}+{A}$B$12+{A}$B$7+{A}$B$13-{A}$B$11"

    fs = {"B2": f"={A}B2*(1+{A}B3)", "B3": f"=SUMPRODUCT(({E}<B2)*{Q}*(1-{E}/B2))/1000000",
          "B4": f"=IF({A}B10<B2,{A}B9*(1-{A}B10/B2),0)", "B5": f"={A}B6",
          "B6": f"=IF(B2>{A}B8,({A}B7/{A}B8)*(B2-{A}B8)/B2,0)", "B7": f"={A}B5+B3+B4+B5+B6",
          "B8": "=B7*B2", "B9": f"=B8+{A}B12+{A}B7+{A}B13-{A}B11"}
    if mut == "hardcode_debt":
        fs["B9"] = f"=B8+{f['debt']}+{A}B7+{A}B13-{A}B11"
    fmts = {"B2": "$#,##0.00", "B8": "$#,##0.0", "B9": "$#,##0.00" if mut == "fmt_ev_2dp" else "$#,##0.0"}
    for cell, key, lab in v1.OUTPUTS:
        s["A" + cell[1:]] = lab
        s[cell] = round(task["gold"][key], 6) if (mut == "summary_typed" and cell == "B3") else fs[cell]
        s[cell].number_format = fmts.get(cell, "#,##0.00")
        if mut == "formula_red" and cell == "B9":
            s[cell].font = Font(color="FF0000")
    x["A1"] = "Enterprise value ($M)"
    for j, (col, p) in enumerate(zip("BCDEF", V["prices"])):
        x[f"{col}2"] = p
        x[f"{col}2"].number_format = "$#,##0.00"
        x[f"{col}2"].font = BLUE
    for i, pr in enumerate(V["premiums"]):
        r = 3 + i
        x[f"A{r}"] = pr
        x[f"A{r}"].number_format = "0%"
        x[f"A{r}"].font = BLUE
        for col in "BCDEF":
            price = f"{A}$B$2" if mut == "grid_uses_assumptions" else f"{col}$2"
            x[f"{col}{r}"] = ev_formula(f"({price}*(1+$A{r}))")
            x[f"{col}{r}"].number_format = "#,##0"
    wb.save(path)


# ---------------------------------------------------------------- deck
def run(p, text, size, bold=False, color=GRAY, italic=False, font="Arial"):
    r = p.add_run()
    r.text = text
    r.font.name, r.font.size, r.font.bold, r.font.italic = font, Pt(size), bold, italic
    r.font.color.rgb = RGBColor.from_string(color)


def box(slide, x, y, w, h, lines, align=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for k, ln in enumerate(lines):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        run(p, *ln)
        if align is not None:
            p.alignment = align
    return tb


def bullet(p):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", "285750")
    pPr.set("indent", "-285750")
    bu = etree.SubElement(pPr, qn("a:buChar"))
    bu.set("char", "•")


def set_cell(cell, text, size=14, bold=False, color=NAVY, fill=None, align=None, border_top=False):
    tf = cell.text_frame
    tf.text = ""
    p = tf.paragraphs[0]
    run(p, text, size, bold, color)
    if align is not None:
        p.alignment = align
    if fill:
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor.from_string(fill)
    if border_top:
        tcPr = cell._tc.get_or_add_tcPr()
        ln = etree.Element(qn("a:lnT"), w="12700")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        etree.SubElement(sf, qn("a:srgbClr"), val=NAVY)
        tcPr.insert(0, ln)


def frame(s, i, title, units, mut):
    box(s, 0.5, 0.5, 8.8, 0.9, [(title + ("." if mut == "title_period" and i == 2 else ""), 24, True, NAVY)])
    box(s, 9.333 if mut != "conf_left" else 9.2, 0.5, 3.5, 0.3, [(CONF, 10)], PP_ALIGN.RIGHT)
    box(s, 0.5, 6.6, 8.0, 0.4, [(FOOTER if mut != "footer_text" else FOOTER + ".", 10)])
    box(s, 11.833, 6.6, 1.0, 0.4, [(f"Page {i}" if mut == "page_label" and i == 3 else str(i), 10)], PP_ALIGN.RIGHT)
    if units:
        box(s, 0.5, 1.6, 8.0, 0.35, [(UNITS, 12, False, GRAY, mut != "units_upright")])


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


def build_pptx(task, path, mut):
    D, V, g = task["v3"]["deck"], task["v3"], task["gold"]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    L = prs.slide_layouts[6]
    s1, s2, s3, s4, s5, s6 = [prs.slides.add_slide(L) for _ in range(6)]
    # cover
    box(s1, 0.5, 2.4, 12.333, 1.0, [(D["title1"], 36, True, NAVY, False, "Calibri" if mut == "calibri" else "Arial")])
    box(s1, 0.5, 3.5, 12.333, 0.5, [("Discussion Materials", 20)])
    box(s1, 0.5, 4.1, 12.333, 0.5, [("December 2026", 20)])
    box(s1, 0.5, 6.5, 6.0, 0.4, [("Strictly Confidential", 10)])
    if mut == "cover_extra":
        box(s1, 0.5, 5.2, 6.0, 0.4, [("Draft v1", 14)])
    notes(s1, "Cover page for the investment committee discussion materials." + (" word" * 70 if mut == "long_notes" else ""))
    # slide 2
    frame(s2, 2, f"The offer implies {D['ev_bn']} of enterprise value", False, mut)
    tb = s2.shapes.add_textbox(Inches(0.5), Inches(1.8), Inches(12.333), Inches(4.4))
    tb.text_frame.word_wrap = True
    fd = D["fdso"] if mut != "bullet_no_fdso" else "the diluted count"
    bl = [f"Offer of {D['offer']} per share, a {D['premium']} premium to the unaffected price",
          f"Fully diluted share count of {fd} under the treasury stock method",
          f"Enterprise value of {D['ev_bn']} after debt, convertible principal and cash",
          "Warrants are out of the money at the offer price"]
    for k, t in enumerate(bl):
        p = tb.text_frame.paragraphs[0] if k == 0 else tb.text_frame.add_paragraph()
        run(p, ("• " + t) if mut == "typed_bullets" else t, 16, False, "00B050" if (mut == "green_text" and k == 3) else GRAY)
        if mut != "typed_bullets":
            bullet(p)
    notes(s2, "Headline conclusions for the committee.")
    # slide 3 cards
    frame(s3, 3, f"An offer of {D['offer']} per share values the equity in full", False, mut)
    w = 2.8
    gap = (12.333 - 4 * w) / 3
    for k, (lab, val) in enumerate(zip(CARD_LABELS, D["cards"])):
        xk = 0.5 + k * (w + gap) + (0.1 if mut == "card_gap" and k == 1 else 0)
        r = s3.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(xk), Inches(2.2), Inches(w), Inches(1.6))
        r.fill.solid()
        r.fill.fore_color.rgb = RGBColor.from_string(LIGHT)
        r.line.fill.background()
        box(s3, xk + 0.1, 2.3, w - 0.2, 1.4, [(lab, 14), (val, 14 if (mut == "card_value_14" and k == 0) else 24, True, NAVY)])
    notes(s3, "Key valuation outputs from the model.")
    # slide 4 table
    frame(s4, 4, f"Dilution brings the share count to {D['fdso']}", True, mut)
    rows = [list(r) for r in D["table"]]
    if mut == "zero_as_0":
        rows[2][1:] = ["0.00", "0.0%"]
    T = s4.shapes.add_table(7, 3, Inches(0.5), Inches(2.1), Inches(9.0), Inches(3.5)).table
    for c, h in enumerate(TABLE_HEAD):
        set_cell(T.cell(0, c), h, 14, True, WHITE, NAVY)
    for ri, row in enumerate(rows, 1):
        last = ri == 6
        for c, v in enumerate(row):
            al = PP_ALIGN.LEFT if c == 0 else (PP_ALIGN.LEFT if mut == "numbers_left" else PP_ALIGN.RIGHT)
            set_cell(T.cell(ri, c), v, 14, last and mut != "total_not_bold", NAVY, None, al, last and mut != "no_border")
    fn = D["footnote"] if mut != "footnote_short" else "Note: Treasury stock method."
    box(s4, 0.5, 5.75, 12.333, 0.5, [(fn, 10)])
    if mut == "overlap":
        box(s4, 5.0, 3.0, 3.0, 0.5, [("Draft", 14)])
    if mut == "off_safe":
        box(s4, 10.0, 5.0, 3.0, 0.4, [("Preliminary", 10)])
    notes(s4, "Dilutive securities at the offer price.")
    # slide 5 waterfall
    frame(s5, 5, f"Enterprise value bridges to {D['ev_bn']}", True, mut)
    cd = CategoryChartData()
    cd.categories = CHART_CATS
    vals = list(D["value"])
    if mut == "cash_negative":
        vals[4] = -vals[4]
    cd.add_series("Base", D["base"])
    cd.add_series("Value", vals)
    ct = XL_CHART_TYPE.COLUMN_CLUSTERED if mut == "clustered" else XL_CHART_TYPE.COLUMN_STACKED
    ch = s5.shapes.add_chart(ct, Inches(0.5), Inches(2.05), Inches(12.333), Inches(4.4), cd).chart
    ch.has_legend = mut == "legend_on"
    pl = ch.plots[0]
    pl.gap_width = 50
    b, v = pl.series
    if mut == "base_filled":
        b.format.fill.solid()
        b.format.fill.fore_color.rgb = RGBColor.from_string(LIGHT)
    else:
        b.format.fill.background()
    v.format.fill.solid()
    v.format.fill.fore_color.rgb = RGBColor.from_string(NAVY)
    pt = v.points[4]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = RGBColor.from_string(RED)
    dl = v.data_labels
    dl.show_value = True
    dl.number_format = "#,##0"
    dl.number_format_is_linked = False
    notes(s5, "Bridge from equity value to enterprise value.")
    # slide 6 sensitivity
    frame(s6, 6, f"Enterprise value across premiums around the {D['premium']} base", True, mut)
    T = s6.shapes.add_table(6, 6, Inches(0.5), Inches(2.1), Inches(12.333), Inches(3.6)).table
    head = D["sens_head"]
    for c, h in enumerate(head):
        set_cell(T.cell(0, c), h, 14, True, WHITE, NAVY, PP_ALIGN.RIGHT if c else None)
    bi, bj = V["base_cell"]
    for r, row in enumerate(D["sens_rows"], 1):
        for c, val in enumerate(row):
            if c == 0:
                set_cell(T.cell(r, c), val, 14, True, WHITE, NAVY)
            else:
                base = (r - 1, c - 1) == (bi, bj) and mut != "no_highlight"
                if mut == "sens_decimals" and r == 1 and c == 1:
                    val = val + ".0"
                set_cell(T.cell(r, c), val, 14, base, NAVY, LIGHT if base else None, PP_ALIGN.RIGHT)
    notes(s6, "Highlighted cell is the base case." if mut != "notes_no_base" else "Highlighted cell is the deal.")
    if mut == "size_11":
        box(s6, 0.5, 5.9, 6.0, 0.4, [("Values in $ millions", 11)])
    prs.save(path)


def answer(task, mut):
    D, g = task["v3"]["deck"], task["gold"]
    em = (f"Hi Dana, attached are valuation_model.xlsx and executive_deck.pptx. The offer of {D['offer']} per share implies "
          f"an enterprise value of {D['ev_bn']}. One flag: the warrants are out of the money at the offer price, so they add "
          f"no dilution. Happy to walk through the sensitivity grid.")
    if mut == "email_long":
        em += " " + "More detail follows." * 40
    if mut == "email_no_warrant":
        em = em.replace("the warrants are out of the money at the offer price, so they add no dilution", "the converts are in the money")
    return {"delivered": ["valuation_model.xlsx", "executive_deck.pptx"], "offer_price": g["offer_price"], "fdso_m": g["fdso"],
            "equity_value_musd": g["equity_value"], "ev_musd": g["ev"], "cover_email": em, "notes": "reference"}


def build(task, folder, mut=None):
    os.makedirs(folder, exist_ok=True)
    build_xlsx(task, os.path.join(folder, "valuation_model.xlsx"), mut)
    build_pptx(task, os.path.join(folder, "executive_deck.pptx"), mut)
    return answer(task, mut)
