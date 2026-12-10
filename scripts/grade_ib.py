"""Automatic checks for the real-deck cases (JPM-1 first).

Ground truth is the filed page (data/gold/ib_<case>.json). The automatic part only checks
what can be read from the file: numbers, structure, the template, the house rules. Looks
and polish are scored by people on the review page against the real page images.
Each check returns (name, ok, detail); grouped by page.
"""
import json
import os
import re
import sys

from lxml import etree
from pptx import Presentation
from pptx.util import Emu

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PALETTE = {"1F497D", "4F81BD", "9BBB59", "8064A2", "4BACC6", "F79646", "000000", "FFFFFF", "C6D9F1", "8EA4C0"}
IN = 914400


def grey(h):
    r, g, b = int(h[:2], 16), int(h[2:4], 16), int(h[4:], 16)
    return max(r, g, b) - min(r, g, b) <= 40   # neutrals and the muted blue-greys


def norm(s):
    s = s.replace("–", "-").replace("—", "-").replace(" ", " ").replace("−", "-")
    return re.sub(r"\s+", " ", s).strip().lower()


def iter_shapes(shapes):
    for sh in shapes:
        if sh.shape_type == 6:  # group
            yield from iter_shapes(sh.shapes)
        else:
            yield sh


def slide_text(slide):
    out = []
    for sh in iter_shapes(slide.shapes):
        if sh.has_text_frame:
            out.append(sh.text_frame.text)
        if getattr(sh, "has_table", False) and sh.has_table:
            for r in sh.table.rows:
                for c in r.cells:
                    out.append(c.text)
    return norm(" | ".join(out))


def charts(slide):
    return [sh.chart for sh in iter_shapes(slide.shapes) if getattr(sh, "has_chart", False) and sh.has_chart]


def series_vals(ch):
    out = []
    for plot in ch.plots:
        for s in plot.series:
            out.append((plot, s, [v if v is not None else 0 for v in s.values]))
    return out


def close(a, b, tol):
    return len(a) == len(b) and all(abs((x or 0) - y) <= tol for x, y in zip(a, b))


def has_strs(text, items):
    miss = [i for i in items if norm(i) not in text]
    return not miss, ("missing: " + "; ".join(miss[:6])) if miss else ""


def nums(text):
    out = []
    for m in re.finditer(r"(\()?\$?(-?\d[\d,]*\.?\d*)\s*(%|x)?(\))?", text):
        try:
            v = float(m.group(2).replace(",", ""))
        except ValueError:
            continue
        out.append(-v if m.group(1) and m.group(4) else v)
    return out


def has_vals(text, vals, tol):
    got = nums(text)
    miss = [v for v in vals if not any(abs(g - v) <= tol for g in got)]
    return not miss, ("missing: " + "; ".join(str(m) for m in miss[:6])) if miss else ""


def pct(v):
    return f"({abs(v):.1f}%)" if v < 0 else f"{v:.1f}%"


def money(v):
    return f"${v:,.0f}"


def fills(slide):
    out = []
    for sh in iter_shapes(slide.shapes):
        x = etree.tostring(sh._element).decode()
        out += re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', x)
    for ch in charts(slide):
        out += re.findall(r'srgbClr val="([0-9A-Fa-f]{6})"', etree.tostring(ch._chartSpace).decode())
    return [o.upper() for o in out]


def sup_count(slide):
    n = 0
    for sh in iter_shapes(slide.shapes):
        for el in sh._element.iter(A + "rPr"):
            if int(el.get("baseline", "0") or 0) > 0:
                n += 1
    return n


def series_fill(s):
    sp = s._element.find(C + "spPr")
    if sp is None:
        return None
    if sp.find(A + "noFill") is not None:
        return "none"
    c = sp.find(A + "solidFill/" + A + "srgbClr")
    return c.get("val").upper() if c is not None else None


def is_line_plot(plot):
    return plot._element.tag in (C + "lineChart",)


def _lvl1(el):
    """lvl1 defRPr of a placeholder's lstStyle, or None."""
    if el is None:
        return None
    return el.find(".//" + A + "lstStyle/" + A + "lvl1pPr/" + A + "defRPr")


def title_style(s):
    """Effective size (pt) and caps of the slide title, following run -> slide -> layout -> master."""
    t = s.shapes.title
    if t is None:
        return None, None
    chain = []
    for r in t.text_frame._txBody.iter(A + "rPr"):
        chain.append(r); break
    chain.append(_lvl1(t._element))
    lph = [p for p in s.slide_layout.placeholders if p.placeholder_format.type == t.placeholder_format.type]
    if lph:
        chain.append(_lvl1(lph[0]._element))
    m = s.slide_layout.slide_master._element.find(".//" + P + "titleStyle/" + A + "lvl1pPr/" + A + "defRPr")
    chain.append(m)
    size = cap = None
    for el in chain:
        if el is None:
            continue
        if size is None and el.get("sz"):
            size = int(el.get("sz")) / 100
        if cap is None and el.get("cap"):
            cap = el.get("cap")
    return size, cap or "none"


def split_words(s):
    """Text boxes where one word is wider than the box, so PowerPoint breaks it mid-word."""
    bad = []
    for sh in iter_shapes(s.shapes):
        if not getattr(sh, "has_text_frame", False) or not sh.has_text_frame or sh.width is None:
            continue
        tf = sh.text_frame
        bp = tf._txBody.find(A + "bodyPr")
        if bp is not None and bp.get("wrap") == "none":
            continue
        vert = bp is not None and (bp.get("vert") or "horz") not in ("horz",)
        span = (sh.height if vert else sh.width) / 12700.0
        ins = sum(int(bp.get(k, 91440)) for k in (("tIns", "bIns") if vert else ("lIns", "rIns"))) / 12700.0 if bp is not None else 14.4
        usable = span - ins
        for para in tf.paragraphs:
            for r in para.runs:
                z = r.font.size.pt if r.font.size else 18
                k = 0.62 if r.font.bold else 0.56
                for w in r.text.split():
                    if len(w) > 2 and len(w) * z * k > usable * 1.1:
                        bad.append(f"{w}")
    return bad


def _cell_height(tc):
    """Rough rendered height (in) of one cell's text: lines x 1.2 x font size plus margins.
    Empty paragraphs count at their end-run size, 18pt when unset (PowerPoint's default)."""
    tcPr = tc.find(A + "tcPr")
    if tcPr is not None and (tcPr.get("vert") or "horz") != "horz":
        return 0
    if tc.get("vMerge") or tc.get("hMerge") or int(tc.get("rowSpan", "1")) > 1:
        return 0
    mt = int(tcPr.get("marT", 45720)) if tcPr is not None else 45720
    mb = int(tcPr.get("marB", 45720)) if tcPr is not None else 45720
    h = 0.0
    for p in tc.iter(A + "p"):
        sizes = [int(r.find(A + "rPr").get("sz")) / 100 for r in p.findall(A + "r")
                 if (r.findtext(A + "t") or "") != "" and r.find(A + "rPr") is not None and r.find(A + "rPr").get("sz")]
        has_text = any((t.text or "").strip() for t in p.iter(A + "t"))
        if not sizes:
            e = p.find(A + "endParaRPr")
            sizes = [int(e.get("sz")) / 100] if e is not None and e.get("sz") else ([10] if has_text else [18])
        h += max(sizes) * 1.0 / 72
    return h + (mt + mb) / 914400


def overlaps(s, H):
    """Tables (at their estimated rendered height) that run into other text, or off the slide."""
    rects, tables = [], []
    for sh in iter_shapes(s.shapes):
        if sh.left is None:
            continue
        x0, y0 = sh.left / IN, sh.top / IN
        x1 = x0 + sh.width / IN
        if getattr(sh, "has_table", False) and sh.has_table:
            est = 0.0
            for tr in sh.table._tbl.tr_lst:
                cells = [_cell_height(tc) for tc in tr.tc_lst]
                est += max([int(tr.get("h")) / IN] + cells)
            tables.append((sh.name, x0, y0, x1, y0 + max(est, sh.height / IN)))
        elif sh.has_text_frame and sh.text_frame.text.strip():
            rects.append((sh.name, x0, y0, x1, y0 + sh.height / IN))
    bad = []
    for n, a0, b0, a1, b1 in tables:
        if b1 > H / IN + 0.01:
            bad.append(f"{n} off slide")
        for m, c0, d0, c1, d1 in rects + [t for t in tables if t[0] != n]:
            w = min(a1, c1) - max(a0, c0)
            h = min(b1, d1) - max(b0, d0)
            if w > 0.05 and h > 0.1:
                bad.append(f"{n}/{m}")
    return bad


def strip_marks(t):
    """Text without note markers: "(1)", "(2,3)", or a digit run stuck to the end of a word."""
    t = re.sub(r"\s*\(\d+(,\s*\d+)*\)", "", norm(t))
    t = re.sub(r"(?<=[a-z])\d+(,\d+)*\b", "", t)
    return re.sub(r"\s+", " ", t).strip()


def house(gold):
    h = dict(gold.get("house", {}))
    h.setdefault("layouts", ["Title Only", "Title and Subtitle", "Title and Subtitle"])
    h.setdefault("fonts", ["Arial"])
    h.setdefault("palette", sorted(PALETTE))
    h.setdefault("source_pt", [6.5, 7.5])
    h.setdefault("title_pt", [16, 24])
    return h


def global_checks(prs, gold):
    res = []
    h = house(gold)
    pal = {c.upper() for c in h["palette"]}
    res.append(("G_three_slides", len(prs.slides) == 3, f"{len(prs.slides)} slides"))
    W, H = prs.slide_width, prs.slide_height
    for i, s in enumerate(list(prs.slides)[:3]):
        pg = gold["pages"][i]
        res.append((f"P{i+1}_layout", s.slide_layout.name == h["layouts"][i], s.slide_layout.name))
        t = s.shapes.title
        res.append((f"P{i+1}_title_placeholder", t is not None and norm(t.text_frame.text) == norm(pg["title"]),
                    t.text_frame.text if t is not None else "no title placeholder"))
        if "subtitle" in pg:
            sub = [p for p in s.placeholders if p.placeholder_format.idx == 1]
            res.append((f"P{i+1}_subtitle_placeholder", bool(sub) and strip_marks(sub[0].text_frame.text) == strip_marks(pg["subtitle"]),
                        sub[0].text_frame.text if sub else "none"))
        z, cap = title_style(s)
        lo, hi = h["title_pt"]
        res.append((f"P{i+1}_title_style", z is not None and lo <= z <= hi and cap == "none", f"{z}pt cap={cap}"))
        bad_w = split_words(s)
        res.append((f"P{i+1}_no_word_split", not bad_w, ",".join(bad_w[:4])))
        fonts = set()
        for sh in iter_shapes(s.shapes):
            for el in sh._element.iter(A + "latin"):
                fonts.add(el.get("typeface"))
        for ch in charts(s):
            for el in ch._chartSpace.iter(A + "latin"):
                fonts.add(el.get("typeface"))
        fonts -= {"+mn-lt", "+mj-lt"}
        res.append((f"P{i+1}_fonts", fonts <= set(h["fonts"]), ",".join(sorted(fonts)) or "theme"))
        bad = sorted({c for c in fills(s) if c not in pal and not grey(c)})
        res.append((f"P{i+1}_palette", not bad, ",".join(bad[:6])))
        pics = [sh for sh in iter_shapes(s.shapes) if sh.shape_type == 13]
        res.append((f"P{i+1}_no_pictures", not pics, f"{len(pics)} pictures"))
        off = [sh.name for sh in iter_shapes(s.shapes) if sh.left is not None and
               (sh.left < 0 or sh.top < 0 or sh.left + sh.width > W + 9144 or sh.top + sh.height > H + 9144)]
        res.append((f"P{i+1}_on_slide", not off, ",".join(off[:4])))
        ov = overlaps(s, H)
        res.append((f"P{i+1}_table_no_overlap", not ov, ",".join(ov[:3])))
        src = [sh for sh in iter_shapes(s.shapes) if sh.has_text_frame and norm(sh.text_frame.text).startswith(norm(h.get("source_word", "Source:")))]
        ok = False
        if src:
            lo, hi = h["source_pt"]
            sizes = [r.font.size.pt for p in src[0].text_frame.paragraphs for r in p.runs if r.font.size]
            ok = bool(sizes) and all(lo <= z <= hi for z in sizes) and src[0].top > H * 0.7
        res.append((f"P{i+1}_source_line", ok, "missing" if not src else ""))
        sn = [p for p in s.placeholders if p.placeholder_format.idx == 12]
        res.append((f"P{i+1}_slide_number", bool(sn), ""))
        if h.get("footer"):
            ft = [p for p in s.placeholders if p.placeholder_format.idx == 11]
            res.append((f"P{i+1}_footer", bool(ft) and norm(ft[0].text_frame.text) == norm(h["footer"][i]),
                        ft[0].text_frame.text if ft else "none"))
    return res


def page1(s, pg):
    res = []
    chs = charts(s)
    res.append(("P1_native_charts", len(chs) >= 8, f"{len(chs)} charts"))
    text = slide_text(s)
    allv = [(ch, series_vals(ch)) for ch in chs]
    for k, pan in enumerate(pg["panels"]):
        tag = ["2019", "Base", "Upside"][k]
        rev = [c for c, sv in allv if any(close(v, pan["revenue"], 0.5) for _, _, v in sv)]
        res.append((f"P1_{tag}_revenue_data", bool(rev), ""))
        col = {"2019": "1F497D", "Base": "4F81BD", "Upside": "9BBB59"}[tag]
        if rev:
            ser = [s_ for _, s_, v in series_vals(rev[0]) if close(v, pan["revenue"], 0.5)][0]
            res.append((f"P1_{tag}_revenue_colour", series_fill(ser) == col, str(series_fill(ser))))
            dl = rev[0]._chartSpace.find(".//" + C + "dLbls/" + C + "showVal")
            res.append((f"P1_{tag}_revenue_labels", dl is not None and dl.get("val") in ("1", "true"), ""))
        eb = [c for c, sv in allv if any(close(v, pan["ebitda"], 0.5) for _, _, v in sv)]
        res.append((f"P1_{tag}_ebitda_data", bool(eb), ""))
        line_ok = False
        if eb:
            for plot, _, v in series_vals(eb[0]):
                if is_line_plot(plot) and (close(v, pan["margin"], 0.06) or close([x * 100 for x in v], pan["margin"], 0.06)):
                    line_ok = True
        res.append((f"P1_{tag}_margin_line", line_ok, "needs a line series of margins in the EBITDA chart"))
        ok, d = has_vals(text, [x for x in pan["growth"] if x is not None], 0.15)
        res.append((f"P1_{tag}_growth", ok, d))
        if "rev_delta" in pan:
            ok, d = has_vals(text, pan["rev_delta"] + pan["ebitda_delta"], 0.15)
            res.append((f"P1_{tag}_deltas", ok, d))
        ok, d = has_strs(text, [pan["header"].split(" (")[0], pan["sub"]])
        res.append((f"P1_{tag}_header", ok, d))
    con = pg["consensus"]
    cr = any(any(close(v, con["revenue"], 0.5) for _, _, v in sv) for _, sv in allv)
    ce = any(any(close(v, con["ebitda"], 0.5) for _, _, v in sv) for _, sv in allv)
    res.append(("P1_consensus_charts", cr and ce, ""))
    ok, d = has_vals(text, con["rev_vs_base"] + con["rev_vs_upside"] + con["ebitda_vs_base"] + con["ebitda_vs_upside"], 0.15)
    res.append(("P1_consensus_deltas", ok, d))
    rr = sum(1 for sh in iter_shapes(s.shapes) if sh._element.find(".//" + A + "prstGeom[@prst='roundRect']") is not None
             or sh._element.find(".//" + A + "prstGeom[@prst='ellipse']") is not None)
    res.append(("P1_bubbles", rr >= 32, f"{rr} rounded shapes (20 panel deltas + 12 consensus)"))
    hdr = [sh for sh in iter_shapes(s.shapes) if sh.has_text_frame and norm(sh.text_frame.text).startswith("management base case")]
    ok = False
    if hdr:
        f = hdr[0]._element.find(".//" + A + "solidFill/" + A + "srgbClr")
        runs = [r for p in hdr[0].text_frame.paragraphs for r in p.runs]
        ok = f is not None and f.get("val").upper() == "4F81BD" and all(r.font.bold for r in runs)
    res.append(("P1_header_bar_style", ok, ""))
    ok, d = has_strs(text, ["revenue", "adj. ebitda", "current analyst consensus", "consensus revenue", "consensus adj. ebitda",
                            "note: financials reflect forecasted as of 10/31 fye", "% growth"])
    res.append(("P1_labels", ok, d))
    return res


def page2(s, pg):
    res = []
    chs = charts(s)
    text = slide_text(s)
    bars = pg["bars"]
    lows, highs = [b["low"] for b in bars], [b["high"] for b in bars]
    found = None
    for ch in chs:
        sv = series_vals(ch)
        for i in range(len(sv)):
            for j in range(len(sv)):
                if i != j and close(sv[i][2], lows, 0.01) and close([a + b for a, b in zip(sv[i][2], sv[j][2])], highs, 0.01):
                    found = (ch, sv[i][1], sv[j][1])
        if not found:
            for _, s1, v in sv:
                pass
    res.append(("P2_floating_bars_data", found is not None, "need a stacked bar with an invisible low series and a range series"))
    if found:
        ch, base, rng = found
        res.append(("P2_base_invisible", series_fill(base) == "none", str(series_fill(base))))
        pts = rng._element.findall(C + "dPt")
        cols = {}
        for p in pts:
            idx = int(p.find(C + "idx").get("val"))
            c = p.find(".//" + A + "srgbClr")
            cols[idx] = c.get("val").upper() if c is not None else None
        want = [pg["colors"][f"group{b['group']}"] for b in bars]
        got = [cols.get(i, series_fill(rng)) for i in range(len(bars))]
        res.append(("P2_bar_colours", got == want, ",".join(str(g) for g in got)))
        ax = ch._chartSpace.find(".//" + C + "valAx")
        mn = ax.find(C + "scaling/" + C + "min") if ax is not None else None
        mx = ax.find(C + "scaling/" + C + "max") if ax is not None else None
        mu = ax.find(C + "majorUnit") if ax is not None else None
        nf = ax.find(C + "numFmt") if ax is not None else None
        ok = (mn is not None and float(mn.get("val")) == 0 and mx is not None and float(mx.get("val")) == 60
              and mu is not None and float(mu.get("val")) == 10)
        res.append(("P2_axis_0_60_10", ok, ""))
        res.append(("P2_axis_format", nf is not None and nf.get("formatCode") in ("$0", '"$"0', "\\$0", "$#,##0"), nf.get("formatCode") if nf is not None else ""))
        gl = ch._chartSpace.find(".//" + C + "majorGridlines")
        res.append(("P2_no_gridlines", gl is None, ""))
    vals = [f"${v:.2f}" for v in lows + highs]
    ok, d = has_strs(text, vals)
    if not ok and found:   # labels may live in the chart as data labels showing values
        dl = found[0]._chartSpace.find(".//" + C + "dLbls/" + C + "showVal")
        ok = dl is not None and dl.get("val") in ("1", "true")
    res.append(("P2_low_high_labels", ok, d))
    lines = []
    for sh in iter_shapes(s.shapes):
        ln = sh._element.find(".//" + A + "ln")
        if ln is not None and ln.find(A + "prstDash") is not None and ln.find(A + "prstDash").get("val") != "solid":
            c = ln.find(".//" + A + "srgbClr")
            if c is not None and sh.width > 6 * IN:
                lines.append(c.get("val").upper())
    for L in pg["lines"]:
        res.append((f"P2_refline_{L['color']}", L["color"] in lines, ""))
        ok, d = has_strs(text, [f"${L['value']:.2f}"])
        res.append((f"P2_refline_label_{L['color']}", ok, d))
    dia = sum(1 for sh in iter_shapes(s.shapes) if sh._element.find(".//" + A + "prstGeom[@prst='diamond']") is not None)
    for ch in chs:
        dia += len(ch._chartSpace.findall(".//" + C + "marker/" + C + "symbol[@val='diamond']"))
    res.append(("P2_diamond_markers", dia >= 3, f"{dia}"))
    ok, d = has_strs(text, ["$37.35", "$31.50", "$45.00"])
    res.append(("P2_marker_labels", ok, d))
    below = [x for b in bars for x in b.get("below", [])]
    ok, d = has_strs(text, below)
    res.append(("P2_basis_under_bars", ok, d))
    ok, d = has_strs(text, pg["groups"] + ["52-week close as of 01/30/2020", "analyst price targets as of 11/04/2020", "transaction multiples", "trading multiples"])
    res.append(("P2_headers", ok, d))
    res.append(("P2_superscripts", sup_count(s) >= 8, f"{sup_count(s)} superscript runs"))
    return res


def page3(s, pg):
    res = []
    tables = [sh.table for sh in iter_shapes(s.shapes) if getattr(sh, "has_table", False) and sh.has_table]
    res.append(("P3_native_table", bool(tables), f"{len(tables)} tables"))
    if not tables:
        return res
    rows = []
    for t in tables:
        for r in t.rows:
            cells = [c for c in r.cells]
            rows.append((cells, [norm(c.text) for c in cells]))
    def find(label):
        for cells, txt in rows:
            if txt and norm(label) in re.sub(r"\(\d\)|[⁰-₟¹²³]", "", txt[0]):
                return cells, txt
        return None, None
    order = []
    for label, val, kind in pg["rows"]:
        cells, txt = find(label)
        ok = cells is not None and has_vals(" ".join(txt[1:]), nums(val), 0.1 if ("%" in val or "." in val) else 1)[0] and bool(" ".join(txt[1:]).strip())
        res.append((f"P3_row_{label[:28]}", ok, " / ".join(txt) if txt else "row missing"))
        if cells is not None:
            order.append(rows.index((cells, txt)))
            runs = [r for c in cells for p in c.text_frame.paragraphs for r in p.runs]
            if kind == "subtotal":
                tc = cells[0]._tc.find(A + "tcPr")
                f = tc.find(A + "solidFill/" + A + "srgbClr") if tc is not None else None
                ok = f is not None and f.get("val").upper() == pg["colors"]["subtotal_fill"] and all(r.font.bold for r in runs if r.text.strip())
                res.append((f"P3_subtotal_style_{label[:20]}", ok, ""))
            if kind == "italic":
                res.append((f"P3_italic_{label[:20]}", all(r.font.italic for r in runs if r.text.strip()), ""))
            if kind.startswith("fn"):
                sup = any(int((r._r.find(A + "rPr").get("baseline", "0") if r._r.find(A + "rPr") is not None else "0") or 0) > 0 for r in runs)
                res.append((f"P3_footnote_mark_{kind}", sup, ""))
    res.append(("P3_row_order", order == sorted(order) and len(order) == len(pg["rows"]), ""))
    cells, txt = find("Valuation Multiples")
    ok = False
    if cells is not None:
        tc = cells[0]._tc.find(A + "tcPr")
        f = tc.find(A + "solidFill/" + A + "srgbClr") if tc is not None else None
        ok = f is not None and f.get("val").upper() == pg["colors"]["section_bar"]
    res.append(("P3_section_bar", ok, ""))
    flat = " | ".join(" | ".join(t) for _, t in rows)
    for grp, items in pg["multiples"]:
        ok = norm(grp) in flat and has_vals(flat, [v for _, m, x in items for v in nums(m) + nums(x)], 0.1)[0]
        res.append((f"P3_multiples_{grp[:20]}", ok, ""))
    text = slide_text(s)
    ok, d = has_strs(text, [pg["units"], "metric"])
    res.append(("P3_units_and_header", ok, d))
    return res


# ---------- generic helpers for table-driven pages ----------

FN = re.compile(r"\(\d\)|[⁰-₟¹²³]")


def table_rows(s):
    """Every row of every native table on the slide: (cells, normalised texts)."""
    out = []
    for sh in iter_shapes(s.shapes):
        if getattr(sh, "has_table", False) and sh.has_table:
            for r in sh.table.rows:
                cells = list(r.cells)
                out.append((cells, [norm(c.text) for c in cells]))
    return out


def subseq(got, want, tol):
    """want appears in got in order (not necessarily adjacent), each within tol."""
    i = 0
    for g in got:
        if i < len(want) and abs(g - want[i]) <= tol:
            i += 1
    return i == len(want)


def row_match(rows, label, vals, tol):
    """Rows whose label cell contains label and whose later cells carry vals in order."""
    lab = norm(label)
    hits = []
    for cells, txt in rows:
        for k, t in enumerate(txt):
            if lab in norm(FN.sub("", t)):
                rest = nums(" ".join(txt[k + 1:]))
                if subseq(rest, vals, tol):
                    hits.append((cells, txt, k))
                break
    return hits


def cell_fill(cell):
    tc = cell._tc.find(A + "tcPr")
    f = tc.find(A + "solidFill/" + A + "srgbClr") if tc is not None else None
    return f.get("val").upper() if f is not None else None


def runs_of(cell):
    return [r for p in cell.text_frame.paragraphs for r in p.runs if r.text.strip()]


def is_sup(r):
    rp = r._r.find(A + "rPr")
    return rp is not None and int(rp.get("baseline", "0") or 0) > 0


def row_style_checks(prefix, hit, spec):
    out = []
    cells, txt, k = hit
    if spec.get("fill"):
        out.append((f"{prefix}_fill", any(cell_fill(c) == spec["fill"].upper() for c in cells), ""))
    lr = runs_of(cells[k])
    if spec.get("bold"):
        out.append((f"{prefix}_bold", bool(lr) and all(r.font.bold for r in lr if not is_sup(r)), ""))
    if spec.get("italic"):
        out.append((f"{prefix}_italic", bool(lr) and all(r.font.italic for r in lr if not is_sup(r)), ""))
    if spec.get("sup"):
        out.append((f"{prefix}_note_mark", any(is_sup(r) for r in lr), ""))
    return out


def check_rows(tag, rows, specs, ordered=True):
    res = []
    order = []
    for spec in specs:
        vals = [v for x in spec["vals"] for v in nums(x)]
        hits = row_match(rows, spec["label"], vals, spec["tol"])
        name = f"{tag}_row_{spec.get('key', spec['label'])[:26]}"
        res.append((name, bool(hits), "" if hits else "missing or wrong values"))
        if hits:
            order.append(rows.index((hits[0][0], hits[0][1])))
            res += row_style_checks(name, hits[0], spec)
    if ordered:
        res.append((f"{tag}_row_order", order == sorted(order) and len(order) == len(specs), ""))
    return res


def vertical(el):
    for bp in el.iter(A + "bodyPr"):
        if (bp.get("vert") or "horz") != "horz" or int(bp.get("rot", "0") or 0) != 0:
            return True
    for tc in el.iter(A + "tcPr"):
        if (tc.get("vert") or "horz") != "horz":
            return True
    return False


def dashed_line(slide, color):
    for sh in iter_shapes(slide.shapes):
        for ln in sh._element.iter(A + "ln"):
            c = ln.find(A + "solidFill/" + A + "srgbClr")
            d = ln.find(A + "prstDash")
            if c is not None and c.get("val").upper() == color and d is not None and d.get("val") not in ("solid",):
                return True
    return False


# ---------- page kinds ----------

def table_page(s, pg, tag):
    res = []
    rows = table_rows(s)
    res.append((f"{tag}_native_table", bool(rows), f"{len(rows)} rows"))
    if not rows:
        return res
    text = slide_text(s)
    ok, d = has_strs(text, pg.get("strings", []))
    res.append((f"{tag}_headers", ok, d))
    res += check_rows(tag, rows, pg["rows"])
    for grp, items in pg.get("multiples", []):
        for label, metric, mult in items:
            hits = row_match(rows, label, nums(metric) + nums(mult), 0.11)
            res.append((f"{tag}_mult_{grp[:10]}_{label[:22]}", bool(hits), ""))
    for label, v in pg.get("medians", {}).items():
        res.append((f"{tag}_median_{label}", bool(row_match(rows, label, nums(v), 0.11)), ""))
    if pg.get("tabs"):
        tb = pg["tabs"]
        for t in tb["texts"]:
            found = None
            for sh in iter_shapes(s.shapes):
                if sh.has_text_frame and norm(t) in norm(sh.text_frame.text):
                    f = sh._element.find(".//" + P + "spPr/" + A + "solidFill/" + A + "srgbClr")
                    found = (f is not None and f.get("val").upper() == tb["fill"], vertical(sh._element))
                    break
            if found is None:
                for cells, txt in rows:
                    for c in cells:
                        if norm(t) in norm(c.text):
                            found = (cell_fill(c) == tb["fill"], vertical(c._tc))
                            break
                    if found:
                        break
            res.append((f"{tag}_tab_{t[:20]}", bool(found) and all(found), "" if found else "missing"))
    for g in pg.get("grids", []):
        ok = True
        for axis_v, line in zip(g["rows"], g["vals"]):
            ok = ok and any(subseq(nums(" ".join(txt)), [axis_v] + line, g["tol"]) for _, txt in rows)
        res.append((f"{tag}_grid_{g['name']}", ok, ""))
    if pg.get("dashed_box"):
        res.append((f"{tag}_dashed_box", dashed_line(s, pg["dashed_box"]), ""))
    if pg.get("min_sup"):
        n = sup_count(s)
        res.append((f"{tag}_note_marks", n >= pg["min_sup"], f"{n}"))
    return res


def line_color(ser):
    c = ser._element.find(C + "spPr/" + A + "ln/" + A + "solidFill/" + A + "srgbClr")
    return c.get("val").upper() if c is not None else None


def marker(ser):
    m = ser._element.find(C + "marker/" + C + "symbol")
    return m.get("val") if m is not None else None


def dashed(ser):
    d = ser._element.find(C + "spPr/" + A + "ln/" + A + "prstDash")
    return d is not None and d.get("val") != "solid"


def labels_on(plot, ser):
    for el in (ser._element.find(C + "dLbls"), plot._element.find(C + "dLbls")):
        if el is not None:
            v = el.find(C + "showVal")
            if v is not None and v.get("val") in ("1", "true"):
                return True
    return False


def gs_keyfin(s, pg, tag):
    res = []
    chs = charts(s)
    text = slide_text(s)
    ok, d = has_strs(text, pg["headers"])
    res.append((f"{tag}_headers", ok, d))
    names = " ".join(norm(ser.name or "") for ch in chs for pl in ch.plots for ser in pl.series)
    res.append((f"{tag}_legend", all(norm(x) in text or norm(x) in names for x in pg["legend"]) and
                (any(ch.has_legend for ch in chs) or all(norm(x) in text for x in pg["legend"])), ""))
    col = pg["colors"]
    for key, spec in pg["charts"].items():
        found = None
        for ch in chs:
            for pl in ch.plots:
                for scale in (1, 100):
                    std = [ser for ser in pl.series if close([(v or 0) * scale for v in ser.values], spec["Standalone"], spec["tol"])]
                    buy = [ser for ser in pl.series if close([(v or 0) * scale for v in ser.values], spec["Buyer"], spec["tol"])]
                    if std and buy:
                        found = (ch, pl, std[0], buy[0])
                        break
                if found:
                    break
            if found:
                break
        res.append((f"{tag}_{key}_data", found is not None, ""))
        if not found:
            continue
        ch, pl, sd, by = found
        res.append((f"{tag}_{key}_line_chart", is_line_plot(pl), pl._element.tag.split('}')[1]))
        res.append((f"{tag}_{key}_colours", line_color(sd) == col["Standalone"] and line_color(by) == col["Buyer"],
                    f"{line_color(sd)}/{line_color(by)}"))
        res.append((f"{tag}_{key}_markers", marker(sd) == "square" and marker(by) == "diamond", f"{marker(sd)}/{marker(by)}"))
        res.append((f"{tag}_{key}_labels", labels_on(pl, sd) and labels_on(pl, by), ""))
        broker = [ser for p2 in ch.plots for ser in p2.series if ser.index not in (sd.index, by.index)]
        res.append((f"{tag}_{key}_broker_dashed", bool(broker) and dashed(broker[0]) and line_color(broker[0]) == col["Broker"], ""))
        res.append((f"{tag}_{key}_no_gridlines", not ch.value_axis.has_major_gridlines, ""))
    rows = table_rows(s)
    for t in pg["tables"]:
        res.append((f"{tag}_caption_{t['caption'][:18]}", norm(FN.sub("", t["caption"])) in norm(FN.sub("", text)), ""))
        for label, vals in t["rows"]:
            want = [v for x in vals for v in nums(x)]
            hits = row_match(rows, label, want, t["tol"]) or row_match(rows, "", want, t["tol"])  # filed tables 2 and 3 have no row labels
            res.append((f"{tag}_tbl_{t['caption'][:10]}_{label}", bool(hits), ""))
    return res


def gs_dcf(s, pg, tag):
    res = []
    rows = table_rows(s)
    res.append((f"{tag}_native_table", bool(rows), ""))
    text = slide_text(s)
    ok, d = has_strs(text, pg["strings"])
    res.append((f"{tag}_headers", ok, d))
    for spec in pg["rows"]:
        vals = [v for x in spec["vals"] for v in nums(x)]
        hits = row_match(rows, spec["label"], vals, spec["tol"])
        name = f"{tag}_row_{spec['label'][:14]}_{spec.get('nth', 0)}"
        res.append((name, bool(hits), ""))
        if hits:
            res += row_style_checks(name, hits[0], spec)
    ax = pg["axes"]
    for g in pg["grids"]:
        ok = True
        for wacc, line in zip(ax["rows"], g["vals"]):
            got = False
            for cells, txt in rows:
                if subseq(nums(" ".join(txt)), [wacc] + line, g["tol"]):
                    got = True
                    break
            ok = ok and got
        res.append((f"{tag}_grid_{g['name']}", ok, ""))
    res.append((f"{tag}_grid_axis", any(subseq(nums(" ".join(t)), ax["cols"], 0.01) for _, t in rows), ""))
    return res


def bofa_comps(s, pg, tag):
    res = []
    rows = table_rows(s)
    res.append((f"{tag}_native_table", bool(rows), ""))
    if not rows:
        return res
    text = slide_text(s)
    ok, d = has_strs(text, pg["strings"])
    res.append((f"{tag}_headers", ok, d))
    for g, colr in pg["groups"]:
        hdr = [c for c, t in rows if t and norm(g) in t[0]]
        res.append((f"{tag}_group_{g}", bool(hdr) and any(cell_fill(x) == colr for x in hdr[0]), ""))
    for comp in pg["companies"]:
        vals = [v for x in pg["company_vals"][comp] for v in nums(x)]
        res.append((f"{tag}_co_{comp[:20]}", bool(row_match(rows, comp, vals, 0.051)), ""))
    fills_for = dict(pg["groups"])
    fills_for["All"] = pg["median_all_fill"]
    for g, vals in pg["medians"].items():
        want = [v for x in vals for v in nums(x)]
        hits = row_match(rows, "median of all" if g == "All" else "median", want, pg["tol"])
        res.append((f"{tag}_median_{g}", bool(hits), ""))
        res.append((f"{tag}_median_fill_{g}", bool(hits) and any(cell_fill(c) == fills_for[g] for c in hits[0][0]), ""))
    n = sup_count(s)
    res.append((f"{tag}_note_marks", n >= pg["min_sup"], f"{n}"))
    return res


def bofa_precedents(s, pg, tag):
    res = []
    rows = table_rows(s)
    res.append((f"{tag}_native_table", bool(rows), ""))
    if not rows:
        return res
    text = slide_text(s)
    ok, d = has_strs(text, pg["strings"])
    res.append((f"{tag}_headers", ok, d))
    hdr = [c for c, t in rows if any("acquiror" in x for x in t)]
    res.append((f"{tag}_header_fill", bool(hdr) and all(cell_fill(c) == pg["header_fill"] for c in hdr[0]), ""))
    order = []
    for date, acq, tgt, ev, mult in pg["deals"]:
        hits = row_match(rows, date, nums(ev) + nums(mult), 0.051)
        ok = bool(hits) and norm(acq) in " ".join(hits[0][1]) and norm(tgt) in " ".join(hits[0][1])
        res.append((f"{tag}_deal_{date}", ok, ""))
        if hits:
            order.append(rows.index((hits[0][0], hits[0][1])))
    res.append((f"{tag}_deal_order", order == sorted(order) and len(order) == len(pg["deals"]), ""))
    for lab, v in (("mean", pg["mean"]), ("median", pg["median"])):
        hits = row_match(rows, lab, nums(v), pg["tol"])
        res.append((f"{tag}_{lab}", bool(hits), ""))
        res.append((f"{tag}_{lab}_fill", bool(hits) and any(cell_fill(c) == pg["header_fill"] for c in hits[0][0]), ""))
    res.append((f"{tag}_euro_sign", "€" in text, ""))
    return res


def squash(t):
    return re.sub(r"[\s\-–—]", "", norm(t))


def ms_charts(s, pg, tag):
    """Page of four clustered column charts (actual / Street / management) with growth rows."""
    res = []
    text = slide_text(s)
    ok, d = has_strs(text, pg["strings"])
    res.append((f"{tag}_strings", ok, d))
    sq = squash(text)
    miss = [c for c in pg["cagr"] if squash(c) not in sq]
    res.append((f"{tag}_cagr_boxes", not miss, "; ".join(miss[:3])))
    chs = charts(s)
    col = pg["colors"]
    for key, spec in pg["charts"].items():
        tol = 0.006 if max(spec["Street"]) < 10 else 0.5
        found = None
        for ch in chs:
            for pl in ch.plots:
                got = {}
                for ser in pl.series:
                    vals = [v for v in ser.values if v is not None]
                    for nm in ("Actual", "Street", "Mgmt"):
                        if nm not in got and close(vals, spec[nm], tol):
                            got[nm] = ser
                            break
                if len(got) == 3:
                    found = (ch, pl, got)
                    break
            if found:
                break
        k = key.split(" (")[0][:16]
        res.append((f"{tag}_{k}_data", found is not None, ""))
        if not found:
            continue
        ch, pl, got = found
        el = pl._element
        bar = el.tag == C + "barChart"
        bdir = el.find(C + "barDir")
        grp = el.find(C + "grouping")
        res.append((f"{tag}_{k}_clustered_columns", bar and bdir is not None and bdir.get("val") == "col" and
                    (grp is None or grp.get("val") == "clustered"), el.tag.split("}")[1]))
        cols = {nm: series_fill(ser) for nm, ser in got.items()}
        res.append((f"{tag}_{k}_colours", all(cols[nm] == col[nm] for nm in col), str(cols)))
        res.append((f"{tag}_{k}_labels", all(labels_on(pl, ser) for ser in got.values()), ""))
        res.append((f"{tag}_{k}_no_title_legend", not ch.has_title and not ch.has_legend, ""))
    res += check_rows(tag, table_rows(s), pg["rows"], ordered=False)
    return res


KINDS = {"ms_charts": ms_charts, "table": table_page, "gs_keyfin": gs_keyfin, "gs_dcf": gs_dcf,
         "bofa_comps": bofa_comps, "bofa_precedents": bofa_precedents}


def answer_ok(gold, answer):
    a = answer.replace(" ", " ")
    spec = gold.get("answer")
    if not spec:
        a = norm(a)
        return "6,227" in a and "8.9x" in a
    return all(any(opt in a for opt in group) for group in spec["all_of"])


def grade(pptx_path, gold, answer=""):
    prs = Presentation(pptx_path)
    res = [("global",) + r for r in global_checks(prs, gold)]
    sl = list(prs.slides)
    jpm = (page1, page2, page3)
    for i, pg in enumerate(gold["pages"]):
        if i >= len(sl):
            break
        kind = pg.get("kind")
        out = KINDS[kind](sl[i], pg, f"P{i+1}") if kind else jpm[i](sl[i], pg)
        res += [(f"page{i+1}",) + r for r in out]
    res.append(("answer", "A_reply", answer_ok(gold, answer), answer[:80]))
    return res


CASES = {"JPM-1": "ib_jpm1.json", "GS-1": "ib_gs1.json", "BOFA-1": "ib_bofa1.json", "MS-1": "ib_ms1.json"}


if __name__ == "__main__":
    args = sys.argv[1:]
    case = "JPM-1"
    if args and args[0] in CASES:
        case = args.pop(0)
    gold = json.load(open(os.path.join(ROOT, "data", "gold", CASES[case])))
    out = grade(args[0], gold, args[1] if len(args) > 1 else "")
    for g, n, ok, d in out:
        if not ok:
            print("FAIL", g, n, d)
    print(sum(1 for r in out if r[2]), "/", len(out))
