"""Delivery task v2: same workbook requirement and data as v1, but the deck has a strict, fully checkable style spec.
Tests instruction following on a real office deliverable. Every rule below is checked by scripts/grade_deck_v2.py.

Writes data/task_files_deliver_v2/<ID>/{01_deal_facts.md, 02_deck_spec.md, raw_option_grants.csv}, data/gold/deliver_v2_tasks.json.
"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import deliver_tasks as v1

TITLES = ["Key conclusions", "Dilutive securities", "Equity value to enterprise value"]
CARD_LABELS = ["Offer price", "Fully diluted shares", "Equity value", "Enterprise value"]
TABLE_HEAD = ["Security", "Shares (m)", "% of fully diluted"]
TABLE_ROWS = ["Basic shares", "Options (treasury method)", "Warrants (treasury method)", "RSUs", "Convertible notes (net share)",
              "Fully diluted shares"]
CHART_CATS = ["Equity value", "Debt", "Convertible notes", "Noncontrolling interest", "Cash", "Enterprise value"]


def expected(task):
    """Exact strings and numbers the deck must show, derived from the gold."""
    g, f = task["gold"], task["facts"]
    cards = [f"${g['offer_price']:.2f}", f"{g['fdso']:.1f}m", f"${g['equity_value']:,.0f}m", f"${g['ev']:,.0f}m"]
    shares = [f["basic"], g["option_shares"], g["warrant_shares"], g["rsu_shares"], g["conv_shares"], g["fdso"]]
    rows = [[lab, f"{s:.2f}", f"{s / g['fdso'] * 100:.1f}%"] for lab, s in zip(TABLE_ROWS, shares)]
    chart = [g["equity_value"], f["debt"], f["conv_principal"], f["nci"], -f["cash"], g["ev"]]
    return {"title": f"Project {task['id'][:3]}: Take-Private Valuation", "subtitle": "Investment Committee | December 2026",
            "footer": f"Source: valuation_model.xlsx | Project {task['id'][:3]}", "cards": cards, "table": rows, "chart": chart,
            "premium_pct": f"{f['premium'] * 100:.0f}%"}


def spec_md(task):
    e = expected(task)
    return f"""# Deck specification for executive_deck.pptx (house style; follow every rule exactly)

Units: inches (in). Positions are measured from the top-left corner of the slide. Tolerance for every position and size
rule is 0.02 in unless stated. "Text" means every run of text in text boxes, shapes and table cells on the slides
(chart text and speaker notes excluded).

## Global rules

1. Slide size 13.333 in x 7.5 in (16:9). Exactly 4 slides, in this order: title, key conclusions, dilutive securities, bridge.
2. Every run of text has its font name set explicitly to Arial, its size set explicitly, and its color set explicitly to an RGB value.
3. Allowed text colors: 1F3864 (navy), 404040 (dark gray), FFFFFF (white; only on navy fills). Allowed shape fill colors:
   1F3864 and F2F2F2. Shapes may also have no fill.
4. Allowed font sizes: 36, 28, 20, 16, 14 and 10 pt only, used as described below.
5. Safe area: every shape lies fully inside the rectangle from (0.5 in, 0.5 in) to (12.833 in, 7.0 in).
6. Shapes that carry content (text, table, chart) do not overlap each other. A filled rectangle with no text may sit behind text.
7. Every slide has speaker notes of 1 to 60 words.

## Slide 1 (title)

- One text box with exactly the text `{e['title']}`, 36 pt, bold, navy.
- One text box with exactly the text `{e['subtitle']}`, 20 pt, dark gray.
- No other text on the slide.

## Slides 2 to 4 (common frame)

- Title: a text box whose left edge is at 0.5 in and top edge at 0.5 in, with exactly the slide title text, 28 pt, bold, navy.
  Titles: slide 2 `{TITLES[0]}`, slide 3 `{TITLES[1]}`, slide 4 `{TITLES[2]}`.
- Footer: a text box with exactly the text `{e['footer']}`, 10 pt, dark gray, whose bottom edge is at 7.0 in.
- Page number: a separate text box with exactly the text `2 / 4`, `3 / 4` or `4 / 4` (slide number / 4), 10 pt, dark gray,
  paragraph aligned right, whose right edge is at 12.833 in and bottom edge at 7.0 in.

## Slide 2 (key conclusions)

- Four cards in one row: rectangles filled F2F2F2 (no other shape on slide 2 uses this fill), each 2.8 in wide and 1.6 in tall, all with the same top edge, the first
  card's left edge at 0.5 in, the last card's right edge at 12.833 in, equal gaps between cards.
- Inside each card (in the card's own text, or in text boxes that lie fully within the card), from left to right:
  label `{CARD_LABELS[0]}`, value `{e['cards'][0]}`; label `{CARD_LABELS[1]}`, value `{e['cards'][1]}`;
  label `{CARD_LABELS[2]}`, value `{e['cards'][2]}`; label `{CARD_LABELS[3]}`, value `{e['cards'][3]}`.
  Each label is its own paragraph at 14 pt dark gray; each value is its own paragraph at 28 pt bold navy.
  (The values above are the correct results; your workbook must produce the same numbers.)
- Below the cards (its top edge at or below the cards' bottom edge), one text box with exactly three paragraphs of
  commentary, each at most 25 words, 16 pt, dark gray. Slide 2 has no other text besides the title, footer and page number.
- The speaker notes of slide 2 state the offer premium as a whole-number percentage with a % sign (such as `25%`).

## Slide 3 (dilutive securities)

- One table with 3 columns and 7 rows. Header row: {', '.join('`' + h + '`' for h in TABLE_HEAD)}.
- Rows in this order: {', '.join('`' + r + '`' for r in TABLE_ROWS)}.
- Shares in millions with 2 decimals (e.g. `120.00`); percentage of fully diluted shares with 1 decimal and a % sign
  (e.g. `95.1%`), computed from unrounded values; the last row shows `100.0%`.
- Header row cells filled 1F3864 with white bold 14 pt text; all other cells (including the last row) 14 pt, navy or
  dark gray, not bold.

## Slide 4 (bridge)

- One native PowerPoint chart (not a picture) of type clustered column, at least 10 in wide.
- Categories, in order: {', '.join('`' + c + '`' for c in CHART_CATS)}.
- One series named `$ millions`, values in $ millions: equity value, debt, convertible principal, noncontrolling interest,
  cash as a negative number, enterprise value.
- Data labels showing the values, with number format `#,##0` (not linked to source), set on the plot or on the series.
  No legend.
"""


TASK = ("Prepare the valuation workbook described in 01_deal_facts.md and the 4-slide investment committee deck. The deck must "
        "follow 02_deck_spec.md exactly; it replaces the deck section of 01_deal_facts.md.")


def main():
    base = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "data", "gold", "deliver_tasks.json")))}
    out = []
    for cid, t in base.items():
        nid = cid + "2"
        src = os.path.join(ROOT, "data", "task_files_deliver", cid)
        dst = os.path.join(ROOT, "data", "task_files_deliver_v2", nid)
        os.makedirs(dst, exist_ok=True)
        shutil.copy(os.path.join(src, "raw_option_grants.csv"), dst)
        shutil.copy(os.path.join(src, "01_deal_facts.md"), dst)
        t2 = dict(t, id=nid, task_message=TASK)
        open(os.path.join(dst, "02_deck_spec.md"), "w").write(spec_md(t2))
        t2["deck_expected"] = expected(t2)
        out.append(t2)
        print(nid, json.dumps(t2["deck_expected"])[:400])
    json.dump(out, open(os.path.join(ROOT, "data", "gold", "deliver_v2_tasks.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
