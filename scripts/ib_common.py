"""Shared pieces for the real-deck cases: a house template builder and file writers.

Each case describes its house style as a dict (fonts, title and subtitle styles, rules,
footer, marking); build_template turns it into a template.pptx with named layouts whose
placeholders carry that style in their list styles, so slides inherit it.
No logos or bank names go into any template.
"""
import csv
import os
import re

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
NS = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
EMU = lambda v: str(int(v * 914400))


def set_lst(ph, size, color, font, bold=True, italic=False, anchor="t", algn="l"):
    """Write the placeholder's list style so slides inherit it."""
    txBody = ph.text_frame._txBody
    old = txBody.find(A + "lstStyle")
    new = etree.Element(A + "lstStyle")
    lvl = etree.SubElement(new, A + "lvl1pPr", marL="0", indent="0", algn=algn)
    etree.SubElement(lvl, A + "buNone")
    d = etree.SubElement(lvl, A + "defRPr", sz=str(int(size * 100)), b="1" if bold else "0",
                         i="1" if italic else "0", cap="none", baseline="0")
    etree.SubElement(etree.SubElement(d, A + "solidFill"), A + "srgbClr").set("val", color)
    etree.SubElement(d, A + "latin").set("typeface", font)
    if old is not None:
        txBody.replace(old, new)
    else:
        txBody.insert(1, new)
    bp = txBody.find(A + "bodyPr")
    bp.set("anchor", anchor)
    bp.set("wrap", "square")
    for k in ("lIns", "tIns", "rIns", "bIns"):
        bp.set(k, "0")
    for c in list(bp):
        bp.remove(c)
    etree.SubElement(bp, A + "normAutofit")
    # clear any text left in the layout placeholder's paragraphs
    for p in ph.text_frame.paragraphs[1:]:
        p._p.getparent().remove(p._p)


def place(ph, x, y, w, h):
    ph.left, ph.top, ph.width, ph.height = Inches(x), Inches(y), Inches(w), Inches(h)


def add_line(spTree, x, y, w, color, width_pt=0.75, sid=90, name="Rule"):
    spTree.append(etree.fromstring(
        f'<p:cxnSp {NS}><p:nvCxnSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvCxnSpPr/><p:nvPr userDrawn="1"/></p:nvCxnSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{EMU(x)}" y="{EMU(y)}"/><a:ext cx="{EMU(w)}" cy="0"/></a:xfrm>'
        '<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
        f'<a:ln w="{int(width_pt * 12700)}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln></p:spPr></p:cxnSp>'))


def add_vline(spTree, x, y, h, color, width_pt=0.75, sid=95, name="Rule"):
    spTree.append(etree.fromstring(
        f'<p:cxnSp {NS}><p:nvCxnSpPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvCxnSpPr/><p:nvPr userDrawn="1"/></p:nvCxnSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{EMU(x)}" y="{EMU(y)}"/><a:ext cx="0" cy="{EMU(h)}"/></a:xfrm>'
        '<a:prstGeom prst="line"><a:avLst/></a:prstGeom>'
        f'<a:ln w="{int(width_pt * 12700)}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:ln></p:spPr></p:cxnSp>'))


def add_band(spTree, x, y, w, h, fill, text, size, color, font, sid=96):
    spTree.append(etree.fromstring(
        f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="Section Band"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{EMU(x)}" y="{EMU(y)}"/><a:ext cx="{EMU(w)}" cy="{EMU(h)}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val="{fill}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>'
        f'<p:txBody><a:bodyPr wrap="square" lIns="{EMU(0.08)}" tIns="0" rIns="0" bIns="0" anchor="ctr"/><a:lstStyle/>'
        f'<a:p><a:pPr algn="l"/><a:r><a:rPr lang="en-US" sz="{int(size * 100)}" b="1">'
        f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="{font}"/></a:rPr>'
        f'<a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>'))


def add_label(spTree, x, y, w, h, text, size, color, font, bold=True, algn="r", sid=91):
    spTree.append(etree.fromstring(
        f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{sid}" name="Marking"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{EMU(x)}" y="{EMU(y)}"/><a:ext cx="{EMU(w)}" cy="{EMU(h)}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
        '<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0"/><a:lstStyle/>'
        f'<a:p><a:pPr algn="{algn}"/><a:r><a:rPr lang="en-US" sz="{int(size * 100)}" b="{1 if bold else 0}">'
        f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="{font}"/></a:rPr>'
        f'<a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>'))


def build_template(path, st):
    """st: house style dict. Keys: font, title_font, title{size,color,bold}, layouts{name: spec},
    slide_number{x,y,w,h,size,algn}, footer (optional) {x,y,w,h,size,color}, rules [(x,y,w,color,pt)],
    marking (optional) {text,x,y,w,h,size,color}."""
    prs = Presentation()
    master = prs.slide_master
    theme = [r for r in master.part.rels.values() if r.reltype.endswith("/theme")][0].target_part
    x = theme.blob.decode()
    x = re.sub(r'(<a:majorFont><a:latin typeface=")[^"]+', r"\g<1>" + st["title_font"], x)
    x = re.sub(r'(<a:minorFont><a:latin typeface=")[^"]+', r"\g<1>" + st["font"], x)
    x = re.sub(r'name="Office Theme"', 'name="House"', x, count=1)
    theme._blob = x.encode()

    t = st["title"]
    tstyle = master._element.find(".//" + P + "titleStyle/" + A + "lvl1pPr")
    tstyle.set("algn", "l")
    d = tstyle.find(A + "defRPr")
    d.set("sz", str(int(t["size"] * 100))); d.set("b", "1" if t["bold"] else "0")
    for c in list(d):
        d.remove(c)
    etree.SubElement(etree.SubElement(d, A + "solidFill"), A + "srgbClr").set("val", t["color"])
    etree.SubElement(d, A + "latin").set("typeface", st["title_font"])
    for lvl in master._element.find(".//" + P + "bodyStyle"):
        dr = lvl.find(A + "defRPr")
        if dr is not None:
            dr.set("sz", "1000")

    # keep Title Only (index 5) and Section Header (index 2); rename per the case
    wanted = st["layouts"]                       # e.g. {"Title Only": {...}, "Title and Subtitle": {...}}
    src_for = {name: ("Section Header" if spec.get("subtitle") else "Title Only") for name, spec in wanted.items()}
    lst = master._element.find(P + "sldLayoutIdLst")
    keep_src = set(src_for.values())
    for el, layout in zip(list(lst), list(prs.slide_layouts)):
        if layout.name not in keep_src:
            master.part.drop_rel(el.get(R + "id"))
            lst.remove(el)
    by_src = {l.name: l for l in prs.slide_layouts}
    for name, spec in wanted.items():
        layout = by_src[src_for[name]]
        layout.name = name
        sn = st["slide_number"]
        ft = st.get("footer")
        for ph in list(layout.placeholders):
            idx = ph.placeholder_format.idx
            if idx == 10 or (idx == 11 and not ft):
                ph._element.getparent().remove(ph._element)
            elif idx == 11:
                place(ph, ft["x"], ft["y"], ft["w"], ft["h"])
                set_lst(ph, ft["size"], ft["color"], st["font"], bold=False, anchor="ctr")
            elif idx == 12:
                place(ph, sn["x"], sn["y"], sn["w"], sn["h"])
                set_lst(ph, sn["size"], sn.get("color", "000000"), st["font"], bold=False, anchor="ctr", algn=sn["algn"])
        title = [p for p in layout.placeholders if p.placeholder_format.idx == 0][0]
        place(title, *spec["title_box"])
        set_lst(title, t["size"], t["color"], st["title_font"], bold=t["bold"], anchor=spec.get("title_anchor", "t"))
        if spec.get("subtitle"):
            s = spec["subtitle"]
            sub = [p for p in layout.placeholders if p.placeholder_format.idx == 1][0]
            place(sub, *s["box"])
            set_lst(sub, s["size"], s["color"], st["font"], bold=s.get("bold", True))
        sid = 90
        for (rx, ry, rw, rc, rpt) in st.get("rules", []):
            add_line(layout.shapes._spTree, rx, ry, rw, rc, rpt, sid=sid); sid += 1
        for k, extra in enumerate(spec.get("shapes", [])):   # per-layout lines, bands and labels
            kind = extra["type"]
            if kind == "vline":
                add_vline(layout.shapes._spTree, extra["x"], extra["y"], extra["h"], extra["color"], extra.get("pt", 0.75), sid=100 + k)
            elif kind == "band":
                add_band(layout.shapes._spTree, extra["x"], extra["y"], extra["w"], extra["h"], extra["fill"], extra["text"],
                         extra["size"], extra["color"], st["font"], sid=100 + k)
            elif kind == "label":
                add_label(layout.shapes._spTree, extra["x"], extra["y"], extra["w"], extra["h"], extra["text"], extra["size"],
                          extra["color"], st["font"], bold=extra.get("bold", True), algn=extra.get("algn", "l"), sid=100 + k)
        m = st.get("marking")
        if m:
            add_label(layout.shapes._spTree, m["x"], m["y"], m["w"], m["h"], m["text"], m["size"], m["color"], st["font"], sid=sid)
    for ph in master.placeholders:
        if ph.placeholder_format.idx == 12:
            sn = st["slide_number"]
            place(ph, sn["x"], sn["y"], sn["w"], sn["h"])
    prs.save(path)


def write_csv(out, name, header, rows):
    with open(os.path.join(out, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def write_text(out, name, text):
    with open(os.path.join(out, name), "w") as f:
        f.write(text)
