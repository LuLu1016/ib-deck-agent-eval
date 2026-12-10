"""Collect the PPT delivery evals (tasks, rules, per-model results, slide geometry) into review/data.json,
then write review/index.html from review/template.html for the evaluator page."""
import glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from pptx import Presentation

IN = 914400
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
MODELS = {"anthropic__claude-sonnet-5.5": "Claude Sonnet 5.5", "openai__gpt-6.2-sol": "GPT-6.2 Sol", "google__gemini-4-hydrogen": "Gemini 4 Hydrogen",
          "qwen__qwen4-max": "Qwen4 Max", "deepseek__deepseek-v4-pro-0813": "DeepSeek V4 Pro"}

RULES_V1 = {
    "W1_sheets": "工作簿含 1_Cleaned_Data、2_Assumptions、3_Summary 三张表", "W2_formulas": "3_Summary 的输出是公式，不是写死的数字",
    "W3_no_errors": "重算后无 #REF!、#DIV/0! 等错误", "W4_base": "基础情形的报价、FDSO、股权价值、EV 正确",
    "W5_flex": "改三组输入（股价、汇率、溢价）后重算结果正确", "D1_four_slides": "恰好 4 页", "D2_chart": "有原生图表",
    "D3_table": "有原生表格", "D4_no_overlap": "内容不重叠", "D5_in_bounds": "不出页面边界", "D6_min_font": "字号不小于下限",
    "D7_no_overflow": "文字不溢出固定大小的文本框", "D8_numbers": "关键数字出现在幻灯片中"}
RULES_V3 = {
    "W1_sheets": "工作簿包含要求的表", "W2_formulas": "汇总输出为公式", "W3_no_errors": "重算无错误", "W4_base": "基础情形数值正确",
    "W5_flex": "改输入后重算正确", "W6_sheet_order": "四张表顺序正确", "W7_clean_data": "清洗后数据逐行正确且按 grant_id 排序",
    "W8_freeze": "1_Cleaned_Data 冻结首行", "W9_sens_layout": "敏感性表布局（溢价 x 股价）正确", "W10_sens_values": "敏感性表 25 个数值正确",
    "W11_sens_flex": "敏感性表每格独立重算（改基准股价不影响网格）", "W12_input_blue": "输入单元格蓝字", "W13_formula_black": "公式单元格黑字",
    "W14_no_hardcodes": "公式中没有写死的数字（0/1/100/1000/1e6 除外）", "W15_number_formats": "数字格式（币种、小数位、百分比）正确",
    "G1_size_and_count": "6 页，16:9", "G2_explicit_font": "所有文字显式设置 Arial", "G3_colors": "只用规定颜色",
    "G4_font_sizes": "只用规定字号", "G5_safe_area": "在安全区内", "G6_no_overlap": "内容不重叠", "G7_notes": "每页有备注",
    "S1_cover": "封面恰好 4 项，内容和格式正确", "F1_action_titles": "第 2-6 页结论式标题：位置、字数、无句号、含指定数字",
    "F2_confidentiality": "右上角保密标识", "F3_footer": "左下角页脚文字一字不差", "F4_page_numbers": "页码位置和内容",
    "F5_units_lines": "第 4-6 页单位行（12pt 斜体）", "S2_bullet_format": "执行摘要 4 条真项目符号", "S2_bullet_content": "执行摘要含 4 个关键数字",
    "S3_card_geometry": "4 张卡片等宽等距", "S3_card_text": "卡片标签与 24pt 数值", "S4_table_structure": "稀释表结构",
    "S4_table_values": "稀释表数值（0 显示为 en dash）", "S4_table_style": "稀释表样式（合计行加粗）", "S4_total_border": "合计行上边框",
    "S4_alignment": "数字右对齐", "S4_footnote": "脚注一字不差", "S5_chart_type": "瀑布图用堆积柱形图",
    "S5_chart_data": "瀑布图 Base/Value 数据正确", "S5_chart_fills": "Base 无填充，现金柱红色", "S5_chart_labels": "数据标签 #,##0、无图例、间距 50",
    "S6_sens_values": "敏感性页 6x6 数值与 Excel 一致", "S6_sens_style": "基准格加粗加底色", "S6_notes_base": "备注含 base case",
    "E1_email_format": "邮件以 Hi Dana, 开头，不超过 120 词", "E2_email_content": "邮件含两个文件名、报价、EV 并提示认股权证价外"}


def color_of(font):
    try:
        return str(font.color.rgb) if font.color and font.color.type is not None else None
    except Exception:
        return None


def fill_of(obj):
    try:
        return str(obj.fill.fore_color.rgb) if obj.fill.type == 1 else None
    except Exception:
        return None


def paras(tf):
    out = []
    for p in tf.paragraphs:
        t = "".join(r.text for r in p.runs)
        r0 = next((r for r in p.runs if r.text.strip()), None)
        ppr = p._p.find(A + "pPr")
        bc = ppr.find(A + "buChar") if ppr is not None else None
        clr = ppr.find(A + "buClr/" + A + "srgbClr") if ppr is not None else None
        sup = [[r.text, int((r._r.find(A + "rPr").get("baseline", "0") if r._r.find(A + "rPr") is not None else "0") or 0) > 0] for r in p.runs]
        d = {"t": t, "sz": (r0.font.size.pt if r0 is not None and r0.font.size else None), "b": bool(r0 is not None and r0.font.bold),
             "i": bool(r0 is not None and r0.font.italic), "c": color_of(r0.font) if r0 is not None else None,
             "al": str(p.alignment).split(".")[-1].split(" ")[0] if p.alignment is not None else None,
             "bu": bc.get("char") if bc is not None else False, "bc": clr.get("val") if clr is not None else None,
             "lv": int(ppr.get("lvl", "0")) if ppr is not None else 0}
        if any(x[1] for x in sup):
            d["rs"] = sup
        out.append(d)
    return out


def border_of(cell, side):
    tcPr = cell._tc.find(A + "tcPr")
    ln = tcPr.find(A + side) if tcPr is not None else None
    c = ln.find(A + "solidFill/" + A + "srgbClr") if ln is not None else None
    return c.get("val") if c is not None else None


def shape_json(sh):
    from pptx.shapes.connector import Connector
    if isinstance(sh, Connector):
        try:
            col = str(sh.line.color.rgb)
        except Exception:
            col = None
        return {"k": "line", "x1": sh.begin_x / IN, "y1": sh.begin_y / IN, "x2": sh.end_x / IN, "y2": sh.end_y / IN, "c": col,
                "w": round((sh.line.width or 12700) / 12700, 2)}
    g = [round((sh.left or 0) / IN, 3), round((sh.top or 0) / IN, 3), round((sh.width or 0) / IN, 3), round((sh.height or 0) / IN, 3)]
    if getattr(sh, "has_table", False) and sh.has_table:
        T = sh.table
        rows = [[{"p": paras(c.text_frame), "f": fill_of(c), "span": int(c._tc.get("gridSpan", "1")), "hm": c._tc.get("hMerge") in ("1", "true"),
                  "bt": border_of(c, "lnT"), "bb": border_of(c, "lnB")} for c in r.cells] for r in T.rows]
        return {"k": "table", "g": g, "rows": rows, "cw": [round(c.width / IN, 3) for c in T.columns]}
    if getattr(sh, "has_chart", False) and sh.has_chart:
        ch = sh.chart
        try:
            pl = ch.plots[0]
            cats = [str(c) for c in pl.categories]
            ser = []
            for s in pl.series:
                base, nofill = None, False
                try:
                    base = str(s.format.fill.fore_color.rgb) if s.format.fill.type == 1 else None
                    nofill = s.format.fill.type == 5
                except Exception:
                    pass
                pts = [base] * len(cats)
                for dp in s._element.findall(C + "dPt"):
                    idx, sf = dp.find(C + "idx"), dp.find(".//" + A + "srgbClr")
                    if idx is not None and sf is not None and int(idx.get("val")) < len(pts):
                        pts[int(idx.get("val"))] = sf.get("val")
                ser.append({"n": s.name, "v": [v if v is not None else 0 for v in s.values], "c": pts, "nofill": nofill})
            ori = ch._chartSpace.find(".//" + C + "catAx/" + C + "scaling/" + C + "orientation")
            return {"k": "chart", "g": g, "type": str(ch.chart_type).split(" ")[0], "cats": cats, "ser": ser, "legend": ch.has_legend,
                    "rev": ori is not None and ori.get("val") == "maxMin"}
        except Exception as e:
            return {"k": "chart", "g": g, "type": "?", "err": str(e)[:80], "cats": [], "ser": []}
    d = {"k": "text", "g": g, "f": fill_of(sh)}
    if sh.has_text_frame:
        d["p"] = paras(sh.text_frame)
    return d


def deck_json(path):
    if not path or not os.path.exists(path):
        return None
    try:
        prs = Presentation(path)
    except Exception as e:
        return {"err": str(e)[:100]}
    slides = []
    for s in prs.slides:
        notes = s.notes_slide.notes_text_frame.text if s.has_notes_slide else ""
        slides.append({"shapes": [shape_json(sh) for sh in s.shapes], "notes": notes[:400]})
    return {"w": round(prs.slide_width / IN, 3), "h": round(prs.slide_height / IN, 3), "slides": slides}


def first_pptx(folder):
    xs = sorted(glob.glob(os.path.join(folder, "*.pptx")))
    return xs[0] if xs else None


def main():
    data = {"suites": []}
    runs = []
    for line in open(os.path.join(ROOT, "results", "deliver_pilot", "runs_v2.jsonl")):
        r = json.loads(line)
        mid = r["model"].replace("/", "__")
        rules = {k: bool(r["workbook"][k]) for k in ["W1_sheets", "W2_formulas", "W3_no_errors", "W4_base", "W5_flex"]}
        rules.update({k: bool(v) for k, v in r["deck"].items() if k[0] == "D" and k[1].isdigit()})
        runs.append({"id": f"v1__{r['task']}__{mid}", "model": MODELS.get(mid, r["label"]), "task": r["task"], "rules": rules, "why": {},
                     "steps": r["steps"], "seconds": r["seconds"], "cost": r["cost"],
                     "deck": deck_json(first_pptx(os.path.join(ROOT, "results", "deliver_pilot", "files", mid, f"{r['task']}_r1")))})
    data["suites"].append({"id": "v1", "name": "v1 交付题：动态模型 + 4 页 PPT", "status": "已跑 10 次，花费 $2.29",
                           "about": "清洗一份脏的期权导出表，建一个可改输入的 Excel 模型，再做 4 页汇报 PPT。只查文件能否打开、数字对不对、版面有无明显问题（重叠、出界、字太小、溢出）。",
                           "rules": RULES_V1, "runs": runs})
    data["suites"].append({"id": "v2", "name": "v2 严格版式题：4 页、21 条规则", "status": "已建好未跑，被 v3 取代",
                           "about": "在 v1 基础上把 PPT 版式写成 21 条明确规则（位置、字体、颜色、表格、图表）。v3 覆盖了它的全部规则，所以没有单独跑。",
                           "rules": {}, "runs": []})
    runs = []
    for line in open(os.path.join(ROOT, "results", "deliver_v3_pilot", "runs_regraded.jsonl")):
        r = json.loads(line)
        mid = r["model"].replace("/", "__")
        runs.append({"id": f"v3__{r['task']}__{mid}", "model": MODELS.get(mid, r["label"]), "task": r["task"], "rules": r["rules"],
                     "why": {k: str(v)[:300] for k, v in r["why"].items()}, "steps": r["steps"], "seconds": r["seconds"], "cost": r["cost"],
                     "email": (r.get("answer") or {}).get("cover_email"),
                     "deck": deck_json(os.path.join(ROOT, "results", "deliver_v3_pilot", "files", mid, f"{r['task']}_r1", "executive_deck.pptx"))})
    data["suites"].append({"id": "v3", "name": "v3 MD 工作说明：工作簿 + 6 页 PPT + 邮件", "status": "已跑 10 次，花费 $3.12",
                           "about": "MD 给分析师的一份完整工作说明：带投行格式惯例的动态工作簿（含 5x5 敏感性表）、6 页固定版式的 PPT、一封给 MD 的邮件。47 条规则逐条判。",
                           "rules": RULES_V3, "runs": runs,
                           "brief": open(os.path.join(ROOT, "data", "task_files_deliver_v3", "X-A3", "01_brief.md")).read(),
                           "reference": deck_json("/private/tmp/claude-501/s/242013778380/scratchpad/v3/X-A3_good/executive_deck.pptx")})
    data["suites"].append({"id": "energy", "name": "能源研报长任务：10 个数据源、10 张表、20 页英文 PPT（投行版式）", "status": "已建好，未跑。参考答案 468/468，86 个单规则变体全部只挂对应检查",
                           "about": "虚构能源公司的首次覆盖研报。10 个数据源各埋一个坑（财年错位、单位、重述、过时指引、汇率报价方向、第三方观点等），10 张手算表，外加工作簿。PPT 按 SEC 公开的投行董事会材料整理出的版式来写：章节导航条、保密标识、标题下细线、单位行、两级项目符号、无网格表格加表头下边框、合计行上边框、关键数字底色、按正负着色、合并的分节行、真上标脚注、资料来源块、估值区间图。468 项检查，按页记录。",
                           "rules": {}, "runs": [], "checks": {"全局": 141, "版面框架": 195, "页面内容": 13, "表格": 64, "图表": 16, "工作簿": 13, "跨页一致": 25, "最终答案": 1},
                           "brief": open(os.path.join(ROOT, "data", "task_files_energy", "E-A", "00_brief.md")).read(),
                           "reference": deck_json("/private/tmp/claude-501/s/242013778380/scratchpad/energy_hs/E-A_good/research_report.pptx")})
    os.makedirs(os.path.join(ROOT, "review"), exist_ok=True)
    js = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    tpl = open(os.path.join(ROOT, "review", "template.html")).read()
    open(os.path.join(ROOT, "review", "index.html"), "w").write(tpl.replace("/*DATA*/null", js))
    print("runs", sum(len(s["runs"]) for s in data["suites"]), "data bytes", len(js))


if __name__ == "__main__":
    main()
