"""Reference deck that follows 02_deck_spec.md, plus single-rule mutations to test grade_deck_v2.
Usage: .venv/bin/python scripts/ref_deck_v2.py <task_id> <out.pptx> [mutation]
"""
import json, os, sys

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from deliver_v2_tasks import TITLES, CARD_LABELS, TABLE_HEAD, CHART_CATS

NAVY, GRAY, WHITE, LIGHT = "1F3864", "404040", "FFFFFF", "F2F2F2"
MUTATIONS = {  # mutation -> the one rule it should break
    "calibri_run": "G2_explicit_font", "red_text": ("G3_colors", "S2_commentary"), "size_15": ("G4_font_sizes", "S3_table_style"), "outside_safe": "G5_safe_area",
    "no_notes_s3": "G7_notes", "title_typo": "S1_title_slide", "title_left_0p6": "F1_titles", "footer_high": "F2_footers",
    "pagenum_left": "F3_page_numbers", "card_wide": "S2_card_geometry", "value_not_bold": "S2_card_text",
    "four_paras": "S2_commentary", "notes_no_premium": "S2_notes_premium", "rows_swapped": ("S3_table_structure", "S3_table_values"),
    "pct_2dp": "S3_table_values", "header_gray": "S3_table_style", "bar_chart": "S4_chart_type", "cash_positive": "S4_chart_data",
    "legend_on": "S4_chart_format", "overlap_box": "G6_no_overlap",
}


def para(tf, text, size, bold, color, first, align=None, font="Arial"):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    r = p.add_run()
    r.text = text
    r.font.name, r.font.size, r.font.bold = font, Pt(size), bold
    r.font.color.rgb = RGBColor.from_string(color)
    if align:
        p.alignment = align
    return p


def box(slide, x, y, w, h, lines, align=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.text_frame.word_wrap = True
    for k, (text, size, bold, color, *font) in enumerate(lines):
        para(tb.text_frame, text, size, bold, color, k == 0, align, *(font or ["Arial"]))
    return tb


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def build(task, path, mut=None):
    e = task["deck_expected"]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    L = prs.slide_layouts[6]
    s1, s2, s3, s4 = [prs.slides.add_slide(L) for _ in range(4)]
    box(s1, 0.5, 2.6, 12.333, 1.0, [(e["title"] + (" " if mut == "title_typo" else "x")[:0] + ("s" if mut == "title_typo" else ""), 36, True, NAVY)])
    box(s1, 0.5, 3.7, 12.333, 0.6, [(e["subtitle"], 20, False, GRAY, "Calibri" if mut == "calibri_run" else "Arial")])
    notes(s1, "Title slide for the investment committee.")
    for i, s in [(2, s2), (3, s3), (4, s4)]:
        box(s, 0.6 if (mut == "title_left_0p6" and i == 3) else 0.5, 0.5, 12.2, 0.7, [(TITLES[i - 2], 28, True, NAVY)])
        box(s, 0.5, 6.4 if (mut == "footer_high" and i == 2) else 6.6, 8.0, 0.4, [(e["footer"], 10, False, GRAY)])
        box(s, 11.833 if not (mut == "pagenum_left" and i == 4) else 11.5, 6.6, 1.0, 0.4, [(f"{i} / 4", 10, False, GRAY)], PP_ALIGN.RIGHT)
    # slide 2
    w = 3.0 if mut == "card_wide" else 2.8
    gap = (12.333 - 4 * w) / 3
    for k, (lab, val) in enumerate(zip(CARD_LABELS, e["cards"])):
        x = 0.5 + k * (w + gap)
        r = s2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.5), Inches(w), Inches(1.6))
        r.fill.solid()
        r.fill.fore_color.rgb = RGBColor.from_string(LIGHT)
        r.line.fill.background()
        box(s2, x + 0.1, 1.6, w - 0.2, 1.4, [(lab, 14, False, GRAY), (val, 28, not (mut == "value_not_bold" and k == 1), NAVY)])
    comm = [("The offer values the equity on a fully diluted basis using the treasury stock method.", 16, False, GRAY),
            ("Convertible notes settle principal in cash and only the spread in shares.", 16, False, GRAY),
            ("Enterprise value adds debt, convertible principal and minority interest, less cash.", 16, False,
             "C00000" if mut == "red_text" else GRAY)]
    if mut == "four_paras":
        comm.append(("Warrants are out of the money at the offer price.", 16, False, GRAY))
    box(s2, 0.5, 3.4, 12.333, 2.0, comm)
    notes(s2, "Offer price is the unaffected price plus a premium." if mut == "notes_no_premium"
          else f"The offer reflects a {e['premium_pct']} premium to the unaffected share price.")
    # slide 3
    rows = [TABLE_HEAD] + [list(r) for r in e["table"]]
    if mut == "rows_swapped":
        rows[2], rows[3] = rows[3], rows[2]
    if mut == "pct_2dp":
        rows[1][2] = rows[1][2].replace("%", "0%")
    t = s3.shapes.add_table(7, 3, Inches(0.5), Inches(1.5), Inches(9.0), Inches(3.5)).table
    for ri, row in enumerate(rows):
        for ci, v in enumerate(row):
            c = t.cell(ri, ci)
            c.text_frame.text = ""
            para(c.text_frame, v, 15 if (mut == "size_15" and ri == 2) else 14, ri == 0, WHITE if ri == 0 else NAVY, True)
            if ri == 0:
                c.fill.solid()
                c.fill.fore_color.rgb = RGBColor.from_string("595959" if mut == "header_gray" else NAVY)
    if mut == "overlap_box":
        box(s3, 8.0, 2.0, 3.0, 0.5, [("Draft", 14, False, GRAY)])
    if mut == "outside_safe":
        box(s3, 10.0, 5.2, 3.0, 0.5, [("Preliminary", 14, False, GRAY)])
    if mut != "no_notes_s3":
        notes(s3, "Dilution from options, warrants, RSUs and the convertible notes at the offer price.")
    # slide 4
    cd = CategoryChartData()
    cd.categories = CHART_CATS
    vals = list(e["chart"])
    if mut == "cash_positive":
        vals[4] = -vals[4]
    cd.add_series("$ millions", vals)
    ct = XL_CHART_TYPE.BAR_CLUSTERED if mut == "bar_chart" else XL_CHART_TYPE.COLUMN_CLUSTERED
    ch = s4.shapes.add_chart(ct, Inches(0.5), Inches(1.4), Inches(12.333), Inches(5.0), cd).chart
    ch.has_legend = mut == "legend_on"
    pl = ch.plots[0]
    pl.has_data_labels = True
    pl.data_labels.number_format = "#,##0"
    pl.data_labels.number_format_is_linked = False
    notes(s4, "Bridge from equity value to enterprise value in $ millions.")
    prs.save(path)


if __name__ == "__main__":
    tid, out = sys.argv[1], sys.argv[2]
    mut = sys.argv[3] if len(sys.argv) > 3 else None
    task = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", "deliver_v2_tasks.json")))}[tid]
    build(task, out, mut)
