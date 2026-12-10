"""Side-by-side comparison figures for section 4.1 of the report.

Input: PowerPoint renders in report/figures/render/ (reference rebuilt from the answer key, DeepSeek, GPT).
Output: report/figures/fig5_*.jpg. Red boxes mark errors; numbered notes under each panel explain them.
Box coordinates are in the 1267x952 render pixels.
"""
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "report/figures/render"
OUT = ROOT / "report/figures"
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
RED = (214, 39, 40)
PW = 760            # panel width
PAD = 28

def font(size, bold=False):
    return ImageFont.truetype(FONT, size, index=1 if bold else 0)

def wrap(text, f, width, draw):
    lines, cur = [], ""
    ascii_text = sum(c.isascii() for c in text) > 0.8 * len(text)
    tokens = re.findall(r"\S+\s*", text) if ascii_text else text   # English wraps by word, Chinese by character
    for ch in tokens:
        if cur and draw.textlength(cur.rstrip() + ch.rstrip(), font=f) > width and ch not in "，。、）)；：,.":
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines

def panel(img_name, label, boxes, notes, sub=None):
    im = Image.open(SRC / img_name).convert("RGB")
    d = ImageDraw.Draw(im)
    for n, (x0, y0, x1, y1) in boxes:
        d.rectangle([x0, y0, x1, y1], outline=RED, width=5)
        r = 19
        cx, cy = max(x0, r + 2), max(y0, r + 2)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED)
        d.text((cx, cy), str(n), font=font(24, True), fill="white", anchor="mm")
    s = PW / im.width
    im = im.resize((PW, round(im.height * s)), Image.LANCZOS)
    return im, label, notes, sub

def figure(name, title, panels):
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    fl, fn, ft = font(30, True), font(23), font(34, True)
    note_blocks = []
    for _, _, notes, _ in panels:
        lines = []
        for n in notes:
            lines += wrap(n, fn, PW - 10, probe)
        note_blocks.append(lines)
    nmax = max(len(b) for b in note_blocks)
    ph = panels[0][0].height
    W = PAD + len(panels) * (PW + PAD)
    H = 70 + 50 + ph + 20 + nmax * 34 + PAD
    fig = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(fig)
    d.text((PAD, 18), title, font=ft, fill=(20, 20, 20))
    for i, (im, label, notes, sub) in enumerate(panels):
        x = PAD + i * (PW + PAD)
        color = (37, 125, 224) if label.startswith("DeepSeek") else (40, 40, 40)
        d.text((x, 78), label, font=fl, fill=color)
        if sub:
            d.text((x + d.textlength(label, font=fl) + 14, 84), sub, font=font(22), fill=(110, 110, 110))
        y = 124
        fig.paste(im, (x, y))
        d.rectangle([x - 1, y - 1, x + PW, y + im.height], outline=(190, 190, 190), width=1)
        ty = y + im.height + 16
        for line in note_blocks[i]:
            d.text((x + 4, ty), line, font=fn, fill=(40, 40, 40))
            ty += 34
    fig.save(OUT / name, quality=88)
    print(OUT / name, fig.size)

REF = "正确答案"
REF_SUB = "按标准答案重建"

figure("fig5_ms1_table.jpg", "案例 4（MS-1）第 2 页：收购报价对比表", [
    panel("ms1_p2_ref.jpg", REF, [], ["整张表和 5 条注释都在页内，表头只用细线分隔。"], REF_SUB),
    panel("ms1_p2_ds.jpg", "DeepSeek V4 Pro", [(1, (376, 808, 1216, 950)), (2, (378, 212, 1212, 290))],
          ["① 注释压在表格上，表格比页面长约 1.5 英寸，最后几行跑出页面（致命，L2）。",
           "② 表头用深蓝底纹加白色框线，偏离模板（严重，L3）。"], "排名 4/5"),
    panel("ms1_p2_gpt.jpg", "GPT-6.2 Sol", [(1, (515, 220, 636, 242))],
          ["表格和注释都在页内。",
           "① Offer Date 下的横线只覆盖一列（轻微，F2）。"], "排名 1/5"),
])

figure("fig5_gs1_table.jpg", "案例 2（GS-1）第 1 页：交易关键条款", [
    panel("gs1_p1_ref.jpg", REF, [], ["表格、脚注和页脚依次排开，互不重叠。"], REF_SUB),
    panel("gs1_p1_ds.jpg", "DeepSeek V4 Pro", [(1, (52, 782, 1214, 950)), (2, (126, 360, 1210, 750))],
          ["① render 后表格比声明的更高，脚注和页脚压在倍数表上，表格跑出页面（致命，L2）。DeepSeek 自己写代码查过重叠，但只比较了声明尺寸，没有发现。",
           "② 行高不均，前几组行距明显偏大，挤占了下方空间（未单独扣分）。"], "排名 5/5"),
    panel("gs1_p1_gpt.jpg", "GPT-6.2 Sol", [(1, (60, 245, 112, 795))],
          ["表格和脚注都在页内。",
           "① 侧栏竖排文字方向与原版相反（轻微，F1）。",
           "PowerPoint 打开时提示修复，修复后内容完整（严重，X1）。"], "排名 2/5"),
])

figure("fig5_jpm1_chart.jpg", "案例 1（JPM-1）第 1 页：管理层预测对比", [
    panel("jpm1_p1_ref.jpg", REF, [], ["三组柱状图，行标签竖排，气泡内为相对 2019 计划的百分比变化。"], REF_SUB),
    panel("jpm1_p1_ds.jpg", "DeepSeek V4 Pro",
          [(1, (12, 232, 76, 298)), (1, (12, 452, 76, 492)), (1, (524, 712, 580, 798)),
           (2, (72, 338, 524, 364)), (3, (540, 152, 806, 186)), (4, (92, 402, 1216, 470))],
          ["① 行标签被拆成 Re/ven/ue 等几段（严重，L1）。",
           "② % growth 压在 n.m. 和 (34.2%) 上（严重，L2）。",
           "③ 气泡互相重叠（严重，L2）。",
           "④ 利润率折线用了题面色板外的红色标记，数据标签互相叠住（严重，F2）。"], "排名 4/5"),
    panel("jpm1_p1_gpt.jpg", "GPT-6.2 Sol", [(1, (515, 640, 1210, 668)), (2, (700, 755, 880, 792))],
          ["① 利润率折线与柱子同色、线宽不足 1pt，几乎看不见（严重，G2）。",
           "② 数据标签被拆成两行，如 $7,41 / 4（严重，L1）。"], "排名 1/5"),
])

figure("fig5_ms1_dcf.jpg", "案例 4（MS-1）第 3 页：DCF 表头（内容错误）", [
    panel("ms1_p3_ref.jpg", REF, [(1, (374, 310, 1214, 342))],
          ["① 每个退出倍数下，折现率按 8.5% / 9.0% / 9.5% 循环。"], REF_SUB),
    panel("ms1_p3_ds.jpg", "DeepSeek V4 Pro", [(1, (374, 310, 1214, 344))],
          ["① 表头写成 8.5% 8.5% 8.5% / 9.0% 9.0% 9.0% / 9.5% 9.5% 9.5%，下面的数值却按正确顺序计算，读者会把数值对应到错误的折现率（致命，C1）。"],
          "排名 4/5"),
])


# English version of figure 4a, for the GitHub README
figure("fig5_ms1_table_en.jpg", "Case 4 (MS-1), page 2: review of offer proposals", [
    panel("ms1_p2_ref.jpg", "Correct answer", [], ["The whole table and all 5 notes fit on the page; the header uses thin rules only."],
          "rebuilt from the answer key"),
    panel("ms1_p2_ds.jpg", "DeepSeek V4 Pro", [(1, (376, 808, 1216, 950)), (2, (378, 212, 1212, 290))],
          ["① Notes sit on top of the table; the table runs about 1.5 inches past the page and its last rows fall off (critical, L2).",
           "② Header uses navy fill with white borders, unlike the template (major, L3)."], "rank 4/5"),
    panel("ms1_p2_gpt.jpg", "GPT-6.2 Sol", [(1, (515, 220, 636, 242))],
          ["Table and notes fit on the page.",
           "① The rule under Offer Date spans only one column (minor, F2)."], "rank 1/5"),
])
