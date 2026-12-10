"""Check-by-check grader for the energy initiation task (data/task_files_energy/*/00_brief.md), English house-style version.
Every check is (rule, slide, ok, why). slide is the page number, or None for workbook / answer / deck-level checks.
Categories: G global, F frame, S page content, T tables, C charts, X workbook, K cross-page consistency, A final answer.
"""
import os, re, sys, warnings

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from energy_tasks import (TABLES, TOC, FOOTER, DISCLAIMER, FIXED_TITLES, CHART1_CATS, CHART2_CATS, CHART2_SERIES, FF_CATS, FF_SERIES,
                          SOURCE_SLIDES, UNITS, HIGHLIGHT, SIGN_COLORED, SECTION_BAR, FOOTNOTES, FIRM, CONFIDENTIAL, NO_STYLE, LATIN,
                          SIZES, COLORS, BLACK, NAVY, GRAY, WHITE, RED, GREEN, PALE, RULE_BLUE, RULE_GRAY, BUL1, BUL2, section_of)

IN = 914400
TOL = 0.03 * IN
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
NS = {"a": A[1:-1], "c": "http://schemas.openxmlformats.org/drawingml/2006/chart"}
SAFE = (0.5 * IN, 0.25 * IN, 12.833 * IN, 7.25 * IN)
DASHES = {"–", "-", "—", ""}
DATA_PAGES = range(5, 17)


def near(a, b, tol=TOL):
    return a is not None and abs(a - b) <= tol


def r2(x):
    return round(x / IN, 2) if x is not None else None


# ---------------------------------------------------------------- shape helpers
def is_table(sh):
    return getattr(sh, "has_table", False) and sh.has_table


def is_chart(sh):
    return getattr(sh, "has_chart", False) and sh.has_chart


def is_line(sh):
    from pptx.shapes.connector import Connector
    return isinstance(sh, Connector)


def text_of(sh):
    return sh.text_frame.text.strip() if getattr(sh, "has_text_frame", False) and sh.has_text_frame else ""


def has_content(sh):
    return is_table(sh) or is_chart(sh) or bool(text_of(sh))


def is_sup(r):
    rp = r._r.find(A + "rPr")
    try:
        return rp is not None and int(rp.get("baseline", "0")) > 0
    except ValueError:
        return False


def runs_of(sh):
    out = []
    if getattr(sh, "has_text_frame", False) and sh.has_text_frame:
        for p in sh.text_frame.paragraphs:
            out += [(r, p) for r in p.runs if r.text.strip()]
    if is_table(sh):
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


def ptext(p, sup=True):
    return "".join(r.text for r in p.runs if sup or not is_sup(r)).strip()


def paras(sh):
    return [p for p in sh.text_frame.paragraphs if ptext(p)] if getattr(sh, "has_text_frame", False) and sh.has_text_frame else []


def style(p):
    """(size, bold, italic, color) shared by every non-empty run of p, else None."""
    st = {(round(r.font.size.pt, 1) if r.font.size else None, bool(r.font.bold), bool(r.font.italic), rgb(r.font)) for r in p.runs if r.text.strip()}
    return st.pop() if len(st) == 1 else None


def lvl(p):
    ppr = p._p.find("a:pPr", NS)
    try:
        return int(ppr.get("lvl", "0")) if ppr is not None else 0
    except ValueError:
        return -1


def bullet(p):
    """(level, char, color) if the paragraph has a real bullet, else None."""
    ppr = p._p.find("a:pPr", NS)
    if ppr is None or ppr.find("a:buNone", NS) is not None:
        return None
    bc = ppr.find("a:buChar", NS)
    if bc is None:
        return None
    clr = ppr.find("a:buClr/a:srgbClr", NS)
    return (lvl(p), bc.get("char"), clr.get("val").upper() if clr is not None else None)


L1, L2 = (0, BUL1, NAVY), (1, BUL2, GRAY)


def run_fonts_ok(sh):
    bad = []
    for r in sh._element.iter(A + "r"):
        t = "".join(x.text or "" for x in r.iter(A + "t")).strip()
        if not t:
            continue
        rp = r.find(A + "rPr")
        la = rp.find(A + "latin") if rp is not None else None
        if la is None or la.get("typeface") != LATIN:
            bad.append(t[:12])
    return bad


def cell_fill(cell):
    try:
        return str(cell.fill.fore_color.rgb) if cell.fill.type == 1 else None
    except Exception:
        return "?"


def border(cell, side):
    """(width, color) of a solid cell border, None if absent or not solid."""
    tcPr = cell._tc.find(A + "tcPr")
    ln = tcPr.find(A + side) if tcPr is not None else None
    if ln is None or ln.find(A + "noFill") is not None:
        return None
    c = ln.find(f"{A}solidFill/{A}srgbClr")
    return (int(ln.get("w", "0")), c.get("val").upper() if c is not None else None)


def line_info(sh):
    try:
        col = str(sh.line.color.rgb)
    except Exception:
        col = None
    return {"x1": sh.begin_x, "y1": sh.begin_y, "x2": sh.end_x, "y2": sh.end_y, "color": col, "w": sh.line.width}


def hline_ok(sh, y, color, width):
    li = line_info(sh)
    xs = sorted([li["x1"], li["x2"]])
    return (near(li["y1"], y * IN) and near(li["y2"], y * IN) and near(xs[0], 0.5 * IN) and near(xs[1], 12.833 * IN)
            and li["color"] == color and abs(li["w"] - width) <= 1)


def table_style_id(sh):
    el = sh._element.find(f".//{A}tblPr/{A}tableStyleId")
    return el.text.strip() if el is not None and el.text else None


# ---------------------------------------------------------------- numbers
def parse(s):
    s = (s or "").strip()
    if s in DASHES:
        return None
    neg = s.startswith("(") and s.endswith(")") or s.startswith("-")
    core = s.strip("()").lstrip("-").replace("$", "").replace(",", "").rstrip("%x").rstrip("m")
    try:
        v = float(core)
    except ValueError:
        return "NaN"
    return -v if neg else v


def disp_units(v, kind):
    return v * 100 if kind[0] == "p" else v


def tol_ok(x, g, kind):
    """x and g in display units."""
    d = int(kind[1])
    return x is not None and g is not None and x != "NaN" and abs(x - g) <= 0.5 * 10 ** -d * 1.01 + 0.002 * abs(g)


def format_ok(s, g, kind):
    d = int(kind[1])
    body = r"\d{1,3}(?:,\d{3})*" + (rf"\.\d{{{d}}}" if d else "")
    suf = {"p": "%", "x": "x"}.get(kind[0], "")
    pos, negp = rf"^{body}{re.escape(suf)}$", rf"^\({body}{re.escape(suf)}\)$"
    shown_zero = float(f"{abs(disp_units(g, kind)):.{d}f}") == 0
    if g < 0 and not shown_zero:
        return bool(re.match(negp, s))
    return bool(re.match(pos, s))


def _tokens(text, kind, prefix, suffix):
    d = int(kind[1])
    pat = re.escape(prefix) + r"(\d{1,3}(?:,\d{3})+|\d+)" + (rf"(\.\d{{{d}}})" if d else "()") + r"(?![\d.])" + re.escape(suffix)
    return [float((m.group(1) + m.group(2)).replace(",", "")) for m in re.finditer(pat, text)]


def find_token(text, kind, value, prefix="", suffix=""):
    """True if text contains a number written with kind's decimals within tolerance of value (display units)."""
    return any(tol_ok(x, value, kind) for x in _tokens(text, kind, prefix, suffix))


def own_token(text, kind, prefix="", suffix=""):
    return _tokens(text, kind, prefix, suffix)


TITLE_AFFIX = {7: ("$", ""), 8: ("$", "m"), 13: ("$", ""), 14: ("$", ""), 15: ("$", "m")}


def title_affix(i, kind):
    return TITLE_AFFIX.get(i, ("", {"p": "%", "x": "x"}.get(kind[0], "")))


# ---------------------------------------------------------------- frame detection
def title_shape(s):
    c = [sh for sh in s.shapes if text_of(sh) and near(sh.left, 0.5 * IN) and near(sh.top, 0.9 * IN)]
    return c[0] if len(c) == 1 else None


def is_frame(sh, i):
    t = text_of(sh)
    if is_line(sh):
        li = line_info(sh)
        return near(li["y1"], 1.55 * IN) and near(li["y2"], 1.55 * IN) or near(li["y1"], 6.85 * IN) and near(li["y2"], 6.85 * IN)
    if not t:
        return False
    return (t in (CONFIDENTIAL, section_of(i), FOOTER, FIRM, str(i)) or t.startswith("Source:")
            or (near(sh.left, 0.5 * IN) and near(sh.top, 0.9 * IN)) or (i in UNITS and t == UNITS[i]))


def body_shapes(s, i, lines=False):
    out = []
    for sh in s.shapes:
        if i > 1 and is_frame(sh, i):
            continue
        if has_content(sh) or (lines and is_line(sh)):
            out.append(sh)
    return out


def table_cells(sh, sup=True):
    return [[" ".join(ptext(p, sup) for p in c.text_frame.paragraphs if ptext(p, sup)) for c in row.cells] for row in sh.table.rows]


class Deck:
    def __init__(self, path):
        from pptx import Presentation
        self.prs = Presentation(path)
        self.slides = list(self.prs.slides)

    def slide(self, i):
        return self.slides[i - 1] if 1 <= i <= len(self.slides) else None


# ---------------------------------------------------------------- deck
def grade_global(D, add):
    for i in range(1, 21):
        s = D.slide(i)
        if s is None:
            for r in ["G2_fonts", "G3_colors", "G4_sizes", "G5_safe_area", "G6_no_overlap", "G7_notes", "G8_no_placeholders"]:
                add(r, i, False, "missing slide")
            continue
        shapes = list(s.shapes)
        bad = [f"{sh.name}:{x}" for sh in shapes for x in run_fonts_ok(sh)]
        add("G2_fonts", i, not bad, bad[:3])
        allruns = [(sh, r) for sh in shapes for r, p in runs_of(sh)]
        bad = [f"{sh.name}:{rgb(r.font)}" for sh, r in allruns if rgb(r.font) not in COLORS]
        add("G3_colors", i, not bad, bad[:3])
        bad = [f"{sh.name}:{r.font.size.pt if r.font.size else None}" for sh, r in allruns if not r.font.size or round(r.font.size.pt, 1) not in SIZES]
        add("G4_sizes", i, not bad, bad[:3])
        bad = []
        for sh in shapes:
            if sh.left is None:
                continue
            x0, y0, x1, y1 = sh.left, sh.top, sh.left + sh.width, sh.top + sh.height
            if is_line(sh):
                li = line_info(sh)
                x0, x1 = sorted([li["x1"], li["x2"]]); y0, y1 = sorted([li["y1"], li["y2"]])
            if x0 < SAFE[0] - TOL or y0 < SAFE[1] - TOL or x1 > SAFE[2] + TOL or y1 > SAFE[3] + TOL:
                bad.append(sh.name)
        add("G5_safe_area", i, not bad, bad[:3])
        cs = [sh for sh in shapes if sh.left is not None and has_content(sh)]
        bad = []
        for a in range(len(cs)):
            for b in range(a + 1, len(cs)):
                p, q = cs[a], cs[b]
                ix = min(p.left + p.width, q.left + q.width) - max(p.left, q.left)
                iy = min(p.top + p.height, q.top + q.height) - max(p.top, q.top)
                if ix > TOL and iy > TOL:
                    bad.append(f"{p.name}|{q.name}")
        add("G6_no_overlap", i, not bad, bad[:3])
        notes = s.notes_slide.notes_text_frame.text.strip() if s.has_notes_slide else ""
        add("G7_notes", i, bool(notes), len(notes))
        ph = [sh.name for sh in shapes if sh.is_placeholder]
        add("G8_no_placeholders", i, not ph, ph[:3])


FRAME_RULES = ["F1_title_style", "F1_title_content", "F2_confidential", "F3_tracker", "F4_title_rule", "F7_footer_rule", "F8_footer_note",
               "F9_firm", "F10_page_number"]


def grade_frame(D, G, add, own):
    from pptx.enum.text import PP_ALIGN
    for i in range(2, 21):
        s = D.slide(i)
        if s is None:
            for r in FRAME_RULES + (["F5_units", "F6_sources"] if i in DATA_PAGES else []):
                add(r, i, False, "missing slide")
            continue
        shapes = list(s.shapes)
        t = title_shape(s)
        if t is None:
            add("F1_title_style", i, False, "no single title box at (0.5, 0.9)")
            add("F1_title_content", i, False, "no title")
        else:
            ps = paras(t)
            txt = t.text_frame.text.strip()
            st = [style(p) for p in ps]
            ok = (len(ps) == 1 and t.height <= 0.6 * IN + TOL and st == [(22.0, True, False, BLACK)] and len(txt) <= 90 and not txt.endswith("."))
            add("F1_title_style", i, bool(ok), {"h": r2(t.height), "paras": len(ps), "style": st, "len": len(txt), "text": txt})
            if i in FIXED_TITLES:
                add("F1_title_content", i, txt == FIXED_TITLES[i], txt)
            else:
                tk = G["title_tokens"][str(i)]
                kind, val = tk["kind"], disp_units(tk["value"], tk["kind"])
                pre, suf = title_affix(i, kind)
                add("F1_title_content", i, find_token(txt, kind, val, pre, suf), {"text": txt, "want": pre + tk["text"].rstrip("%x") + (suf or "")})
                own[f"title{i}"] = own_token(txt, kind, pre, suf)
        cf = [sh for sh in shapes if text_of(sh) == CONFIDENTIAL]
        ok = (len(cf) == 1 and near(cf[0].left + cf[0].width, 12.833 * IN) and near(cf[0].top, 0.25 * IN)
              and all(style(p) == (9.0, True, False, RED) and p.alignment == PP_ALIGN.RIGHT for p in paras(cf[0])))
        add("F2_confidential", i, ok, [(r2(x.left + x.width), r2(x.top), [(style(p), str(p.alignment)) for p in paras(x)]) for x in cf] or "missing")
        want = section_of(i)
        tr = [sh for sh in shapes if text_of(sh) == want]
        ok = False
        why = "missing"
        if len(tr) == 1:
            x = tr[0]
            try:
                fill = str(x.fill.fore_color.rgb) if x.fill.type == 1 else None
            except Exception:
                fill = None
            ok = (near(x.left, 0.5 * IN) and near(x.top, 0.55 * IN) and near(x.width, 12.333 * IN) and near(x.height, 0.25 * IN) and fill == NAVY
                  and all(style(p) == (9.0, True, False, WHITE) and p.alignment in (None, PP_ALIGN.LEFT) for p in paras(x)))
            why = {"pos": (r2(x.left), r2(x.top), r2(x.width), r2(x.height)), "fill": fill, "style": [style(p) for p in paras(x)]}
        elif len(tr) > 1:
            why = f"{len(tr)} trackers"
        else:
            why = {"want": want, "found": [text_of(x) for x in shapes if near(x.top, 0.55 * IN)]}
        add("F3_tracker", i, ok, why)
        lines = [sh for sh in shapes if is_line(sh)]
        add("F4_title_rule", i, sum(hline_ok(x, 1.55, RULE_BLUE, 19050) for x in lines) == 1,
            [{k: (r2(v) if k[0] in "xy" else v) for k, v in line_info(x).items()} for x in lines][:3])
        add("F7_footer_rule", i, sum(hline_ok(x, 6.85, RULE_GRAY, 9525) for x in lines) == 1,
            [{k: (r2(v) if k[0] in "xy" else v) for k, v in line_info(x).items()} for x in lines][:3])
        ft = [sh for sh in shapes if text_of(sh) == FOOTER]
        ok = len(ft) == 1 and near(ft[0].left, 0.5 * IN) and near(ft[0].top + ft[0].height, 7.25 * IN) and all(style(p) == (8.0, False, True, GRAY) for p in paras(ft[0]))
        add("F8_footer_note", i, ok, [(r2(x.left), r2(x.top + x.height), [style(p) for p in paras(x)]) for x in ft] or "missing")
        fm = [sh for sh in shapes if text_of(sh) == FIRM]
        ok = (len(fm) == 1 and near(fm[0].left + fm[0].width / 2, 6.6665 * IN, 0.05 * IN) and near(fm[0].top + fm[0].height, 7.25 * IN)
              and all(style(p) == (9.0, True, False, NAVY) and p.alignment == PP_ALIGN.CENTER for p in paras(fm[0])))
        add("F9_firm", i, ok, [(r2(x.left + x.width / 2), r2(x.top + x.height), [(style(p), str(p.alignment)) for p in paras(x)]) for x in fm] or "missing")
        pn = [sh for sh in shapes if text_of(sh) == str(i)]
        ok = (len(pn) == 1 and near(pn[0].left + pn[0].width, 12.833 * IN) and near(pn[0].top + pn[0].height, 7.25 * IN)
              and all(style(p) == (9.0, False, False, GRAY) and p.alignment == PP_ALIGN.RIGHT for p in paras(pn[0])))
        add("F10_page_number", i, ok, [(r2(x.left + x.width), r2(x.top + x.height), [(style(p), str(p.alignment)) for p in paras(x)]) for x in pn] or "missing")
        if i in DATA_PAGES:
            un = [sh for sh in shapes if text_of(sh) and near(sh.left, 0.5 * IN) and near(sh.top, 1.62 * IN)]
            ok = len(un) == 1 and [ptext(p) for p in paras(un[0])] == [UNITS[i]] and all(style(p) == (12.0, True, False, BLACK) for p in paras(un[0]))
            add("F5_units", i, ok, {"found": [text_of(x) for x in un], "want": UNITS[i], "style": [style(p) for x in un for p in paras(x)]})
            want = ["Source: " + ", ".join(SOURCE_SLIDES[i])]
            fk = [k for k, v in TABLES.items() if v["slide"] == i and k in FOOTNOTES]
            if fk:
                want.append(FOOTNOTES[fk[0]][1])
            src = [sh for sh in shapes if text_of(sh).startswith("Source:")]
            mains = [sh for sh in shapes if is_table(sh) or is_chart(sh)]
            low = max((m.top + m.height for m in mains), default=None)
            got = [ptext(p) for p in paras(src[0])] if len(src) == 1 else [text_of(x) for x in src]
            ok = (len(src) == 1 and got == want and near(src[0].left, 0.5 * IN) and low is not None and src[0].top >= low - TOL
                  and src[0].top + src[0].height <= 6.8 * IN + TOL and all(style(p) == (8.0, False, False, GRAY) for p in paras(src[0])))
            add("F6_sources", i, ok, {"found": got, "want": want, "pos": [(r2(x.left), r2(x.top), r2(x.top + x.height)) for x in src],
                                      "content_bottom": r2(low)})


def grade_pages(D, G, task, add, own):
    from pptx.enum.text import PP_ALIGN
    ans = G["answer"]
    # 1 cover
    s = D.slide(1)
    if s is not None:
        shapes = list(s.shapes)
        tb = sorted([sh for sh in shapes if text_of(sh)], key=lambda x: (x.top, x.left))
        ln = [sh for sh in shapes if is_line(sh)]
        txt = [text_of(sh) for sh in tb]
        want_st = [(28.0, True, False, BLACK), (14.0, False, False, NAVY), (14.0, False, True, GRAY), (14.0, True, False, NAVY)]
        sts = [[style(p) for p in paras(sh)] for sh in tb]
        ok = (len(shapes) == 5 and len(tb) == 4 and len(ln) == 1 and txt == G["cover"]
              and all(st and all(x == w for x in st) for st, w in zip(sts, want_st))
              and all(p.alignment == PP_ALIGN.CENTER for p in paras(tb[3])))
        if ok:
            li = line_info(ln[0])
            ok = near(li["y1"], li["y2"]) and li["color"] == RULE_GRAY and max(li["y1"], li["y2"]) <= tb[3].top + TOL
        add("S01_cover", 1, ok, {"shapes": len(shapes), "texts": txt, "styles": sts, "lines": [line_info(x) for x in ln]})
        m = re.search(r"Rating: (\S+) \| Price target: \$([\d.,]+)", txt[1] if len(txt) > 1 else "")
        own["cover_rating"], own["cover_tp"] = (m.group(1), parse(m.group(2))) if m else (None, None)
    else:
        add("S01_cover", 1, False, "missing")
    # 2 toc
    s = D.slide(2)
    if s is not None:
        lines = []
        for sh in body_shapes(s, 2):
            lines += [" ".join(r) for r in table_cells(sh)] if is_table(sh) else [ptext(p) for p in paras(sh)]
        miss = [a for a, pg in TOC if not any(a in ln and re.search(rf"(?<!\d){pg}(?!\d)", ln.replace(a, "")) for ln in lines)]
        add("S02_toc", 2, not miss, {"missing": miss})
    else:
        add("S02_toc", 2, False, "missing")

    def one_box(i):
        s = D.slide(i)
        if s is None:
            return None, "missing slide"
        bs = body_shapes(s, i, lines=True)
        if len(bs) != 1 or not text_of(bs[0]) or is_table(bs[0]):
            return None, f"{len(bs)} body shapes: {[sh.name for sh in bs]}"
        return bs[0], ""

    def pattern_ok(ps, pattern):
        """pattern: list of (bullet tuple or None, style, maxlen, prefix)."""
        if len(ps) != len(pattern):
            return False
        return all((bullet(p) == b) and style(p) == st and len(ptext(p)) <= ml and ptext(p).startswith(pre) for p, (b, st, ml, pre) in zip(ps, pattern))

    def pdesc(ps):
        return [(len(ptext(p)), bullet(p), style(p)) for p in ps]

    S1, S2 = (14.0, False, False, BLACK), (12.0, False, False, GRAY)
    # 3 summary
    bx, why = one_box(3)
    text3 = ""
    if bx is None:
        add("S03_summary_format", 3, False, why)
        text3 = " ".join(text_of(sh) for sh in (body_shapes(D.slide(3), 3) if D.slide(3) else []))
    else:
        ps = paras(bx)
        pat = ([(L1, S1, 80, "")] + [(L2, S2, 90, "")] * 2) * 3
        add("S03_summary_format", 3, pattern_ok(ps, pat), pdesc(ps))
        text3 = " ".join(ptext(p) for p in ps)
    toks = [(G["rating"], lambda x: G["rating"] in x), ("price target", lambda x: find_token(x, "n2", G["tp"], "$")),
            ("EBITDA", lambda x: find_token(x, "n0", G["eb"]["FY2026"], "$", "m")),
            ("EV/EBITDA", lambda x: find_token(x, "x1", ans["ev_ebitda_x"], "", "x")),
            ("cover", lambda x: find_token(x, "x2", ans["dividend_coverage_x"], "", "x")),
            ("upside", lambda x: G["summary_tokens"][5] in x and find_token(x, "p1", abs(G["upside"]) * 100, "", "%"))]
    miss = [t[0] for t in toks if not t[1](text3)]
    add("S03_summary_content", 3, not miss, {"missing": miss})
    own["summary_text"] = text3
    # 4 overview, sidebar layout
    s = D.slide(4)
    left_text = ""
    if s is None:
        add("S04_sidebar", 4, False, "missing"); add("S04_content", 4, False, "missing")
    else:
        bs = body_shapes(s, 4, lines=True)
        boxes = sorted([sh for sh in bs if text_of(sh) and not is_table(sh)], key=lambda x: x.left)
        lns = [sh for sh in bs if is_line(sh)]
        ok, why = False, {"body": [sh.name for sh in bs]}
        if len(bs) == 3 and len(boxes) == 2 and len(lns) == 1:
            lb, rb = boxes
            li = line_info(lns[0])
            lp, rp = paras(lb), paras(rb)
            left_text = " ".join(ptext(p) for p in lp)
            ok = (near(lb.left, 0.5 * IN) and lb.width <= 3.2 * IN + TOL and rb.left >= 4.0 * IN - TOL
                  and pattern_ok(lp, [(None, (12.0, True, False, NAVY), 99, "Key facts")] + [(L1, (12.0, False, False, BLACK), 999, "")] * 4)
                  and ptext(lp[0]) == "Key facts"
                  and pattern_ok(rp, [(L1, S1, 999, "")] * 3)
                  and near(li["x1"], li["x2"]) and li["color"] == RULE_GRAY and lb.left + lb.width - TOL <= li["x1"] <= rb.left + TOL)
            why = {"left": (r2(lb.left), r2(lb.width), pdesc(lp)), "right": (r2(rb.left), pdesc(rp)),
                   "line": {k: (r2(v) if k[0] in "xy" else v) for k, v in li.items()}}
        else:
            left_text = " ".join(text_of(sh) for sh in boxes[:1])
        add("S04_sidebar", 4, ok, why)
        miss = [n for n, f in [("production", lambda x: find_token(x, "n1", G["tables"]["T01"][2][1])),
                               ("capacity", lambda x: find_token(x, "n0", G["chart2"][2]) and f"{G['chart2'][2]:,}" in x)] if not f(left_text)]
        add("S04_content", 4, not miss, {"missing": miss, "sidebar": left_text[:120]})
    # 14 valuation box
    s = D.slide(14)
    if s is not None:
        bs = [sh for sh in body_shapes(s, 14) if text_of(sh) and not is_table(sh)]
        ps = paras(bs[0]) if len(bs) == 1 else []
        lines = [ptext(p) for p in ps]
        ok = lines == G["valuation_lines"] and all(style(p) == (14.0, True, False, NAVY) for p in ps)
        add("S14_valuation", 14, ok, {"lines": lines, "want": G["valuation_lines"], "styles": [style(p) for p in ps]})
        j = " ".join(lines)
        m1, m2 = re.search(r"Rating: (\S+)", j), re.search(r"Price target: \$([\d.,]+)", j)
        own["val_rating"], own["val_tp"] = (m1.group(1) if m1 else None), (parse(m2.group(1)) if m2 else None)
        chs = [sh for sh in s.shapes if is_chart(sh)]
        add("S14_layout", 14, len(chs) == 1 and len(bs) == 1 and chs[0].left + chs[0].width <= bs[0].left + TOL,
            {"chart_right": r2(chs[0].left + chs[0].width) if chs else None, "box_left": r2(bs[0].left) if bs else None})
    else:
        add("S14_valuation", 14, False, "missing"); add("S14_layout", 14, False, "missing")
    # 17 risks
    bx, why = one_box(17)
    if bx is None:
        add("S17_risks", 17, False, why)
    else:
        ps = paras(bx)
        add("S17_risks", 17, pattern_ok(ps, [(L1, S1, 60, ""), (L2, S2, 999, "Mitigant: ")] * 5), pdesc(ps))
    # 18, 19 appendix tables
    for i, rule, head, rows in [(18, "S18_sources", ["Source", "Description"], None), (19, "S19_assumptions", ["Assumption", "Value"], G["assumptions"])]:
        s = D.slide(i)
        tbs = [sh for sh in s.shapes if is_table(sh)] if s is not None else []
        if len(tbs) != 1:
            add(rule, i, False, f"{len(tbs)} tables")
            continue
        cells = table_cells(tbs[0])
        if rows is None:
            ok = (len(cells) == 11 and all(len(r) == 2 for r in cells) and cells[0] == head
                  and [r[0] for r in cells[1:]] == [f"S{k:02d}" for k in range(1, 11)] and all(r[1] for r in cells[1:]))
        else:
            ok = cells == [head] + rows
        hd = header_bad(tbs[0])
        add(rule, i, ok and not hd, {"cells": cells[:3], "header": hd[:3]} if not (ok and not hd) else "")
    # 20 disclosures
    bx, why = one_box(20)
    if bx is None:
        add("S20_disclaimer", 20, False, why)
    else:
        ps = paras(bx)
        add("S20_disclaimer", 20, [ptext(p) for p in ps] == DISCLAIMER and all(style(p) == (10.0, False, False, GRAY) for p in ps),
            [ptext(p)[:30] for p in ps])


def header_bad(sh):
    """Table style id and header-row rules shared by every table."""
    from pptx.enum.text import PP_ALIGN
    bad = []
    if table_style_id(sh) != NO_STYLE:
        bad.append(f"style {table_style_id(sh)}")
    for ci, c in enumerate(sh.table.rows[0].cells):
        ps = [p for p in c.text_frame.paragraphs if ptext(p)]
        if cell_fill(c) is not None:
            bad.append(f"head{ci} fill {cell_fill(c)}")
        if any(style(p) != (10.0, True, False, BLACK) for p in ps):
            bad.append(f"head{ci} {[style(p) for p in ps]}")
        if border(c, "lnB") != (12700, BLACK):
            bad.append(f"head{ci} lnB {border(c, 'lnB')}")
        want = (None, PP_ALIGN.LEFT) if ci == 0 else (PP_ALIGN.RIGHT,)
        if any(p.alignment not in want for p in ps):
            bad.append(f"head{ci} align {[str(p.alignment) for p in ps]}")
    return bad


def grade_tables(D, G, task, add, own):
    from pptx.enum.text import PP_ALIGN
    own["tables"] = {}
    company = task["case"]["name"]
    for k, spec in TABLES.items():
        i = spec["slide"]
        s = D.slide(i)
        tbs = [sh for sh in s.shapes if is_table(sh)] if s is not None else []
        rules = ["structure", "values", "format", "style", "borders", "highlight"] + (["section_bar"] if k == "T07" else []) + (["footnote"] if k in FOOTNOTES else [])
        if len(tbs) != 1:
            for r in rules:
                add(f"{k}_{r}", i, False, f"{len(tbs)} tables")
            continue
        sh, tb = tbs[0], tbs[0].table
        rows = list(G["rows"][k])
        want_labels = rows[:1] + [SECTION_BAR] + rows[1:] if k == "T07" else rows
        cells = table_cells(sh, sup=False)
        ncol = len(spec["head"])
        shape_ok = len(cells) == len(want_labels) + 1 and all(len(r) == ncol for r in cells)
        add(f"{k}_structure", i, shape_ok and cells[0] == spec["head"] and [r[0] for r in cells[1:]] == want_labels,
            {"head": cells[0] if cells else None, "labels": [r[0] for r in cells[1:]]})
        if not shape_ok:
            for r in rules[1:]:
                add(f"{k}_{r}", i, False, "wrong shape")
            continue
        bar = 2 if k == "T07" else None           # table row index of the section bar
        data_rows = [ri for ri in range(1, len(cells)) if ri != bar]   # table row indices holding the data rows, in order
        gold_v, gold_d = G["tables"][k], G["display"][k]
        badv, badf, vals = [], [], []
        for di, ri in enumerate(data_rows):
            lab = rows[di]
            kinds = [spec.get("row_fmt", {}).get(lab, fk) for fk in spec["fmt"]]
            vrow = []
            for ci, kind in enumerate(kinds):
                txt, g = cells[ri][ci + 1], gold_v[di][ci]
                x = parse(txt)
                vrow.append(x if x != "NaN" else None)
                if g is None:
                    if txt != "–":
                        badf.append(f"{lab}/{ci + 1}:{txt!r}")
                    continue
                if not tol_ok(x, disp_units(g, kind), kind):
                    badv.append(f"{lab}/{ci + 1}:{txt}≠{gold_d[di][ci]}")
                if not format_ok(txt, g, kind):
                    badf.append(f"{lab}/{ci + 1}:{txt!r}")
            vals.append(vrow)
        own["tables"][k] = vals
        add(f"{k}_values", i, not badv, badv[:4])
        add(f"{k}_format", i, not badf, badf[:4])
        # style: fonts, bold, colors, alignment (fills and borders are separate checks)
        bads = [b for b in header_bad(sh) if "lnB" not in b and "style" not in b and "fill" not in b]
        colored = SIGN_COLORED.get(k, [])
        for di, ri in enumerate(data_rows):
            lab = rows[di]
            want_bold = lab in spec["totals"]
            for ci, c in enumerate(tb.rows[ri].cells):
                ps = [p for p in c.text_frame.paragraphs if ptext(p)]
                if ci > 0 and (ci - 1) in colored:
                    x = parse(cells[ri][ci])
                    want_col = GREEN if isinstance(x, float) and x > 0 else RED if isinstance(x, float) and x < 0 else BLACK
                else:
                    want_col = BLACK
                if any(style(p) != (10.0, want_bold, False, want_col) for p in ps):
                    bads.append(f"{lab}/{ci}:{[style(p) for p in ps]} want {(10.0, want_bold, want_col)}")
                al = [p.alignment for p in ps]
                if ci == 0 and any(a not in (None, PP_ALIGN.LEFT) for a in al):
                    bads.append(f"{lab}/0:align {al}")
                if ci > 0 and ps and any(a != PP_ALIGN.RIGHT for a in al):
                    bads.append(f"{lab}/{ci}:align {al}")
        add(f"{k}_style", i, not bads, bads[:4])
        # borders: table style, header bottom border, total-row top border
        badb = [b for b in header_bad(sh) if "lnB" in b or "style" in b]
        for di, ri in enumerate(data_rows):
            if rows[di] in spec["totals"]:
                for ci, c in enumerate(tb.rows[ri].cells):
                    if border(c, "lnT") != (9525, BLACK):
                        badb.append(f"{rows[di]}/{ci} lnT {border(c, 'lnT')}")
        add(f"{k}_borders", i, not badb, badb[:4])
        # highlight: exactly the key cell shaded, no other fills (section bar aside)
        hr, hc = HIGHLIGHT[k]
        target = (data_rows[hr], hc + 1)
        badh = []
        for ri in range(len(cells)):
            if ri == bar:
                continue
            for ci, c in enumerate(tb.rows[ri].cells):
                f_ = cell_fill(c)
                if (ri, ci) == target:
                    if f_ != PALE:
                        badh.append(f"key cell fill {f_}")
                elif f_ is not None:
                    badh.append(f"r{ri}c{ci} fill {f_}")
        add(f"{k}_highlight", i, not badh, badh[:4])
        if k == "T07":
            c0 = tb.rows[bar].cells[0]
            ps = [p for p in c0.text_frame.paragraphs if ptext(p)]
            span = int(c0._tc.get("gridSpan", "1"))
            ok = (span == ncol and cells[bar][0] == SECTION_BAR and cell_fill(c0) == NAVY
                  and ps and all(style(p) == (10.0, True, False, WHITE) and p.alignment in (None, PP_ALIGN.LEFT) for p in ps))
            add("T07_section_bar", i, ok, {"span": span, "text": cells[bar][0], "fill": cell_fill(c0), "style": [style(p) for p in ps]})
        if k in FOOTNOTES:
            lab = FOOTNOTES[k][0] or company
            ri = data_rows[rows.index(lab)]
            sups = [(ri_, r.text) for ri_, row in enumerate(tb.rows) for c in row.cells for p in c.text_frame.paragraphs for r in p.runs if is_sup(r) and r.text.strip()]
            cell_runs = [r for p in tb.rows[ri].cells[0].text_frame.paragraphs for r in p.runs if r.text.strip()]
            ok = sups == [(ri, "(1)")] and bool(cell_runs) and is_sup(cell_runs[-1])
            add(f"{k}_footnote", i, ok, {"superscripts": sups, "label_cell": [(r.text, is_sup(r)) for r in cell_runs]})


def chart_xml(ch):
    return ch._chartSpace


def chart_common(ch, num_fmt, add, rule, i, extra=None):
    """chart-level text, no title, no legend, no value gridlines, value-axis number format."""
    cs = chart_xml(ch)
    tx = cs.find("c:txPr", NS)
    d = tx.find(".//a:defRPr", NS) if tx is not None else None
    la = d.find("a:latin", NS) if d is not None else None
    font_ok = d is not None and d.get("sz") == "900" and la is not None and la.get("typeface") == LATIN
    atd = cs.find("c:chart/c:autoTitleDeleted", NS)
    no_title = cs.find("c:chart/c:title", NS) is None and atd is not None and atd.get("val") in ("1", "true")
    va = cs.find(".//c:valAx", NS)
    grid = va is not None and va.find("c:majorGridlines", NS) is not None
    add(f"{rule}_text", i, font_ok and no_title and not ch.has_legend and not grid,
        {"font": (d.get("sz") if d is not None else None, la.get("typeface") if la is not None else None), "no_title": no_title,
         "legend": ch.has_legend, "gridlines": grid})
    nf = va.find("c:numFmt", NS) if va is not None else None
    ok = nf is not None and nf.get("formatCode") == num_fmt and nf.get("sourceLinked") in ("0", "false")
    if extra is not None:
        ok = ok and extra(va)
    add(f"{rule}_axis", i, ok, {"numFmt": (nf.get("formatCode"), nf.get("sourceLinked")) if nf is not None else None,
                                "min": (va.find("c:scaling/c:min", NS).get("val") if va is not None and va.find("c:scaling/c:min", NS) is not None else None)})


def point_colors(ser, npts):
    base = None
    try:
        if ser.format.fill.type == 1:
            base = str(ser.format.fill.fore_color.rgb)
    except Exception:
        pass
    out = [base] * npts
    for dp in ser._element.findall("c:dPt", NS):
        idx = dp.find("c:idx", NS)
        sf = dp.find(".//a:solidFill/a:srgbClr", NS)
        if idx is not None and int(idx.get("val")) < npts:
            out[int(idx.get("val"))] = sf.get("val").upper() if sf is not None else "nofill?"
    return out


def dl_state(el):
    dl = el.find("c:dLbls", NS)
    if dl is None:
        return None
    de = dl.find("c:delete", NS)
    if de is not None and de.get("val") in ("1", "true"):
        return {"show": False}
    sv, nf = dl.find("c:showVal", NS), dl.find("c:numFmt", NS)
    return {"show": sv is not None and sv.get("val") in ("1", "true"), "fmt": nf.get("formatCode") if nf is not None else None,
            "linked": nf.get("sourceLinked") in ("1", "true") if nf is not None else True}


def labels_shown(ser, pl):
    st = dl_state(ser._element) or dl_state(pl._element)
    return st, bool(st and st["show"])


def grade_charts(D, G, add, own):
    from pptx.enum.chart import XL_CHART_TYPE

    def chart_on(i):
        s = D.slide(i)
        return [sh for sh in s.shapes if is_chart(sh)] if s is not None else []

    def close(vals, want, tol):
        return len(vals) == len(want) and all(abs((a or 0) - b) <= tol + 0.002 * abs(b) for a, b in zip(vals, want))

    # page 8 bridge
    chs = chart_on(8)
    c1 = G["chart1"]
    if len(chs) != 1:
        for r in ["C1_type", "C1_data", "C1_fills", "C1_labels", "C1_text", "C1_axis", "S08_layout"]:
            add(r, 8, False, f"{len(chs)} charts")
    else:
        ch = chs[0].chart
        pl = ch.plots[0]
        ser = list(pl.series)
        cats = [str(x) for x in pl.categories]
        names = [x.name for x in ser]
        add("C1_type", 8, ch.chart_type == XL_CHART_TYPE.COLUMN_STACKED and cats == CHART1_CATS and names == ["Base", "Value"],
            {"type": str(ch.chart_type), "cats": cats, "names": names})
        ok = len(ser) == 2 and names == ["Base", "Value"] and close(list(ser[0].values), c1["base"], 0.5) and close(list(ser[1].values), c1["value"], 0.5)
        add("C1_data", 8, ok, [[round(v or 0, 1) for v in x.values] for x in ser])
        if len(ser) == 2:
            own["chart1_last"] = ser[1].values[-1] if names == ["Base", "Value"] else None
            b, v = ser
            base_nofill = b.format.fill.type == 5
            pcs = point_colors(v, 6)
            add("C1_fills", 8, base_nofill and pcs == c1["color"], {"base_nofill": base_nofill, "value": pcs, "want": c1["color"]})
            bst, bshow = labels_shown(b, pl)
            vst, vshow = labels_shown(v, pl)
            ok = (not bshow) and vshow and vst.get("fmt") == "#,##0" and not vst.get("linked")
            add("C1_labels", 8, ok, {"base": bshow, "value": vst})
        else:
            add("C1_fills", 8, False, "need 2 series"); add("C1_labels", 8, False, "need 2 series")
        chart_common(ch, "#,##0", add, "C1", 8)
        tb8 = [sh for sh in D.slide(8).shapes if is_table(sh)]
        add("S08_layout", 8, len(tb8) == 1 and tb8[0].left + tb8[0].width <= chs[0].left + TOL,
            {"table_right": r2(tb8[0].left + tb8[0].width) if tb8 else None, "chart_left": r2(chs[0].left)})
    # page 11 capacity
    chs = chart_on(11)
    if len(chs) != 1:
        for r in ["C2_chart", "C2_style", "C2_text", "C2_axis"]:
            add(r, 11, False, f"{len(chs)} charts")
    else:
        ch = chs[0].chart
        pl = ch.plots[0]
        ser = list(pl.series)
        cats = [str(x) for x in pl.categories]
        ok = (ch.chart_type == XL_CHART_TYPE.COLUMN_CLUSTERED and cats == CHART2_CATS and len(ser) == 1 and ser[0].name == CHART2_SERIES
              and close(list(ser[0].values), G["chart2"], 0.5))
        add("C2_chart", 11, ok, {"type": str(ch.chart_type), "cats": cats, "series": [(x.name, list(x.values)) for x in ser]})
        if ser:
            own["chart2_last"] = ser[0].values[-1]
            pcs = point_colors(ser[0], 3)
            st, show = labels_shown(ser[0], pl)
            add("C2_style", 11, all(c == NAVY for c in pcs) and show and st.get("fmt") == "#,##0" and not st.get("linked"), {"fills": pcs, "labels": st})
        else:
            add("C2_style", 11, False, "no series")
        chart_common(ch, "#,##0", add, "C2", 11)
    # page 14 valuation range
    chs = chart_on(14)
    ff = G["ff"]
    if len(chs) != 1:
        for r in ["C3_type", "C3_data", "C3_style", "C3_order", "C3_text", "C3_axis"]:
            add(r, 14, False, f"{len(chs)} charts")
    else:
        ch = chs[0].chart
        pl = ch.plots[0]
        ser = list(pl.series)
        cats = [str(x) for x in pl.categories]
        names = [x.name for x in ser]
        add("C3_type", 14, ch.chart_type == XL_CHART_TYPE.BAR_STACKED and names == FF_SERIES and sorted(cats) == sorted(FF_CATS),
            {"type": str(ch.chart_type), "cats": cats, "names": names})
        # data must match by category, whatever order the categories were entered in
        ok = False
        if len(ser) == 2 and names == FF_SERIES and sorted(cats) == sorted(FF_CATS):
            order = [cats.index(c_) for c_ in FF_CATS]
            lo, rg = list(ser[0].values), list(ser[1].values)
            ok = close([lo[j] for j in order], ff["low"], 0.01) and close([rg[j] for j in order], ff["range"], 0.01)
        add("C3_data", 14, ok, [[round(v or 0, 2) for v in x.values] for x in ser])
        if len(ser) == 2:
            lo_nofill = ser[0].format.fill.type == 5
            pcs = point_colors(ser[1], len(cats))
            shows = [labels_shown(x, pl)[1] for x in ser]
            add("C3_style", 14, lo_nofill and all(c == NAVY for c in pcs) and not any(shows), {"low_nofill": lo_nofill, "range": pcs, "labels": shows})
        else:
            add("C3_style", 14, False, "need 2 series")
        ca = chart_xml(ch).find(".//c:catAx", NS)
        ori = ca.find("c:scaling/c:orientation", NS) if ca is not None else None
        ori = ori.get("val") if ori is not None else "minMax"
        # bar charts draw the first category at the bottom unless the axis is reversed
        top_down = cats if ori == "maxMin" else cats[::-1]
        add("C3_order", 14, top_down == FF_CATS, {"orientation": ori, "top_to_bottom": top_down})

        def min0(va):
            m = va.find("c:scaling/c:min", NS)
            return m is not None and float(m.get("val")) == 0
        chart_common(ch, "$#,##0", add, "C3", 14, extra=min0)


def grade_deck(path, task, add):
    G = task["gold"]
    try:
        D = Deck(path)
    except Exception as e:
        add("G1_deck", None, False, f"cannot open deck: {type(e).__name__}")
        return {}
    prs, n = D.prs, len(D.slides)
    add("G1_deck", None, n == 20 and near(prs.slide_width, 13.333 * IN) and near(prs.slide_height, 7.5 * IN),
        {"slides": n, "w": r2(prs.slide_width), "h": r2(prs.slide_height)})
    own = {}
    grade_global(D, add)
    grade_frame(D, G, add, own)
    grade_pages(D, G, task, add, own)
    grade_tables(D, G, task, add, own)
    grade_charts(D, G, add, own)
    return own


# ---------------------------------------------------------------- workbook
def grade_workbook(path, task, add):
    import openpyxl
    G = task["gold"]
    try:
        wb = openpyxl.load_workbook(path)
    except Exception as e:
        add("X1_sheets", None, False, f"cannot open: {type(e).__name__}")
        for k in TABLES:
            add(f"X_{k}", None, False, "no workbook")
        add("X2_numeric", None, False, "no workbook"); add("X3_pct_format", None, False, "no workbook")
        return {}
    want = list(TABLES)
    add("X1_sheets", None, wb.sheetnames == want, wb.sheetnames)
    own, txtnum, badpct = {}, [], []
    for k, spec in TABLES.items():
        if k not in wb.sheetnames:
            add(f"X_{k}", None, False, "missing sheet")
            continue
        ws = wb[k]
        rows = G["rows"][k]
        head = [ws.cell(1, c + 1).value for c in range(len(spec["head"]))]
        labels = [ws.cell(r + 2, 1).value for r in range(len(rows))]
        bad = []
        if [str(h).strip() if h is not None else "" for h in head[1:]] != spec["head"][1:] or head[0] != spec["head"][0]:
            bad.append(f"head {head}")
        if labels != rows:
            bad.append(f"labels {labels}")
        vals = []
        for ri, lab in enumerate(rows):
            kinds = [spec.get("row_fmt", {}).get(lab, fk) for fk in spec["fmt"]]
            vrow = []
            for ci, kind in enumerate(kinds):
                cell = ws.cell(ri + 2, ci + 2)
                v, g = cell.value, G["tables"][k][ri][ci]
                if g is None:
                    if v not in (None, ""):
                        bad.append(f"{lab}/{ci + 1} should be blank: {v!r}")
                    vrow.append(None)
                    continue
                if isinstance(v, str):
                    txtnum.append(f"{k}!{cell.coordinate}")
                    v = parse(v)
                    v = None if v == "NaN" else v
                    if v is not None and kind[0] == "p":
                        v = v / 100
                if not isinstance(v, (int, float)) or not tol_ok(disp_units(v, kind), disp_units(g, kind), kind):
                    bad.append(f"{lab}/{ci + 1}:{v!r}≠{G['display'][k][ri][ci]}")
                if kind[0] == "p" and "%" not in (cell.number_format or ""):
                    badpct.append(f"{k}!{cell.coordinate}:{cell.number_format}")
                vrow.append(disp_units(v, kind) if isinstance(v, (int, float)) else None)
            vals.append(vrow)
        own[k] = vals
        add(f"X_{k}", None, not bad, bad[:4])
    add("X2_numeric", None, not txtnum, txtnum[:4])
    add("X3_pct_format", None, not badpct, badpct[:4])
    return own


# ---------------------------------------------------------------- consistency and answer
def grade_consistency(own_d, own_w, answer, task, add):
    G = task["gold"]
    T = own_d.get("tables", {})
    ratings = [own_d.get("cover_rating"), own_d.get("val_rating"), (answer or {}).get("rating")]
    summ = own_d.get("summary_text", "")
    add("K1_rating", None, None not in ratings and len(set(ratings)) == 1 and ratings[0] in summ, ratings)
    tps = [own_d.get("cover_tp"), own_d.get("val_tp"), (answer or {}).get("target_price")]
    t14 = own_d.get("title14") or []
    ok = None not in tps and all(isinstance(x, (int, float)) for x in tps) and max(tps) - min(tps) < 0.005 and any(abs(x - tps[0]) < 0.005 for x in t14)
    add("K2_target_price", None, ok, {"cover/valuation/answer": tps, "title14": t14})
    eb = []
    try:
        eb = [T["T04"][5][0], own_d.get("chart1_last"), T["T10"][1][0], T["T07"][0][3], (own_w.get("T04") or [[None]] * 6)[5][0],
              (answer or {}).get("ebitda_fy2026_musd")]
    except Exception:
        pass
    ok = len(eb) == 6 and None not in eb and all(isinstance(x, (int, float)) for x in eb) and max(eb) - min(eb) <= 0.15
    add("K3_ebitda", None, ok, eb)
    for k, spec in TABLES.items():
        d, w = T.get(k), own_w.get(k)
        if not d or not w:
            add(f"K4_{k}_deck_vs_workbook", spec["slide"], False, "missing table")
            continue
        bad = []
        for ri, (dr, wr) in enumerate(zip(d, w)):
            lab = G["rows"][k][ri]
            kinds = [spec.get("row_fmt", {}).get(lab, fk) for fk in spec["fmt"]]
            for ci, (a, b) in enumerate(zip(dr, wr)):
                if a is None and b is None:
                    continue
                dd = int(kinds[ci][1])
                if a is None or b is None or abs(a - b) > 0.5 * 10 ** -dd + 1e-6:
                    bad.append(f"{lab}/{ci + 1}:{a} vs {b}")
        add(f"K4_{k}_deck_vs_workbook", spec["slide"], not bad, bad[:3])
    # title numbers against the model's own table on the same page
    src = {5: ("T01", 2, 1, 1), 6: ("T02", 0, 3, 1), 7: ("T03", 4, 1, 1), 8: ("T04", 5, 0, 1), 9: ("T05", 2, 2, 1),
           10: ("T06", 2, 4, 1), 12: ("T07", 0, 4, 1), 13: ("T08", 7, 0, 1), 15: ("T09", 2, 2, 1), 16: ("T10", 1, 5, 1)}
    for i in range(5, 17):
        tk = G["title_tokens"][str(i)]
        nums = own_d.get(f"title{i}") or []
        if i == 11:
            ref = own_d.get("chart2_last")
        elif i == 14:
            ref = own_d.get("val_tp")
        else:
            k, r, c, _ = src[i]
            try:
                ref = T[k][r][c]
            except Exception:
                ref = None
            ref = abs(ref) if isinstance(ref, (int, float)) else None
        d = int(tk["kind"][1])
        ok = ref is not None and any(abs(x - ref) <= 0.5 * 10 ** -d + 1e-6 for x in nums)
        add("K5_title_matches_page", i, ok, {"title_numbers": nums, "page_value": ref})


def grade_answer(answer, task, add):
    a, g = answer or {}, task["gold"]["answer"]
    bad = []
    if a.get("rating") != g["rating"]:
        bad.append(f"rating {a.get('rating')}")
    for k, tol in [("target_price", 0.005), ("nav_per_share", 0.01), ("ebitda_fy2026_musd", 0.002), ("ev_ebitda_x", 0.02), ("dividend_coverage_x", 0.01)]:
        v = a.get(k)
        if not isinstance(v, (int, float)) or abs(v - g[k]) > max(tol * abs(g[k]), 0.005):
            bad.append(f"{k} {v} vs {round(g[k], 3)}")
    add("A1_answer", None, not bad, bad)


CATS = {"G": "global", "F": "frame", "S": "page content", "T": "tables", "C": "charts", "X": "workbook", "K": "consistency", "A": "answer"}


def grade_energy(folder, task, answer):
    checks = []

    def add(rule, slide, ok, why):
        checks.append({"rule": rule, "slide": slide, "ok": bool(ok), "why": why if not ok else ""})

    own_d = grade_deck(os.path.join(folder, "research_report.pptx"), task, add) or {}
    own_w = grade_workbook(os.path.join(folder, "energy_model.xlsx"), task, add) or {}
    grade_consistency(own_d, own_w, answer, task, add)
    grade_answer(answer, task, add)
    by_cat = {}
    for c in checks:
        k = CATS[c["rule"][0]]
        by_cat.setdefault(k, [0, 0])
        by_cat[k][0] += c["ok"]
        by_cat[k][1] += 1
    n_ok = sum(c["ok"] for c in checks)
    return {"checks": checks, "n_ok": n_ok, "n_total": len(checks), "by_cat": by_cat, "strict": n_ok == len(checks),
            "failed": [f"{c['rule']}@{c['slide']}" for c in checks if not c["ok"]]}
