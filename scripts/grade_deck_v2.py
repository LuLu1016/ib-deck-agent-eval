"""Per-rule compliance grader for the strict deck spec (data/task_files_deliver_v2/*/02_deck_spec.md).
Returns {rule_id: bool} plus a short reason for every failed rule. Rule ids follow the spec's sections.
"""
import os
from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.text import PP_ALIGN
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deliver_v2_tasks import TITLES, CARD_LABELS, TABLE_HEAD, TABLE_ROWS, CHART_CATS

IN = 914400
TOL = 0.02 * IN
NAVY, GRAY, WHITE, LIGHT = "1F3864", "404040", "FFFFFF", "F2F2F2"
SIZES = {36, 28, 20, 16, 14, 10}
SAFE = (0.5 * IN, 0.5 * IN, 12.833 * IN, 7.0 * IN)
RULES = ["G1_size_and_count", "G2_explicit_font", "G3_colors", "G4_font_sizes", "G5_safe_area", "G6_no_overlap", "G7_notes",
         "S1_title_slide", "F1_titles", "F2_footers", "F3_page_numbers", "S2_card_geometry", "S2_card_text", "S2_commentary",
         "S2_notes_premium", "S3_table_structure", "S3_table_values", "S3_table_style", "S4_chart_type", "S4_chart_data",
         "S4_chart_format"]


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def runs_of(sh):
    """All text runs of a shape (text frame or table cells)."""
    out = []
    if sh.has_text_frame:
        for p in sh.text_frame.paragraphs:
            out += [(r, p) for r in p.runs if r.text.strip()]
    if getattr(sh, "has_table", False) and sh.has_table:
        for row in sh.table.rows:
            for c in row.cells:
                for p in c.text_frame.paragraphs:
                    out += [(r, p) for r in p.runs if r.text.strip()]
    return out


def rgb(font):
    try:
        return str(font.color.rgb) if font.color and font.color.type is not None else None
    except AttributeError:
        return None


def fill_rgb(sh):
    try:
        if sh.fill.type == 1:  # solid
            return str(sh.fill.fore_color.rgb)
    except Exception:
        return "?"
    return None


def has_content(sh):
    if getattr(sh, "has_chart", False) and sh.has_chart:
        return True
    if getattr(sh, "has_table", False) and sh.has_table:
        return True
    return sh.has_text_frame and bool(sh.text_frame.text.strip())


def paras(sh):
    return [p for p in sh.text_frame.paragraphs if "".join(r.text for r in p.runs).strip()] if sh.has_text_frame else []


def ptext(p):
    return "".join(r.text for r in p.runs).strip()


def p_style(p):
    """(size, bold, color) if all runs agree, else None."""
    st = {(r.font.size.pt if r.font.size else None, bool(r.font.bold), rgb(r.font)) for r in p.runs if r.text.strip()}
    return st.pop() if len(st) == 1 else None


def inside(a, b):
    return a.left >= b.left - TOL and a.top >= b.top - TOL and a.left + a.width <= b.left + b.width + TOL and a.top + a.height <= b.top + b.height + TOL


def grade_deck_v2(path, task):
    e = task["deck_expected"]
    res = {k: False for k in RULES}
    why = {}
    if not os.path.exists(path):
        return {"rules": res, "why": {"all": "missing file"}, "n_ok": 0, "n_total": len(RULES), "strict": False}
    prs = Presentation(path)
    slides = list(prs.slides)
    if not slides or not any(runs_of(sh) for s in slides for sh in s.shapes):
        return {"rules": res, "why": {"all": "deck has no text"}, "n_ok": 0, "n_total": len(RULES), "strict": False}
    res["G1_size_and_count"] = near(prs.slide_width, 13.333 * IN) and near(prs.slide_height, 7.5 * IN) and len(slides) == 4
    if not res["G1_size_and_count"]:
        why["G1_size_and_count"] = f"{prs.slide_width / IN:.3f}x{prs.slide_height / IN:.3f} in, {len(slides)} slides"

    allruns = [(i, sh, r, p) for i, s in enumerate(slides, 1) for sh in s.shapes for r, p in runs_of(sh)]
    bad = [f"s{i}:{sh.name}:{r.text[:15]!r}" for i, sh, r, p in allruns if r.font.name != "Arial" or r.font.size is None or rgb(r.font) is None]
    res["G2_explicit_font"], why["G2_explicit_font"] = not bad, bad[:4]
    bad = [f"s{i}:{sh.name}:{rgb(r.font)}" for i, sh, r, p in allruns if rgb(r.font) not in (NAVY, GRAY, WHITE)]
    bad += [f"s{i}:{sh.name}:fill {fill_rgb(sh)}" for i, s in enumerate(slides, 1) for sh in s.shapes
            if not (getattr(sh, "has_table", False) and sh.has_table) and not (getattr(sh, "has_chart", False) and sh.has_chart)
            and fill_rgb(sh) not in (None, NAVY, LIGHT)]
    res["G3_colors"], why["G3_colors"] = not bad, bad[:4]
    bad = [f"s{i}:{sh.name}:{r.font.size.pt if r.font.size else None}" for i, sh, r, p in allruns
           if not r.font.size or round(r.font.size.pt, 1) not in SIZES]
    res["G4_font_sizes"], why["G4_font_sizes"] = not bad, bad[:4]
    bad = []
    for i, s in enumerate(slides, 1):
        for sh in s.shapes:
            if sh.left is None:
                continue
            if sh.left < SAFE[0] - TOL or sh.top < SAFE[1] - TOL or sh.left + sh.width > SAFE[2] + TOL or sh.top + sh.height > SAFE[3] + TOL:
                bad.append(f"s{i}:{sh.name}")
    res["G5_safe_area"], why["G5_safe_area"] = not bad, bad[:4]
    bad = []
    for i, s in enumerate(slides, 1):
        cs = [sh for sh in s.shapes if sh.left is not None and has_content(sh)]
        for a in range(len(cs)):
            for b in range(a + 1, len(cs)):
                x, y = cs[a], cs[b]
                ix = min(x.left + x.width, y.left + y.width) - max(x.left, y.left)
                iy = min(x.top + x.height, y.top + y.height) - max(x.top, y.top)
                if ix > TOL and iy > TOL:
                    bad.append(f"s{i}:{x.name}|{y.name}")
    res["G6_no_overlap"], why["G6_no_overlap"] = not bad, bad[:4]
    bad = []
    for i, s in enumerate(slides, 1):
        n = len(s.notes_slide.notes_text_frame.text.split()) if s.has_notes_slide else 0
        if not 1 <= n <= 60:
            bad.append(f"s{i}:{n} words")
    res["G7_notes"], why["G7_notes"] = not bad, bad

    if len(slides) < 4:
        return finish(res, why)
    s1, s2, s3, s4 = slides[:4]
    # slide 1
    texts = [sh for sh in s1.shapes if has_content(sh)]
    ok_t = [sh for sh in texts if sh.text_frame.text.strip() == e["title"] and all(p_style(p) == (36, True, NAVY) for p in paras(sh))]
    ok_s = [sh for sh in texts if sh.text_frame.text.strip() == e["subtitle"] and all(p_style(p) == (20, False, GRAY) for p in paras(sh))]
    res["S1_title_slide"] = len(texts) == 2 and bool(ok_t) and bool(ok_s)
    why["S1_title_slide"] = [sh.text_frame.text[:40] for sh in texts]

    def frame(i, s):
        ts = [sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip() == TITLES[i - 2]]
        t_ok = any(near(sh.left, 0.5 * IN) and near(sh.top, 0.5 * IN) and all(p_style(p) == (28, True, NAVY) for p in paras(sh)) for sh in ts)
        fs = [sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip() == e["footer"]]
        f_ok = any(near(sh.top + sh.height, 7.0 * IN) and all(p_style(p) == (10, False, GRAY) for p in paras(sh)) for sh in fs)
        ns = [sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip() == f"{i} / 4"]
        n_ok = any(near(sh.left + sh.width, 12.833 * IN) and near(sh.top + sh.height, 7.0 * IN)
                   and all(p_style(p) == (10, False, GRAY) and p.alignment == PP_ALIGN.RIGHT for p in paras(sh)) for sh in ns)
        return t_ok, f_ok, n_ok, (len(ts), len(fs), len(ns))

    fr = {i: frame(i, s) for i, s in [(2, s2), (3, s3), (4, s4)]}
    res["F1_titles"] = all(v[0] for v in fr.values())
    res["F2_footers"] = all(v[1] for v in fr.values())
    res["F3_page_numbers"] = all(v[2] for v in fr.values())
    why["F1_titles"] = why["F2_footers"] = why["F3_page_numbers"] = {k: v for k, v in fr.items()}

    # slide 2 cards
    cards = sorted([sh for sh in s2.shapes if fill_rgb(sh) == LIGHT], key=lambda x: x.left)
    geo = len(cards) == 4 and all(near(c.width, 2.8 * IN) and near(c.height, 1.6 * IN) and near(c.top, cards[0].top) for c in cards)
    if geo:
        gaps = [cards[k + 1].left - (cards[k].left + cards[k].width) for k in range(3)]
        geo = near(cards[0].left, 0.5 * IN) and near(cards[3].left + cards[3].width, 12.833 * IN) and max(gaps) - min(gaps) <= TOL
    res["S2_card_geometry"] = geo
    why["S2_card_geometry"] = [(round(c.left / IN, 3), round(c.top / IN, 3), round(c.width / IN, 3), round(c.height / IN, 3)) for c in cards]
    card_ok = len(cards) == 4
    if card_ok:
        for c, lab, val in zip(cards, CARD_LABELS, e["cards"]):
            ps = [p for sh in s2.shapes if sh.has_text_frame and inside(sh, c) for p in paras(sh)]
            got_l = [p for p in ps if ptext(p) == lab and p_style(p) == (14, False, GRAY)]
            got_v = [p for p in ps if ptext(p) == val and p_style(p) == (28, True, NAVY)]
            if not (got_l and got_v):
                card_ok = False
                why.setdefault("S2_card_text", []).append({lab: [(ptext(p), p_style(p)) for p in ps]})
    res["S2_card_text"] = card_ok
    others = [sh for sh in s2.shapes if has_content(sh) and sh.has_text_frame
              and not any(inside(sh, c) for c in cards)
              and sh.text_frame.text.strip() not in (TITLES[0], e["footer"], "2 / 4")]
    com = False
    if len(others) == 1 and cards:
        ps = paras(others[0])
        com = (len(ps) == 3 and all(len(ptext(p).split()) <= 25 and p_style(p) == (16, False, GRAY) for p in ps)
               and others[0].top >= max(c.top + c.height for c in cards) - TOL)
    res["S2_commentary"] = com
    why["S2_commentary"] = [(sh.name, len(paras(sh))) for sh in others]
    notes2 = s2.notes_slide.notes_text_frame.text if s2.has_notes_slide else ""
    res["S2_notes_premium"] = e["premium_pct"] in notes2.replace(" %", "%")

    # slide 3 table
    tabs = [sh for sh in s3.shapes if getattr(sh, "has_table", False) and sh.has_table]
    if len(tabs) == 1:
        t = tabs[0].table
        cells = [[t.cell(r, c).text.strip() for c in range(len(t.columns))] for r in range(len(t.rows))]
        res["S3_table_structure"] = len(t.columns) == 3 and len(t.rows) == 7 and cells[0] == TABLE_HEAD and [r[0] for r in cells[1:]] == TABLE_ROWS
        res["S3_table_values"] = cells[1:] == e["table"]
        why["S3_table_values"] = [r for r, x in zip(cells[1:], e["table"]) if r != x][:3]
        sty = True
        for r in range(len(t.rows)):
            for c in range(len(t.columns)):
                cell = t.cell(r, c)
                for p in cell.text_frame.paragraphs:
                    if not ptext(p):
                        continue
                    stl = p_style(p)
                    if r == 0:
                        sty &= stl == (14, True, WHITE) and fill_rgb(cell) == NAVY
                    else:
                        sty &= stl is not None and stl[0] == 14 and not stl[1] and stl[2] in (NAVY, GRAY)
        res["S3_table_style"] = sty
    else:
        why["S3_table_structure"] = f"{len(tabs)} tables"

    # slide 4 chart
    chs = [sh for sh in s4.shapes if getattr(sh, "has_chart", False) and sh.has_chart]
    pics = [sh for sh in s4.shapes if "PICTURE" in str(sh.shape_type)]
    if len(chs) == 1 and not pics:
        ch = chs[0].chart
        res["S4_chart_type"] = ch.chart_type == XL_CHART_TYPE.COLUMN_CLUSTERED and chs[0].width >= 10 * IN - TOL
        try:
            plot = ch.plots[0]
            cats = [str(c) for c in plot.categories]
            ser = list(plot.series)
            vals = list(ser[0].values) if ser else []
            res["S4_chart_data"] = (cats == CHART_CATS and len(ser) == 1 and ser[0].name == "$ millions"
                                    and len(vals) == 6 and all(abs(a - b) <= 0.5 for a, b in zip(vals, e["chart"])))
            why["S4_chart_data"] = {"cats": cats, "series": [s.name for s in ser], "vals": [round(v, 1) for v in vals]}
            dl = plot.data_labels if plot.has_data_labels else None
            if dl is None and ser and ser[0]._element.find(
                    "{http://schemas.openxmlformats.org/drawingml/2006/chart}dLbls") is not None:
                dl = ser[0].data_labels
            res["S4_chart_format"] = (dl is not None and dl.show_value is not False and dl.number_format == "#,##0"
                                      and not dl.number_format_is_linked and not ch.has_legend)
            why["S4_chart_format"] = {"plot_labels": plot.has_data_labels, "fmt": dl.number_format if dl else None,
                                      "linked": dl.number_format_is_linked if dl else None, "legend": ch.has_legend}
        except Exception as ex:
            why["S4_chart_data"] = f"{type(ex).__name__}: {ex}"
    else:
        why["S4_chart_type"] = f"{len(chs)} charts, {len(pics)} pictures"
    return finish(res, why)


def finish(res, why):
    n = sum(res.values())
    return {"rules": res, "why": {k: v for k, v in why.items() if not res.get(k, True) and v}, "n_ok": n, "n_total": len(res),
            "strict": n == len(res)}
