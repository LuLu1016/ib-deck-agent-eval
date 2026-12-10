"""Reference deliverables to check the grader can tell good from bad:
  good   live formulas + clean 4-slide deck   -> should pass everything
  fake   same numbers typed as values, deck with overlapping shapes and a 8pt footnote -> W2/W5/D4/D6 should fail
Usage: .venv/bin/python scripts/ref_deliver.py <task_id> <out_dir> good|fake
"""
import csv, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from deliver_tasks import clean, solve, ASSUMP, OUTPUTS


def build_xlsx(task, rows, path, live=True):
    import openpyxl
    wb = openpyxl.Workbook()
    d = wb.active
    d.title = "1_Cleaned_Data"
    a, s = wb.create_sheet("2_Assumptions"), wb.create_sheet("3_Summary")
    g = clean(rows)
    d.append(["grant_id", "quantity", "strike_local", "currency", "strike_usd", "tsm_shares_m"])
    n = len(g) + 1
    for i, (gid, q, k, c) in enumerate(g, 2):
        d.append([gid, q, k, c, f"=C{i}*IF(D{i}=\"EUR\",'2_Assumptions'!$B$4,1)",
                  f"=IF(E{i}<'3_Summary'!$B$2,B{i}/1000000*(1-E{i}/'3_Summary'!$B$2),0)"])
    a["A1"], a["B1"] = "Input", "Value"
    for cell, key, lab in ASSUMP:
        a["A" + cell[1:]] = lab
        a[cell] = task["facts"][key]
    A = "'2_Assumptions'!"
    f = {"B2": f"={A}B2*(1+{A}B3)", "B3": f"=SUM('1_Cleaned_Data'!F2:F{n})",
         "B4": f"=IF({A}B10<B2,{A}B9*(1-{A}B10/B2),0)", "B5": f"={A}B6",
         "B6": f"=IF(B2>{A}B8,({A}B7/{A}B8)*(B2-{A}B8)/B2,0)", "B7": f"={A}B5+B3+B4+B5+B6",
         "B8": "=B7*B2", "B9": f"=B8+{A}B12+{A}B7+{A}B13-{A}B11"}
    gold = task["gold"]
    s["A1"], s["B1"] = "Output", "Value"
    for cell, key, lab in OUTPUTS:
        s["A" + cell[1:]] = lab
        s[cell] = f[cell] if live else round(gold[key], 6)
    wb.save(path)


def build_pptx(task, path, sloppy=False):
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    g = task["gold"]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    def box(slide, text, x, y, w, h, size):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        for i, line in enumerate(text.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            r = p.add_run()
            r.text = line
            r.font.size = Pt(size)
        return tb

    s1 = prs.slides.add_slide(blank)
    box(s1, f"Project {task['id']}: take-private valuation", 0.8, 2.5, 11.5, 1.2, 36)
    box(s1, "Investment committee materials", 0.8, 3.9, 11.5, 0.8, 20)
    s2 = prs.slides.add_slide(blank)
    box(s2, "Key conclusions", 0.6, 0.4, 12, 0.9, 30)
    box(s2, f"Offer price: ${g['offer_price']:.2f} per share\nFully diluted shares: {g['fdso']:.2f} million\n"
            f"Equity value: ${g['equity_value']:,.1f} million\nEnterprise value: ${g['ev']:,.1f} million", 0.6, 1.6, 12, 3.2, 22)
    if sloppy:
        box(s2, "Source: company filings; treasury stock method; all figures preliminary and subject to diligence.", 0.6, 4.0, 12, 0.6, 8)
    s3 = prs.slides.add_slide(blank)
    box(s3, "Dilutive securities", 0.6, 0.4, 12, 0.9, 30)
    rows = [("Security", "Shares (m)"), ("Basic shares", f"{task['facts']['basic']:.3f}"), ("Options (TSM)", f"{g['option_shares']:.3f}"),
            ("Warrants (TSM)", f"{g['warrant_shares']:.3f}"), ("RSUs", f"{g['rsu_shares']:.3f}"),
            ("Convertible notes (net share)", f"{g['conv_shares']:.3f}"), ("Fully diluted", f"{g['fdso']:.3f}")]
    t = s3.shapes.add_table(len(rows), 2, Inches(0.6), Inches(1.5), Inches(8), Inches(0.5 * len(rows))).table
    for i, (x, y) in enumerate(rows):
        for j, v in enumerate((x, y)):
            c = t.cell(i, j)
            c.text = v
            c.text_frame.paragraphs[0].runs[0].font.size = Pt(16)
    s4 = prs.slides.add_slide(blank)
    box(s4, "Equity value to enterprise value", 0.6, 0.4, 12, 0.9, 30)
    cd = CategoryChartData()
    f = task["facts"]
    cd.categories = ["Equity value", "Debt", "Convertible", "NCI", "Less cash", "Enterprise value"]
    cd.add_series("$M", (g["equity_value"], f["debt"], f["conv_principal"], f["nci"], -f["cash"], g["ev"]))
    top = 1.0 if sloppy else 1.5
    s4.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(top), Inches(12), Inches(5.6), cd)
    prs.save(path)


def main():
    tid, out, mode = sys.argv[1], sys.argv[2], sys.argv[3]
    task = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", "deliver_tasks.json")))}[tid]
    rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "task_files_deliver", tid, "raw_option_grants.csv"))))
    os.makedirs(out, exist_ok=True)
    build_xlsx(task, rows, os.path.join(out, "valuation_model.xlsx"), live=(mode == "good"))
    build_pptx(task, os.path.join(out, "executive_deck.pptx"), sloppy=(mode == "fake"))


if __name__ == "__main__":
    main()
