"""Blind human-review kit for the 20 PPT decks (local only).

Writes:
  review/blind/<case>/<A-E>.pptx   copies with author metadata cleared
  review/blind_key.json            which letter is which model (do not open before scoring)
  review/score.html                scoring page: part 1 blind scores, part 2 review of code checks
"""
import html
import json
import os
import random
import re
import shutil
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import grade_ib  # noqa: E402

CASES = [("JPM-1", "jpm1", "案例 1（JPM-1）"), ("GS-1", "gs1", "案例 2（GS-1）"),
         ("BOFA-1", "bofa1", "案例 3（BOFA-1）"), ("MS-1", "ms1", "案例 4（MS-1）")]
LETTERS = "ABCDE"

# What I saw when rendering in PowerPoint (things the code checks miss). Keyed by (label, case).
# Each item: (text, error category, page) so it can be matched against the human error tags.
OBSERVED = {
    ("Qwen4 Max", "GS-1"): [("三页标题都跑到了页面上边缘外面：标题框高度被设成 0，文字又是底部对齐。", "L1", "全部"),
                            ("第 1 页表格实际渲染比声明的高度长，脚注压在了表格上。", "L2", "1")],
    ("Gemini 4 Hydrogen", "GS-1"): [("第 1 页表格实际渲染比声明的高度长，脚注压在了表格上。", "L2", "1")],
    ("GPT-6.2 Sol", "GS-1"): [("PowerPoint 打开时提示文件做过修复，修复后内容完整。", "X1", "全部")],
}

# Code check -> error category in the human taxonomy (C content, L layout, F format, G charts, X file).
CAT_RULES = [
    (r"_slide_number$", "C2"), (r"_source_line$", "F4"), (r"_no_word_split$", "L3"),
    (r"_table_no_overlap$", "L2"), (r"_superscripts$", "F4"), (r"_footnote_mark_fn\d$", "F4"),
    (r"_note_marks?$", "F4"), (r"_deltas$", "C1"), (r"_growth$", "C1"),
    (r"_floating_bars_data$", "G1"), (r"_low_high_labels$", "G2"), (r"_diamond_markers$", "G2"),
    (r"_dashed_box$", "C2"), (r"_tab_", "C2"), (r"_grid_sensitivity$", "C2"), (r"_italic_", "F1"),
    (r"_row_order$", "C3"), (r"_row_", "C1"), (r"_section_bar$", "C2"),
]


def category(name):
    for pat, cat in CAT_RULES:
        if re.search(pat, name):
            return cat
    return ""


def page_no(name):
    m = re.match(r"P(\d)", name)
    return m.group(1) if m else "全部"


def page_of(name):
    m = re.match(r"P(\d)", name)
    return f"第 {m.group(1)} 页" if m else ""


def explain(group, name, detail):
    pg = page_of(name)
    d = detail.strip()
    rules = [
        (r"_slide_number$", f"{pg}没有页码"),
        (r"_source_line$", f"{pg}缺少底部的 Source 来源行"),
        (r"_no_word_split$", f"{pg}有词或数字被拆成两行：{d}"),
        (r"_table_no_overlap$", f"{pg}有元素重叠（按声明尺寸计算）：{d}"),
        (r"_superscripts$", f"{pg}上标数量不对，脚注标号应为上标（实际 {d}）"),
        (r"_footnote_mark_fn(\d)$", f"{pg}漏了脚注标号"),
        (r"_note_marks$", f"{pg}没有脚注标号"),
        (r"_row_(.+)_note_mark$", f"{pg}“{{0}}”这一行缺少脚注标号"),
        (r"_deltas$", f"{pg}“相对计划的变化”数值对不上原版（原版用百分比），缺少：{d}"),
        (r"_growth$", f"{pg}增长率数值缺失：{d}"),
        (r"_floating_bars_data$", f"{pg}估值区间图没有做成浮动柱（透明底 + 区间）"),
        (r"_low_high_labels$", f"{pg}区间图的高低值标签缺失或格式不同，缺少：{d}"),
        (r"_diamond_markers$", f"{pg}菱形标记数量不对（应为 3 个，实际 {d}）"),
        (r"_dashed_box$", f"{pg}缺少虚线框"),
        (r"_tab_(.+)$", f"{pg}左侧分组标签“{{0}}”缺失或位置不对"),
        (r"_grid_sensitivity$", f"{pg}敏感性表格的结构不对"),
        (r"_italic_(.+)$", f"{pg}“{{0}}”这一行应为斜体"),
        (r"_row_order$", f"{pg}表格行的顺序不对"),
        (r"_row_(.+)$", f"{pg}“{{0}}”这一行数值缺失或错误"),
        (r"_section_bar$", f"{pg}缺少分区色条"),
        (r"^A_reply$", "最终的一句话答复缺失或结论不对"),
    ]
    for pat, text in rules:
        m = re.search(pat, name)
        if m:
            return text.replace("{0}", m.group(1) if m.groups() else "")
    return f"{pg}{name}：{d}"


def clear_meta(path):
    """Blank author fields in docProps/core.xml only; every other part is copied byte for byte."""
    import zipfile
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "docProps/core.xml":
                txt = data.decode("utf-8")
                for tag in ("dc:creator", "cp:lastModifiedBy", "dc:title", "dc:subject", "dc:description", "cp:keywords"):
                    txt = re.sub(rf"<{tag}>.*?</{tag}>", f"<{tag}></{tag}>", txt, flags=re.S)
                data = txt.encode("utf-8")
            zout.writestr(info, data)
    os.replace(tmp, path)


def main():
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "results/ib_pilot/runs.jsonl"))]
    rows = [r for r in rows if r["termination"] != "api_error"]
    rng = random.Random(20261209)
    blind_dir = os.path.join(ROOT, "review/blind")
    shutil.rmtree(blind_dir, ignore_errors=True)
    key, decks = {}, []
    for case, short, cname in CASES:
        rs = [r for r in rows if r["task"] == case]
        rng.shuffle(rs)
        gold = json.load(open(os.path.join(ROOT, f"data/gold/ib_{short}.json")))
        os.makedirs(os.path.join(blind_dir, case), exist_ok=True)
        for letter, r in zip(LETTERS, rs):
            src = os.path.join(ROOT, f"results/ib_pilot/files/{r['model'].replace('/', '__')}/{case}_r1/board_pages.pptx")
            dst = os.path.join(blind_dir, case, f"{letter}.pptx")
            shutil.copy(src, dst)
            clear_meta(dst)
            ans = r["answer"] if isinstance(r["answer"], str) else json.dumps(r["answer"], ensure_ascii=False)
            res = grade_ib.grade(src, gold, ans)
            fails = [{"text": explain(g, n, str(d)), "cat": category(n), "page": page_no(n), "check": n}
                     for g, n, ok, d in res if not ok]
            missing = r["n_total"] - len(res)
            if missing > 0:
                fails.append({"text": f"另有 {missing} 项检查因为对应的元素不存在，没能运行，按未通过计",
                              "cat": "", "page": "", "check": "missing"})
            did = f"{case}-{letter}"
            key[did] = r["label"]
            decks.append({"id": did, "case": case, "cname": cname, "file": f"blind/{case}/{letter}.pptx",
                          "ok": r["n_ok"], "total": r["n_total"], "fails": fails,
                          "observed": [{"text": t, "cat": c, "page": p} for t, c, p in OBSERVED.get((r["label"], case), [])]})
    for case, _, _ in CASES:
        for n in (1, 2, 3):
            shutil.copy(os.path.join(ROOT, f"review/originals/{case}/p{n}.jpg"),
                        os.path.join(blind_dir, case, f"0_原版第{n}页.jpg"))
        shutil.copy(os.path.join(ROOT, f"data/task_files_ib/{case}/00_brief.md"),
                    os.path.join(blind_dir, case, "0_题面.md"))
    json.dump(key, open(os.path.join(ROOT, "review/blind_key.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(decks, open(os.path.join(ROOT, "review/blind_meta.json"), "w"), ensure_ascii=False, indent=1)
    page = open(os.path.join(ROOT, "review/score_template.html")).read()
    page = page.replace("/*DECKS*/[]", json.dumps(decks, ensure_ascii=False))
    open(os.path.join(ROOT, "review/score.html"), "w").write(page)
    print(f"{len(decks)} decks -> review/blind, page -> review/score.html")


if __name__ == "__main__":
    main()
