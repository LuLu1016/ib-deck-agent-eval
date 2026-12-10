"""Helpers for the test builds (not ground truth): text boxes, tables, placeholders.

A test build plays a model that follows the brief exactly, so we can check that the
grader gives full marks to it and drops exactly the right checks when one rule is broken.
"""
import copy
import csv
import os

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt, Emu

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
NO_STYLE = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"


class Ctx:
    """Per-build settings: body font and the active mutations."""
    def __init__(self, font, mut=()):
        self.font = font
        self.mut = set(mut)


def rgb(h):
    return RGBColor.from_string(h)


def read_csv(pack, name):
    with open(os.path.join(pack, name)) as f:
        return list(csv.DictReader(f))


def runs_into(p, runs, ctx, size, color, bold, italic):
    for text, o in runs:
        r = p.add_run(); r.text = text
        f = r.font
        f.name = o.get("font", ctx.font)
        f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold); f.italic = o.get("italic", italic)
        f.color.rgb = rgb(o.get("color", color))
        if o.get("underline"):
            f.underline = True
        if o.get("sup"):
            r._r.get_or_add_rPr().set("baseline", "30000")


def norm_paras(runs):
    if isinstance(runs, str):
        return [[(runs, {})]]
    if runs and isinstance(runs[0], tuple):
        return [runs]
    return runs


def tb(s, ctx, x, y, w, h, runs, size=8, color="000000", bold=False, italic=False, align=PP_ALIGN.LEFT,
       anchor=MSO_ANCHOR.TOP, fill=None, line=None, dash=False, vert=False, shape=None):
    if shape:
        box = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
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
    if vert:
        tf._txBody.find(qn("a:bodyPr")).set("vert", "vert270")
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for k in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, k, Emu(18288))
    for i, para in enumerate(norm_paras(runs)):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        runs_into(p, para, ctx, size, color, bold, italic)
    return box


def copy_placeholder(s, idx, text=None, slidenum=False, font="Arial", size=None):
    for ph in s.slide_layout.placeholders:
        if ph.placeholder_format.idx == idx:
            el = copy.deepcopy(ph._element)
            txBody = el.find(".//{http://schemas.openxmlformats.org/presentationml/2006/main}txBody")
            for p in list(txBody.findall(A + "p")):
                txBody.remove(p)
            p = etree.SubElement(txBody, A + "p")
            if slidenum:
                r = etree.SubElement(p, A + "fld", id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", type="slidenum")
            else:
                r = etree.SubElement(p, A + "r")
            rp = etree.SubElement(r, A + "rPr", lang="en-US")
            if size:
                rp.set("sz", str(int(size * 100)))
            etree.SubElement(rp, A + "latin", typeface=font)
            etree.SubElement(r, A + "t").text = "‹#›" if slidenum else text
            s.shapes._spTree.append(el)
            return el


def border(cell, side, color="A6A6A6", pt=0.5, dash=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tag = {"top": "lnT", "bottom": "lnB", "left": "lnL", "right": "lnR"}[side]
    old = tcPr.find(A + tag)
    if old is not None:
        tcPr.remove(old)
    ln = etree.Element(A + tag, w=str(int(pt * 12700)))
    etree.SubElement(etree.SubElement(ln, A + "solidFill"), A + "srgbClr").set("val", color)
    if dash:
        etree.SubElement(ln, A + "prstDash").set("val", dash)
    # schema order inside tcPr: lnL, lnR, lnT, lnB, ..., fill
    order = ["lnL", "lnR", "lnT", "lnB"]
    pos = 0
    for i, ch in enumerate(list(tcPr)):
        nm = ch.tag.split("}")[1]
        if nm in order and order.index(nm) < order.index(tag):
            pos = i + 1
    tcPr.insert(pos, ln)


def no_border(cell):
    for side in ("left", "right", "top", "bottom"):
        tcPr = cell._tc.get_or_add_tcPr()
        tag = {"top": "lnT", "bottom": "lnB", "left": "lnL", "right": "lnR"}[side]
        old = tcPr.find(A + tag)
        if old is not None:
            tcPr.remove(old)
        ln = etree.Element(A + tag, w="0")
        etree.SubElement(ln, A + "noFill")
        order = ["lnL", "lnR", "lnT", "lnB"]
        pos = 0
        for i, ch in enumerate(list(tcPr)):
            nm = ch.tag.split("}")[1]
            if nm in order and order.index(nm) < order.index(tag):
                pos = i + 1
        tcPr.insert(pos, ln)


def table(s, ctx, x, y, widths, heights, data, size=8):
    """data: rows of cells; a cell is text, or dict(t=runs, fill, bold, italic, align, color, vert, size, span)."""
    nrows, ncols = len(data), len(widths)
    gf = s.shapes.add_table(nrows, ncols, Inches(x), Inches(y), Inches(sum(widths)), Inches(sum(heights)))
    tbl = gf.table
    tblPr = tbl._tbl.tblPr
    for k in ("firstRow", "bandRow"):
        tblPr.set(k, "0")
    sid = tblPr.find(A + "tableStyleId")
    if sid is None:
        sid = etree.SubElement(tblPr, A + "tableStyleId")
    sid.text = NO_STYLE
    for j, w in enumerate(widths):
        tbl.columns[j].width = Inches(w)
    for i, h in enumerate(heights):
        tbl.rows[i].height = Inches(h)
    for i, row in enumerate(data):
        j = 0
        for spec in row:
            if spec is None:
                j += 1
                continue
            if not isinstance(spec, dict):
                spec = {"t": spec}
            cell = tbl.cell(i, j)
            span = spec.get("span", (1, 1))
            if span != (1, 1):
                cell.merge(tbl.cell(i + span[0] - 1, j + span[1] - 1))
            no_border(cell)
            cell.margin_left = cell.margin_right = Inches(0.04)
            cell.margin_top = cell.margin_bottom = Inches(0.01)
            cell.vertical_anchor = spec.get("anchor", MSO_ANCHOR.MIDDLE)
            if spec.get("vert"):
                cell._tc.get_or_add_tcPr().set("vert", "vert270")
            if spec.get("fill"):
                cell.fill.solid(); cell.fill.fore_color.rgb = rgb(spec["fill"])
            tf = cell.text_frame
            paras = norm_paras(spec.get("t", ""))
            for k, para in enumerate(paras):
                p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
                p.alignment = spec.get("align", PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT)
                runs_into(p, para, ctx, spec.get("size", size), spec.get("color", "000000"),
                          spec.get("bold", False), spec.get("italic", False))
                end = p._p.get_or_add_endParaRPr()   # empty cells otherwise fall back to 18pt and grow the row
                end.set("sz", str(int(spec.get("size", size) * 100)))
            j += 1
    for tc in tbl._tbl.iter(A + "tc"):        # untouched cells too: no 18pt default line
        for p in tc.iter(A + "p"):
            e = p.find(A + "endParaRPr")
            if e is None:
                e = etree.SubElement(p, A + "endParaRPr")
            if not e.get("sz"):
                e.set("sz", str(int(size * 100)))
    return tbl


def fmt_num(v, dec=0, dollar=False):
    s = f"{abs(v):,.{dec}f}"
    if dollar:
        s = "$" + s
    return f"({s})" if v < 0 else s


def fmt_pct(v, dec=1, space=False):
    s = f"{abs(v):.{dec}f}" + (" %" if space else "%")
    return f"({s[:-2] if space else s[:-1]})" + (" %" if space else "%") if v < 0 else s
