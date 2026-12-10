# Deck specification for executive_deck.pptx (house style; follow every rule exactly)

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

- One text box with exactly the text `Project X-A: Take-Private Valuation`, 36 pt, bold, navy.
- One text box with exactly the text `Investment Committee | December 2026`, 20 pt, dark gray.
- No other text on the slide.

## Slides 2 to 4 (common frame)

- Title: a text box whose left edge is at 0.5 in and top edge at 0.5 in, with exactly the slide title text, 28 pt, bold, navy.
  Titles: slide 2 `Key conclusions`, slide 3 `Dilutive securities`, slide 4 `Equity value to enterprise value`.
- Footer: a text box with exactly the text `Source: valuation_model.xlsx | Project X-A`, 10 pt, dark gray, whose bottom edge is at 7.0 in.
- Page number: a separate text box with exactly the text `2 / 4`, `3 / 4` or `4 / 4` (slide number / 4), 10 pt, dark gray,
  paragraph aligned right, whose right edge is at 12.833 in and bottom edge at 7.0 in.

## Slide 2 (key conclusions)

- Four cards in one row: rectangles filled F2F2F2 (no other shape on slide 2 uses this fill), each 2.8 in wide and 1.6 in tall, all with the same top edge, the first
  card's left edge at 0.5 in, the last card's right edge at 12.833 in, equal gaps between cards.
- Inside each card (in the card's own text, or in text boxes that lie fully within the card), from left to right:
  label `Offer price`, value `$54.60`; label `Fully diluted shares`, value `126.2m`;
  label `Equity value`, value `$6,888m`; label `Enterprise value`, value `$7,838m`.
  Each label is its own paragraph at 14 pt dark gray; each value is its own paragraph at 28 pt bold navy.
  (The values above are the correct results; your workbook must produce the same numbers.)
- Below the cards (its top edge at or below the cards' bottom edge), one text box with exactly three paragraphs of
  commentary, each at most 25 words, 16 pt, dark gray. Slide 2 has no other text besides the title, footer and page number.
- The speaker notes of slide 2 state the offer premium as a whole-number percentage with a % sign (such as `25%`).

## Slide 3 (dilutive securities)

- One table with 3 columns and 7 rows. Header row: `Security`, `Shares (m)`, `% of fully diluted`.
- Rows in this order: `Basic shares`, `Options (treasury method)`, `Warrants (treasury method)`, `RSUs`, `Convertible notes (net share)`, `Fully diluted shares`.
- Shares in millions with 2 decimals (e.g. `120.00`); percentage of fully diluted shares with 1 decimal and a % sign
  (e.g. `95.1%`), computed from unrounded values; the last row shows `100.0%`.
- Header row cells filled 1F3864 with white bold 14 pt text; all other cells (including the last row) 14 pt, navy or
  dark gray, not bold.

## Slide 4 (bridge)

- One native PowerPoint chart (not a picture) of type clustered column, at least 10 in wide.
- Categories, in order: `Equity value`, `Debt`, `Convertible notes`, `Noncontrolling interest`, `Cash`, `Enterprise value`.
- One series named `$ millions`, values in $ millions: equity value, debt, convertible principal, noncontrolling interest,
  cash as a negative number, enterprise value.
- Data labels showing the values, with number format `#,##0` (not linked to source), set on the plot or on the series.
  No legend.
