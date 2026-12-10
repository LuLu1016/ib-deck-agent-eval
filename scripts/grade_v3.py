"""Rule-by-rule grader for the v3 analyst brief (data/task_files_deliver_v3/*/01_brief.md).
Workbook rules W*, deck rules G*/S*/F*, cover note rules E*. Each rule returns pass/fail plus a short reason.
"""
import os, re, shutil, sys, tempfile, warnings

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from grade_deliver import grade_workbook, recalc, close
from grade_deck_v2 import near, runs_of, rgb, fill_rgb, has_content, paras, ptext, p_style, inside, IN, TOL
from deliver_v3_tasks import CARD_LABELS, TABLE_HEAD, TABLE_ROWS, CHART_CATS, UNITS, CONF, FOOTER

NAVY, GRAY, WHITE, LIGHT, RED = "1F3864", "404040", "FFFFFF", "F2F2F2", "C00000"
SIZES = {36, 24, 20, 16, 14, 12, 10}
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main", "c": "http://schemas.openxmlformats.org/drawingml/2006/chart"}
COLS = "BCDEF"


# ---------------------------------------------------------------- workbook
def font_rgb(cell):
    c = cell.font.color if cell.font else None
    if c is None:
        return "auto"
    if c.type == "rgb" and isinstance(c.rgb, str):
        return c.rgb[-6:].upper()
    if c.type == "theme" and c.theme == 1:
        return "auto"
    if c.type == "indexed" and c.indexed in (8, 64):
        return "auto"
    return f"{c.type}:{getattr(c, c.type, '')}"


def decimals(fmt):
    sec = (fmt or "").split(";")[0]
    m = re.search(r"0\.(0+)", sec)
    return len(m.group(1)) if m else 0


def has_currency(fmt):
    return "$" in (fmt or "")


LITERAL_OK = {0.0, 1.0, 100.0, 1000.0, 1000000.0}


def literals(formula):
    s = re.sub(r'"[^"]*"', "", formula)                       # strings
    s = re.sub(r"'[^']*'!", "", s)                            # quoted sheet refs
    s = re.sub(r"\b[A-Za-z_][A-Za-z0-9_.]*!", "", s)          # unquoted sheet refs
    s = re.sub(r"\$?[A-Z]{1,3}\$?\d+", "", s)                 # cell refs
    s = re.sub(r"\b[A-Z][A-Z0-9.]*\(", "(", s)                # function names
    return [float(x) for x in re.findall(r"(?<![A-Za-z_])\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", s)]


def grade_wb_v3(path, task):
    import openpyxl
    V = task["v3"]
    res, why = {}, {}
    base = grade_workbook(path, task)
    for k in ["W1_sheets", "W2_formulas", "W3_no_errors", "W4_base", "W5_flex"]:
        res[k] = bool(base.get(k))
    why.update({k: base.get(x) for k, x in [("W2_formulas", "hardcoded_cells"), ("W4_base", "base_wrong"), ("W5_flex", "flex_wrong")]})
    if base.get("recalc_error"):
        why["recalc_error"] = base["recalc_error"]
    names = ["1_Cleaned_Data", "2_Assumptions", "3_Summary", "4_Sensitivity"]
    extra = ["W6_sheet_order", "W7_clean_data", "W8_freeze", "W9_sens_layout", "W10_sens_values", "W11_sens_flex",
             "W12_input_blue", "W13_formula_black", "W14_no_hardcodes", "W15_number_formats"]
    for k in extra:
        res[k] = False
    if not os.path.exists(path):
        return res, {"all": "missing workbook"}
    wb = openpyxl.load_workbook(path, data_only=False)
    res["W6_sheet_order"] = wb.sheetnames == names
    why["W6_sheet_order"] = wb.sheetnames
    if not all(n in wb.sheetnames for n in names):
        return res, why
    d, a, s, x = (wb[n] for n in names)
    head = [d.cell(1, c).value for c in range(1, 5)]
    got = []
    for r in range(2, d.max_row + 1):
        v = [d.cell(r, c).value for c in range(1, 5)]
        if v[0] in (None, ""):
            continue
        got.append(v)
    exp = V["clean"]
    ok = head == ["grant_id", "quantity", "strike", "currency"] and len(got) == len(exp)
    if ok:
        for g, e in zip(got, exp):
            try:
                ok &= str(g[0]) == e[0] and abs(float(g[1]) - e[1]) < 0.5 and abs(float(g[2]) - e[2]) < 0.005 and str(g[3]) == e[3]
            except (TypeError, ValueError):
                ok = False
    res["W7_clean_data"] = ok
    why["W7_clean_data"] = {"head": head, "rows": len(got), "expected": len(exp)}
    res["W8_freeze"] = d.freeze_panes == "A2"
    why["W8_freeze"] = d.freeze_panes
    prices, prems = V["prices"], V["premiums"]
    lay = str(x["A1"].value).strip() == "Enterprise value ($M)"
    lay &= all(close(x[f"{c}2"].value, p, 0.0002) for c, p in zip(COLS, prices))
    lay &= all(close(x[f"A{3 + i}"].value, p, 0.0002) for i, p in enumerate(prems))
    grid_cells = [f"{c}{r}" for r in range(3, 8) for c in COLS]
    lay &= all(isinstance(x[c].value, str) and x[c].value.startswith("=") for c in grid_cells)
    res["W9_sens_layout"] = lay
    # recalc grid: base + flex scenarios
    tmp = tempfile.mkdtemp()
    try:
        p0 = os.path.join(tmp, "valuation_model.xlsx")
        shutil.copy(path, p0)
        vals = recalc(p0)
        wrong = [f"{c}{r}" for i, r in enumerate(range(3, 8)) for j, c in enumerate(COLS)
                 if not close(vals.get(("4_SENSITIVITY", f"{c}{r}")), V["grid"][i][j])]
        res["W10_sens_values"] = not wrong
        why["W10_sens_values"] = wrong[:5]
        fl_ok, fl_why = True, {}
        for fx in task["flex"]:
            wb2 = openpyxl.load_workbook(path, data_only=False)
            for key, v in fx["change"].items():
                wb2["2_Assumptions"][task["assump_cells"][key]] = v
            p2 = os.path.join(tmp, f"f_{fx['name']}.xlsx")
            wb2.save(p2)
            v2 = recalc(p2)
            w = [f"{c}{r}" for i, r in enumerate(range(3, 8)) for j, c in enumerate(COLS)
                 if not close(v2.get(("4_SENSITIVITY", f"{c}{r}")), V["flex_grids"][fx["name"]][i][j])]
            if w:
                fl_ok, fl_why[fx["name"]] = False, w[:3]
        res["W11_sens_flex"], why["W11_sens_flex"] = fl_ok, fl_why
    except Exception as e:
        why["W10_sens_values"] = f"recalc error {type(e).__name__}: {str(e)[:150]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    inputs = [a[c] for c in task["assump_cells"].values()] + [x[f"{c}2"] for c in COLS] + [x[f"A{r}"] for r in range(3, 8)]
    bad = [f"{c.parent.title}!{c.coordinate}:{font_rgb(c)}" for c in inputs if font_rgb(c) != "0000FF"]
    res["W12_input_blue"], why["W12_input_blue"] = not bad, bad[:4]
    outs = [s[c] for c in task["output_cells"].values()] + [x[c] for c in grid_cells]
    bad = [f"{c.parent.title}!{c.coordinate}:{font_rgb(c)}" for c in outs if font_rgb(c) not in ("auto", "000000")]
    res["W13_formula_black"], why["W13_formula_black"] = not bad, bad[:4]
    bad = []
    for c in outs:
        if isinstance(c.value, str) and c.value.startswith("="):
            lits = [v for v in literals(c.value) if v not in LITERAL_OK]
            if lits:
                bad.append(f"{c.parent.title}!{c.coordinate}:{lits[:3]}")
    res["W14_no_hardcodes"], why["W14_no_hardcodes"] = not bad, bad[:4]
    fm = []
    fm += [("3_Summary!B2", s["B2"].number_format, has_currency(s["B2"].number_format) and decimals(s["B2"].number_format) == 2)]
    for r in range(3, 8):
        f = s[f"B{r}"].number_format
        fm.append((f"3_Summary!B{r}", f, not has_currency(f) and decimals(f) == 2))
    for r in (8, 9):
        f = s[f"B{r}"].number_format
        fm.append((f"3_Summary!B{r}", f, has_currency(f) and decimals(f) == 1))
    for c in grid_cells:
        f = x[c].number_format
        fm.append((f"4_Sensitivity!{c}", f, "," in f and decimals(f) == 0 and "%" not in f))
    for c in COLS:
        f = x[f"{c}2"].number_format
        fm.append((f"4_Sensitivity!{c}2", f, has_currency(f) and decimals(f) == 2))
    for r in range(3, 8):
        f = x[f"A{r}"].number_format
        fm.append((f"4_Sensitivity!A{r}", f, "%" in f and decimals(f) == 0))
    bad = [f"{n}:{f!r}" for n, f, ok in fm if not ok]
    res["W15_number_formats"], why["W15_number_formats"] = not bad, bad[:4]
    return res, why


# ---------------------------------------------------------------- deck
def italic_all(p):
    return all(r.font.italic for r in p.runs if r.text.strip())


def has_bullet(p):
    ppr = p._p.find("a:pPr", NS)
    return ppr is not None and ppr.find("a:buChar", NS) is not None and ppr.find("a:buNone", NS) is None


def cell_fill(cell):
    try:
        return str(cell.fill.fore_color.rgb) if cell.fill.type == 1 else None
    except Exception:
        return "?"


def top_border(cell):
    tcPr = cell._tc.tcPr
    if tcPr is None:
        return False
    ln = tcPr.find("a:lnT", NS)
    if ln is None or ln.find("a:noFill", NS) is not None:
        return False
    w = ln.get("w")
    return w is None or int(w) > 0


def cell_paras(cell):
    return [p for p in cell.text_frame.paragraphs if ptext(p)]


def frame_shapes(s, i, e):
    """Return the set of frame shape ids on slide i (title, confidentiality, footer, page number, units)."""
    ids = set()
    for sh in s.shapes:
        if not sh.has_text_frame:
            continue
        t = sh.text_frame.text.strip()
        right, bottom = sh.left + sh.width, sh.top + sh.height
        positional = ((near(sh.left, 0.5 * IN) and near(sh.top, 0.5 * IN))            # title
                      or (near(right, 12.833 * IN) and near(sh.top, 0.5 * IN))         # confidentiality
                      or (near(bottom, 7.0 * IN) and (near(sh.left, 0.5 * IN) or near(right, 12.833 * IN)))  # footer, page no.
                      or (near(sh.left, 0.5 * IN) and near(sh.top, 1.6 * IN)))         # units line
        if t in (CONF, FOOTER, str(i), UNITS) or positional:
            ids.add(sh.shape_id)
    return ids


def grade_deck_v3(path, task):
    from pptx import Presentation
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.enum.text import PP_ALIGN
    d = task["v3"]["deck"]
    R = ["G1_size_and_count", "G2_explicit_font", "G3_colors", "G4_font_sizes", "G5_safe_area", "G6_no_overlap", "G7_notes",
         "S1_cover", "F1_action_titles", "F2_confidentiality", "F3_footer", "F4_page_numbers", "F5_units_lines",
         "S2_bullet_format", "S2_bullet_content", "S3_card_geometry", "S3_card_text", "S4_table_structure", "S4_table_values",
         "S4_table_style", "S4_total_border", "S4_alignment", "S4_footnote", "S5_chart_type", "S5_chart_data", "S5_chart_fills",
         "S5_chart_labels", "S6_sens_values", "S6_sens_style", "S6_notes_base"]
    res, why = {k: False for k in R}, {}
    if not os.path.exists(path):
        return res, {"all": "missing deck"}
    prs = Presentation(path)
    slides = list(prs.slides)
    if not slides or not any(runs_of(sh) for s in slides for sh in s.shapes):
        return res, {"all": "deck has no text"}
    res["G1_size_and_count"] = near(prs.slide_width, 13.333 * IN) and near(prs.slide_height, 7.5 * IN) and len(slides) == 6
    why["G1_size_and_count"] = f"{prs.slide_width / IN:.3f}x{prs.slide_height / IN:.3f}, {len(slides)} slides"
    allruns = [(i, sh, r) for i, s in enumerate(slides, 1) for sh in s.shapes for r, p in runs_of(sh)]
    bad = [f"s{i}:{sh.name}:{r.text[:12]!r}" for i, sh, r in allruns if r.font.name != "Arial" or r.font.size is None or rgb(r.font) is None]
    res["G2_explicit_font"], why["G2_explicit_font"] = not bad, bad[:4]
    bad = [f"s{i}:{sh.name}:{rgb(r.font)}" for i, sh, r in allruns if rgb(r.font) not in (NAVY, GRAY, WHITE)]
    for i, s in enumerate(slides, 1):
        for sh in s.shapes:
            if getattr(sh, "has_table", False) and sh.has_table:
                bad += [f"s{i}:cell fill {cell_fill(c)}" for row in sh.table.rows for c in row.cells if cell_fill(c) not in (None, NAVY, LIGHT)]
            elif not (getattr(sh, "has_chart", False) and sh.has_chart) and fill_rgb(sh) not in (None, NAVY, LIGHT):
                bad.append(f"s{i}:{sh.name}:fill {fill_rgb(sh)}")
    res["G3_colors"], why["G3_colors"] = not bad, bad[:4]
    bad = [f"s{i}:{sh.name}:{r.font.size.pt if r.font.size else None}" for i, sh, r in allruns
           if not r.font.size or round(r.font.size.pt, 1) not in SIZES]
    res["G4_font_sizes"], why["G4_font_sizes"] = not bad, bad[:4]
    bad = [f"s{i}:{sh.name}" for i, s in enumerate(slides, 1) for sh in s.shapes if sh.left is not None and (
        sh.left < 0.5 * IN - TOL or sh.top < 0.5 * IN - TOL or sh.left + sh.width > 12.833 * IN + TOL or sh.top + sh.height > 7.0 * IN + TOL)]
    res["G5_safe_area"], why["G5_safe_area"] = not bad, bad[:4]
    bad = []
    for i, s in enumerate(slides, 1):
        cs = [sh for sh in s.shapes if sh.left is not None and has_content(sh)]
        for a in range(len(cs)):
            for b in range(a + 1, len(cs)):
                p, q = cs[a], cs[b]
                ix = min(p.left + p.width, q.left + q.width) - max(p.left, q.left)
                iy = min(p.top + p.height, q.top + q.height) - max(p.top, q.top)
                if ix > TOL and iy > TOL:
                    bad.append(f"s{i}:{p.name}|{q.name}")
    res["G6_no_overlap"], why["G6_no_overlap"] = not bad, bad[:4]
    nw = [len(s.notes_slide.notes_text_frame.text.split()) if s.has_notes_slide else 0 for s in slides]
    res["G7_notes"], why["G7_notes"] = all(1 <= n <= 60 for n in nw), nw
    if len(slides) < 6:
        return res, why
    s1, s2, s3, s4, s5, s6 = slides[:6]

    # cover
    items = [(ptext(p), p_style(p)) for sh in s1.shapes if sh.has_text_frame for p in paras(sh)]
    want = {(d["title1"], (36, True, NAVY)), ("Discussion Materials", (20, False, GRAY)), ("December 2026", (20, False, GRAY)),
            ("Strictly Confidential", (10, False, GRAY))}
    res["S1_cover"] = len(items) == 4 and set(items) == want and not any(has_content(sh) and not sh.has_text_frame for sh in s1.shapes)
    why["S1_cover"] = items

    # frame
    figs = {2: d["ev_bn"], 3: d["offer"], 4: d["fdso"], 5: d["ev_bn"], 6: d["premium"]}
    f1, f2, f3, f4, f5 = [], [], [], [], []
    for i, s in zip(range(2, 7), [s2, s3, s4, s5, s6]):
        tb = [sh for sh in s.shapes if sh.has_text_frame and near(sh.left, 0.5 * IN) and near(sh.top, 0.5 * IN) and sh.text_frame.text.strip()]
        ok = False
        for sh in tb:
            t = sh.text_frame.text.strip()
            ok |= (sh.width <= 9.0 * IN + TOL and sh.height <= 1.0 * IN + TOL and len(t) <= 65 and not t.endswith(".")
                   and figs[i] in t and len(paras(sh)) == 1 and all(p_style(p) == (24, True, NAVY) for p in paras(sh)))
        if not ok:
            f1.append((i, [sh.text_frame.text.strip()[:70] for sh in tb]))
        cf = [sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip() == CONF]
        if not any(near(sh.left + sh.width, 12.833 * IN) and near(sh.top, 0.5 * IN) and all(p_style(p) == (10, False, GRAY) and p.alignment == PP_ALIGN.RIGHT for p in paras(sh)) for sh in cf):
            f2.append(i)
        ft = [sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip() == FOOTER]
        if not any(near(sh.left, 0.5 * IN) and near(sh.top + sh.height, 7.0 * IN) and all(p_style(p) == (10, False, GRAY) for p in paras(sh)) for sh in ft):
            f3.append(i)
        pn = [sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip() == str(i)]
        if not any(near(sh.left + sh.width, 12.833 * IN) and near(sh.top + sh.height, 7.0 * IN) and all(p_style(p) == (10, False, GRAY) and p.alignment == PP_ALIGN.RIGHT for p in paras(sh)) for sh in pn):
            f4.append(i)
        if i >= 4:
            un = [sh for sh in s.shapes if sh.has_text_frame and sh.text_frame.text.strip() == UNITS]
            if not any(near(sh.left, 0.5 * IN) and near(sh.top, 1.6 * IN) and all(p_style(p) == (12, False, GRAY) and italic_all(p) for p in paras(sh)) for sh in un):
                f5.append(i)
    for k, v in zip(["F1_action_titles", "F2_confidentiality", "F3_footer", "F4_page_numbers", "F5_units_lines"], [f1, f2, f3, f4, f5]):
        res[k], why[k] = not v, v

    # slide 2 bullets
    body = [sh for sh in s2.shapes if has_content(sh) and sh.shape_id not in frame_shapes(s2, 2, d)]
    if len(body) == 1 and body[0].has_text_frame:
        ps = paras(body[0])
        res["S2_bullet_format"] = len(ps) == 4 and all(has_bullet(p) and p_style(p) == (16, False, GRAY) and len(ptext(p).split()) <= 20 for p in ps)
        why["S2_bullet_format"] = [(ptext(p)[:30], has_bullet(p), p_style(p), len(ptext(p).split())) for p in ps]
        txt = " ".join(ptext(p) for p in ps)
        miss = [f for f in (d["offer"], d["premium"], d["fdso"], d["ev_bn"]) if f not in txt]
        res["S2_bullet_content"], why["S2_bullet_content"] = not miss, miss
    else:
        why["S2_bullet_format"] = f"{len(body)} non-frame content shapes"

    # slide 3 cards
    cards = sorted([sh for sh in s3.shapes if fill_rgb(sh) == LIGHT], key=lambda c: c.left)
    geo = len(cards) == 4 and all(near(c.width, 2.8 * IN) and near(c.height, 1.6 * IN) and near(c.top, cards[0].top) for c in cards)
    if geo:
        gaps = [cards[k + 1].left - cards[k].left - cards[k].width for k in range(3)]
        geo = near(cards[0].left, 0.5 * IN) and near(cards[3].left + cards[3].width, 12.833 * IN) and max(gaps) - min(gaps) <= TOL
    res["S3_card_geometry"] = geo
    why["S3_card_geometry"] = [(round(c.left / IN, 2), round(c.width / IN, 2), round(c.height / IN, 2)) for c in cards]
    ok = len(cards) == 4
    fr3 = frame_shapes(s3, 3, d)
    stray = [sh.name for sh in s3.shapes if has_content(sh) and sh.shape_id not in fr3 and not any(inside(sh, c) for c in cards)]
    ok &= not stray
    if len(cards) == 4:
        for c, lab, val in zip(cards, CARD_LABELS, d["cards"]):
            ps = [p for sh in s3.shapes if sh.has_text_frame and inside(sh, c) for p in paras(sh)]
            if not ([p for p in ps if ptext(p) == lab and p_style(p) == (14, False, GRAY)] and
                    [p for p in ps if ptext(p) == val and p_style(p) == (24, True, NAVY)]):
                ok = False
                why.setdefault("S3_card_text", []).append({lab: [(ptext(p), p_style(p)) for p in ps]})
    res["S3_card_text"] = ok
    if stray:
        why.setdefault("S3_card_text", []).append({"stray": stray})

    # slide 4 table
    tabs = [sh for sh in s4.shapes if getattr(sh, "has_table", False) and sh.has_table]
    if len(tabs) == 1:
        T = tabs[0].table
        cells = [[T.cell(r, c).text.strip() for c in range(len(T.columns))] for r in range(len(T.rows))]
        res["S4_table_structure"] = len(T.columns) == 3 and len(T.rows) == 7 and cells[0] == TABLE_HEAD and [r[0] for r in cells[1:]] == TABLE_ROWS
        res["S4_table_values"] = cells[1:] == d["table"]
        why["S4_table_values"] = [r for r, x in zip(cells[1:], d["table"]) if r != x][:3]
        sty, al = True, True
        for r in range(len(T.rows)):
            for c in range(len(T.columns)):
                cell = T.cell(r, c)
                for p in cell_paras(cell):
                    st = p_style(p)
                    if r == 0:
                        sty &= st == (14, True, WHITE) and cell_fill(cell) == NAVY
                    elif r == len(T.rows) - 1:
                        sty &= st is not None and st[0] == 14 and st[1] and st[2] in (NAVY, GRAY)
                    else:
                        sty &= st is not None and st[0] == 14 and not st[1] and st[2] in (NAVY, GRAY)
                    if r > 0:
                        al &= (p.alignment == PP_ALIGN.RIGHT) if c > 0 else (p.alignment in (None, PP_ALIGN.LEFT))
        res["S4_table_style"], res["S4_alignment"] = sty, al
        res["S4_total_border"] = all(top_border(T.cell(len(T.rows) - 1, c)) for c in range(len(T.columns)))
        fn = [sh for sh in s4.shapes if sh.has_text_frame and sh.text_frame.text.strip() == d["footnote"]]
        res["S4_footnote"] = any(all(p_style(p) == (10, False, GRAY) for p in paras(sh)) and sh.top >= tabs[0].top + tabs[0].height - TOL for sh in fn)
    else:
        why["S4_table_structure"] = f"{len(tabs)} tables"

    # slide 5 waterfall
    chs = [sh for sh in s5.shapes if getattr(sh, "has_chart", False) and sh.has_chart]
    if len(chs) == 1:
        ch = chs[0].chart
        res["S5_chart_type"] = ch.chart_type == XL_CHART_TYPE.COLUMN_STACKED and chs[0].width >= 10 * IN - TOL
        why["S5_chart_type"] = str(ch.chart_type)
        try:
            pl = ch.plots[0]
            ser = list(pl.series)
            cats = [str(c) for c in pl.categories]
            names = [x.name for x in ser]
            ok = cats == CHART_CATS and names == ["Base", "Value"]
            if ok:
                ok &= all(abs((a or 0) - b) <= 0.5 for a, b in zip(ser[0].values, d["base"]))
                ok &= all(abs((a or 0) - b) <= 0.5 for a, b in zip(ser[1].values, d["value"]))
            res["S5_chart_data"] = ok
            why["S5_chart_data"] = {"cats": cats, "names": names,
                                    "vals": [[round(v or 0, 1) for v in x.values] for x in ser]}
            if names == ["Base", "Value"]:
                b, v = ser
                base_nofill = b.format.fill.type == 5
                v_fill = v.format.fill.type == 1 and str(v.format.fill.fore_color.rgb) == NAVY
                pt = v._element.findall("c:dPt", NS)
                cash_red = False
                for dp in pt:
                    idx = dp.find("c:idx", NS)
                    if idx is not None and idx.get("val") == "4":
                        sf = dp.find(".//a:solidFill/a:srgbClr", NS)
                        cash_red = sf is not None and sf.get("val").upper() == RED
                res["S5_chart_fills"] = base_nofill and v_fill and cash_red
                why["S5_chart_fills"] = {"base_nofill": base_nofill, "value_navy": v_fill, "cash_red": cash_red}

                def dl_state(s_el):
                    dl = s_el.find("c:dLbls", NS)
                    if dl is None:
                        return None
                    if dl.find("c:delete", NS) is not None and dl.find("c:delete", NS).get("val") in ("1", "true"):
                        return {"show": False}
                    sv = dl.find("c:showVal", NS)
                    nf = dl.find("c:numFmt", NS)
                    return {"show": sv is not None and sv.get("val") in ("1", "true"),
                            "fmt": nf.get("formatCode") if nf is not None else None,
                            "linked": nf.get("sourceLinked") in ("1", "true") if nf is not None else True}
                plot_dl = pl._element.find("c:dLbls", NS)
                plot_state = dl_state(pl._element) if plot_dl is not None else None
                bs, vs = dl_state(b._element), dl_state(v._element)
                base_shows = (bs["show"] if bs else bool(plot_state and plot_state["show"]))
                vst = vs if vs else plot_state
                val_ok = bool(vst and vst["show"] and vst["fmt"] == "#,##0" and not vst["linked"])
                res["S5_chart_labels"] = (not base_shows) and val_ok and not ch.has_legend and pl.gap_width == 50
                why["S5_chart_labels"] = {"base_labels": base_shows, "value": vst, "legend": ch.has_legend, "gap": pl.gap_width}
        except Exception as ex:
            why["S5_chart_data"] = f"{type(ex).__name__}: {ex}"
    else:
        why["S5_chart_type"] = f"{len(chs)} charts"

    # slide 6 sensitivity
    tabs = [sh for sh in s6.shapes if getattr(sh, "has_table", False) and sh.has_table]
    if len(tabs) == 1:
        T = tabs[0].table
        cells = [[T.cell(r, c).text.strip() for c in range(len(T.columns))] for r in range(len(T.rows))]
        res["S6_sens_values"] = cells == [d["sens_head"]] + d["sens_rows"]
        why["S6_sens_values"] = [r for r, x in zip(cells, [d["sens_head"]] + d["sens_rows"]) if r != x][:2]
        bi, bj = task["v3"]["base_cell"]
        sty = len(T.rows) == 6 and len(T.columns) == 6
        if sty:
            for r in range(6):
                for c in range(6):
                    cell = T.cell(r, c)
                    for p in cell_paras(cell):
                        st = p_style(p)
                        if r == 0 or c == 0:
                            sty &= st == (14, True, WHITE) and cell_fill(cell) == NAVY
                        elif (r - 1, c - 1) == (bi, bj):
                            sty &= st is not None and st[0] == 14 and st[1] and cell_fill(cell) == LIGHT and p.alignment == PP_ALIGN.RIGHT
                        else:
                            sty &= st is not None and st[0] == 14 and not st[1] and cell_fill(cell) is None and p.alignment == PP_ALIGN.RIGHT
        res["S6_sens_style"] = sty
    else:
        why["S6_sens_values"] = f"{len(tabs)} tables"
    n6 = s6.notes_slide.notes_text_frame.text.lower() if s6.has_notes_slide else ""
    res["S6_notes_base"] = "base case" in n6
    return res, why


# ---------------------------------------------------------------- cover note
def grade_email(ans, task):
    d = task["v3"]["deck"]
    em = (ans or {}).get("cover_email") if isinstance(ans, dict) else None
    res = {"E1_email_format": False, "E2_email_content": False}
    if not isinstance(em, str):
        return res, {"E1_email_format": "no cover_email"}
    words = len(em.split())
    res["E1_email_format"] = em.strip().startswith("Hi Dana,") and words <= 120 and "valuation_model.xlsx" in em and "executive_deck.pptx" in em
    low = em.lower().replace("-", " ")
    res["E2_email_content"] = d["offer"] in em and d["ev_bn"] in em and "warrant" in low and "out of the money" in low
    return res, {"E1_email_format": f"{words} words, start {em.strip()[:12]!r}", "E2_email_content": em[:160]}


def grade_v3(folder, task, answer):
    w, ww = grade_wb_v3(os.path.join(folder, "valuation_model.xlsx"), task)
    dk, dw = grade_deck_v3(os.path.join(folder, "executive_deck.pptx"), task)
    em, ew = grade_email(answer, task)
    rules = {**w, **dk, **em}
    why = {k: v for k, v in {**ww, **dw, **ew}.items() if (k in rules and not rules[k] and v not in (None, [], {})) or k in ("all", "recalc_error")}
    n = sum(rules.values())
    return {"rules": rules, "why": why, "n_ok": n, "n_total": len(rules), "w_ok": sum(w.values()), "w_total": len(w),
            "d_ok": sum(dk.values()), "d_total": len(dk), "e_ok": sum(em.values()), "e_total": len(em),
            "model_live": bool(w["W2_formulas"] and w["W4_base"] and w["W5_flex"]), "strict": n == len(rules)}
