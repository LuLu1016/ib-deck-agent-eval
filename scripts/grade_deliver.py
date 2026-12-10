"""Code-only grader for the delivery task (valuation_model.xlsx + executive_deck.pptx).

Workbook checks
  W1 sheets present; W2 every 3_Summary output cell is a formula; W3 no Excel error values after recalculation;
  W4 base outputs match gold after recalculation (0.1% relative); W5 each flex scenario (input changed in 2_Assumptions,
  workbook recalculated from scratch) matches the solver's numbers for that scenario.
Deck checks
  D1 exactly 4 slides; D2 a native chart; D3 a table; D4 no two content shapes overlap (text, table, chart, picture; empty decoration such as cards and backgrounds may sit behind); D5 nothing beyond the slide;
  D6 no explicit font below 10 pt; D7 no text overflow in fixed-size boxes (estimate); auto-growing boxes are checked at their grown size for D4/D5; D8 slide 2 states offer price, FDSO, equity value, EV
  matching the gold (0.5%; $M or $B accepted).
Recalculation uses the `formulas` package; when it cannot evaluate a workbook the run is marked recalc_error for hand review.
"""
import math, os, re, shutil, tempfile, warnings

warnings.filterwarnings("ignore")
EMU_PT = 12700
REL_TOL = 0.001
ERR_VALUES = ("#REF!", "#VALUE!", "#NAME?", "#DIV/0!", "#N/A", "#NUM!", "#NULL!")


def patch_for_formulas(path):
    """Work around a bug in the `formulas` package: it evaluates the double unary --(boolean array) as 0, while Excel
    gives 1/0 per element (found in the v3 pilot audit). --(x) is rewritten as 1*(x), which Excel evaluates identically.
    The patched copy replaces the file at `path` (always a temporary copy made by the grader)."""
    import openpyxl
    wb = openpyxl.load_workbook(path)
    n = 0
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("=") and "--" in c.value:
                    c.value = c.value.replace("--(", "1*(").replace("--", "1*")
                    n += 1
    if n:
        wb.save(path)
    return n


def recalc(path):
    """Return {(sheet_upper, cell): value} for every computed cell. `path` must be a temporary copy."""
    import formulas
    patch_for_formulas(path)
    xl = formulas.ExcelModel().loads(path).finish()
    sol = xl.calculate()
    out = {}
    for k, v in sol.items():
        m = re.match(r"'?\[[^\]]+\]([^'!]+)'?!([A-Z]+\d+)$", k)
        if not m:
            continue
        try:
            val = v.value[0, 0]
        except Exception:
            val = v
        out[(m.group(1).upper(), m.group(2))] = val
    return out


def close(a, b, tol=REL_TOL):
    try:
        a = float(a)
    except (TypeError, ValueError):
        return False
    return abs(a - b) <= max(tol * abs(b), 1e-6)


def grade_workbook(path, task):
    import openpyxl
    r = {"W1_sheets": False, "W2_formulas": False, "W3_no_errors": False, "W4_base": False, "W5_flex": False,
         "hardcoded_cells": [], "base_wrong": [], "flex_wrong": [], "recalc_error": None}
    if not os.path.exists(path):
        r["missing"] = True
        return r
    wb = openpyxl.load_workbook(path, data_only=False)
    names = {n.lower(): n for n in wb.sheetnames}
    need = ["1_cleaned_data", "2_assumptions", "3_summary"]
    r["W1_sheets"] = all(n in names for n in need)
    if not r["W1_sheets"]:
        return r
    summ, assum = wb[names["3_summary"]], wb[names["2_assumptions"]]
    oc, ac = task["output_cells"], task["assump_cells"]
    r["hardcoded_cells"] = [c for c in oc.values() if not (isinstance(summ[c].value, str) and summ[c].value.startswith("="))]
    r["W2_formulas"] = not r["hardcoded_cells"]
    tmp = tempfile.mkdtemp()
    try:
        base_path = os.path.join(tmp, "valuation_model.xlsx")
        shutil.copy(path, base_path)
        vals = recalc(base_path)
        errs = [k for k, v in vals.items() if isinstance(v, str) and v.strip() in ERR_VALUES]
        r["W3_no_errors"] = not errs
        r["error_cells"] = errs[:10]
        S = names["3_summary"].upper()
        r["base_wrong"] = [k for k, c in oc.items() if not close(vals.get((S, c)), task["gold"][k])]
        r["W4_base"] = not r["base_wrong"]
        flex_ok = True
        for fx in task["flex"]:
            wb2 = openpyxl.load_workbook(path, data_only=False)
            a2 = wb2[names["2_assumptions"]]
            for key, v in fx["change"].items():
                a2[ac[key]] = v
            p2 = os.path.join(tmp, f"flex_{fx['name']}.xlsx")
            wb2.save(p2)
            v2 = recalc(p2)
            wrong = [k for k, c in oc.items() if not close(v2.get((S, c)), fx["gold"][k])]
            if wrong:
                flex_ok = False
                r["flex_wrong"].append({fx["name"]: wrong})
        r["W5_flex"] = flex_ok
    except Exception as e:  # formulas could not evaluate something
        r["recalc_error"] = f"{type(e).__name__}: {str(e)[:200]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return r


def text_need_pt(sh):
    """Estimated height (pt) the text needs: wrapped lines x 1.2 line height plus default insets."""
    w_pt = sh.width / EMU_PT - 14
    need = 0.0
    for p in sh.text_frame.paragraphs:
        sizes = [run.font.size.pt for run in p.runs if run.font.size] or ([p.font.size.pt] if p.font.size else [18.0])
        size = max(sizes)
        chars = len("".join(run.text for run in p.runs)) or 1
        need += max(1, math.ceil(chars * size * 0.5 / max(w_pt, 1))) * size * 1.2
    return need + 7


def auto_grows(sh):
    from pptx.enum.text import MSO_AUTO_SIZE
    return sh.text_frame.auto_size == MSO_AUTO_SIZE.SHAPE_TO_FIT_TEXT


def is_content(sh):
    """Shapes that carry content. Empty filled rectangles and lines are decoration (cards, backgrounds, rules)."""
    if getattr(sh, "has_chart", False) and sh.has_chart or getattr(sh, "has_table", False) and sh.has_table:
        return True
    if sh.shape_type is not None and "PICTURE" in str(sh.shape_type):
        return True
    return sh.has_text_frame and bool(sh.text_frame.text.strip())


def fonts(sh):
    out = []
    if sh.has_text_frame:
        for p in sh.text_frame.paragraphs:
            out += [run.font.size.pt for run in p.runs if run.font.size]
    if getattr(sh, "has_table", False) and sh.has_table:
        for row in sh.table.rows:
            for cell in row.cells:
                for p in cell.text_frame.paragraphs:
                    out += [run.font.size.pt for run in p.runs if run.font.size]
    return out


def numbers_in(text):
    return [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", text)]


def grade_deck(path, task):
    from pptx import Presentation
    r = {k: False for k in ["D1_four_slides", "D2_chart", "D3_table", "D4_no_overlap", "D5_in_bounds", "D6_min_font",
                            "D7_no_overflow", "D8_numbers"]}
    r.update(overlaps=[], out_of_bounds=[], small_fonts=[], overflow=[], numbers_missing=[])
    if not os.path.exists(path):
        r["missing"] = True
        return r
    prs = Presentation(path)
    W, H = prs.slide_width, prs.slide_height
    slides = list(prs.slides)
    r["D1_four_slides"] = len(slides) == 4
    r["D2_chart"] = any(getattr(sh, "has_chart", False) and sh.has_chart for s in slides for sh in s.shapes)
    r["D3_table"] = any(getattr(sh, "has_table", False) and sh.has_table for s in slides for sh in s.shapes)
    for i, s in enumerate(slides, 1):
        boxes = []
        for sh in s.shapes:
            if sh.width is None or sh.left is None:
                continue
            if sh.left < 0 or sh.top < 0 or sh.left + sh.width > W + EMU_PT or sh.top + sh.height > H + EMU_PT:
                r["out_of_bounds"].append(f"s{i}:{sh.name}")
            r["small_fonts"] += [f"s{i}:{sh.name}:{f}" for f in fonts(sh) if f < 10]
            if not is_content(sh):
                continue
            h = sh.height
            if sh.has_text_frame and sh.text_frame.text.strip():
                need = text_need_pt(sh) * EMU_PT
                if auto_grows(sh):
                    h = max(h, int(need))          # PowerPoint grows the box; check the grown box below
                    if sh.top + h > H + EMU_PT:
                        r["out_of_bounds"].append(f"s{i}:{sh.name}(grown)")
                elif need > sh.height * 1.15:
                    r["overflow"].append(f"s{i}:{sh.name}")
            boxes.append((sh.name, sh.left, sh.top, sh.left + sh.width, sh.top + h))
        for a in range(len(boxes)):
            for b in range(a + 1, len(boxes)):
                n1, l1, t1, r1, b1 = boxes[a]
                n2, l2, t2, r2, b2 = boxes[b]
                ix, iy = min(r1, r2) - max(l1, l2), min(b1, b2) - max(t1, t2)
                if ix > EMU_PT * 2 and iy > EMU_PT * 2:  # more than 2pt overlap both ways
                    r["overlaps"].append(f"s{i}:{n1}|{n2}")
    r["D4_no_overlap"] = not r["overlaps"]
    r["D5_in_bounds"] = not r["out_of_bounds"]
    r["D6_min_font"] = not r["small_fonts"]
    r["D7_no_overflow"] = not r["overflow"]
    if len(slides) >= 2:
        txt = " ".join(sh.text_frame.text for sh in slides[1].shapes if sh.has_text_frame)
        for sh in slides[1].shapes:
            if getattr(sh, "has_table", False) and sh.has_table:
                txt += " " + " ".join(c.text for row in sh.table.rows for c in row.cells)
        nums = numbers_in(txt)
        g = task["gold"]
        for k in ["offer_price", "fdso", "equity_value", "ev"]:
            ok = any(close(n, g[k], 0.005) for n in nums) or (k in ("equity_value", "ev") and any(close(n, g[k] / 1000, 0.01) for n in nums))
            if not ok:
                r["numbers_missing"].append(k)
        r["D8_numbers"] = not r["numbers_missing"]
    return r


def grade_delivery(folder, task):
    wb = grade_workbook(os.path.join(folder, "valuation_model.xlsx"), task)
    dk = grade_deck(os.path.join(folder, "executive_deck.pptx"), task)
    wkeys = [k for k in wb if k.startswith("W")]
    dkeys = [k for k in dk if k.startswith("D")]
    return {"workbook": wb, "deck": dk, "w_ok": sum(bool(wb[k]) for k in wkeys), "w_total": len(wkeys),
            "d_ok": sum(bool(dk[k]) for k in dkeys), "d_total": len(dkeys),
            "model_live": bool(wb["W2_formulas"] and wb["W4_base"] and wb["W5_flex"]),
            "deck_clean": all(dk[k] for k in dkeys),
            "strict": all(wb[k] for k in wkeys) and all(dk[k] for k in dkeys)}
