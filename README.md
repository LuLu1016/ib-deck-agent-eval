<div align="center">

# IB Deck Agent Eval

**Can LLM agents deliver investment-bank board deck pages? DeepSeek V4 Pro vs. four frontier models**

[Report (Chinese)](REPORT.md) | [Report with figures (HTML)](report/report_final.html) | [Per-deck scores](report/per_deck_scores.md) | [Runs and trajectories](results/ib_pilot/)

</div>

## Table of Contents

1. [Introduction](#1-introduction)
2. [Main Results](#2-main-results)
3. [Evaluation Setup](#3-evaluation-setup)
4. [Repository Layout](#4-repository-layout)
5. [Reproduce](#5-reproduce)
6. [Limitations](#6-limitations)
7. [Data Notes](#7-data-notes)
8. [Citation](#8-citation)

## 1. Introduction

A financial-analysis agent is useful when it hands over a file someone can use, not just when it gets the numbers right. This repository takes four investment-bank board decks from public SEC filings (valuation materials presented to the board in take-private deals) as the answer key, reconstructs their inputs, and asks five models, in the same harness, to compute the valuation from raw data and build three pages each. Each deck is scored by 497 code checks and a blind human review.

- **Real target:** the answer key is pages that banks actually delivered to a board, not a spec written for the test.
- **End to end:** the model reads the brief and data, writes code to compute, builds the PPTX from a template, and replies within 60 steps.
- **Judged as rendered:** the human reviewer reads each page as PowerPoint renders it; code checks are a secondary signal.
- **Fully traceable:** every trajectory, delivered deck, raw score and the unblinding key are in the repo.

## 2. Main Results

| Model | Replied in budget | Mean human rank | Critical errors | Code checks | Total cost | Total time (min) | On par with original |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| GPT-6.2 Sol | **4/4** | **1.2** | **0** | **98.2%** | $0.91 | **12.4** | **1/4** |
| Claude Sonnet 5.5 | **4/4** | 2.5 | 3 | 96.8% | $2.60 | 19.5 | 0/4 |
| Gemini 4 Hydrogen | **4/4** | 3.0 | 3 | 97.2% | $3.17 | 20.7 | 0/4 |
| Qwen4 Max | **4/4** | 3.8 | 3 | 95.6% | $1.69 | 49.7 | 0/4 |
| DeepSeek V4 Pro | 2/4 | 4.5 | 5 | 92.0% | **$0.35** | 164.2 | 0/4 |

One run per model per case, one human rater. Cost and time are summed over the four cases; bold marks the best in each column.

<p align="center"><img src="report/figures/fig1_key_metrics_en.png" width="90%"></p>

**Findings**

1. **Computation is no longer the bottleneck; the gap appears after rendering.** Code-check pass rates differ by only 6.2 points, while human penalties differ 5.6x. 12 of the 14 critical errors are content running off the page or overlapping other content. Only GPT has no critical error.
2. **Code checks are a biased proxy.** They catch only 19% of the errors the human reviewer marked.
3. **DeepSeek is the cheapest but does not deliver reliably.** It cost $0.35 for all four cases, under 40% of GPT's cost, but replied within 60 steps in only 2 of 4 cases and took 13x GPT's total time.

**Ranking:** GPT-6.2 Sol > Claude Sonnet 5.5 > Gemini 4 Hydrogen > Qwen4 Max > DeepSeek V4 Pro. Ranks 3 and 4 are close.

The same page side by side (left: correct answer rebuilt from the answer key; middle: DeepSeek; right: GPT; red boxes mark errors):

<p align="center"><img src="report/figures/fig5_ms1_table_en.jpg" width="100%"></p>

More comparisons, the error breakdown and DeepSeek's trajectory analysis are in [section 4 of the report](REPORT.md#4-分析).

## 3. Evaluation Setup

**Cases.** Four board decks from SC 13E-3 exhibits of two transactions, labeled JPM-1, GS-1, BOFA-1 and MS-1 (code names only). Each case asks for three pages, with 111, 141, 118 and 127 code checks respectively, 497 in total.

**Models.** All called through OpenRouter with provider defaults and no per-model tuning.

| Model | OpenRouter ID | Provider |
|---|---|---|
| DeepSeek V4 Pro | `deepseek/deepseek-v4-pro-0813` | Third-party hosts, fp8 or bf16 only |
| GPT-6.2 Sol | `openai/gpt-6.2-sol` | OpenAI |
| Claude Sonnet 5.5 | `anthropic/claude-sonnet-5.5` | Anthropic |
| Gemini 4 Hydrogen | `google/gemini-4-hydrogen` | Google AI Studio |
| Qwen4 Max | `qwen/qwen4-max` | Alibaba |

DeepSeek's first-party endpoint is unavailable under the account's no-training privacy setting, so it runs on third-party hosts. The other models are pinned to their first-party provider with no fallback.

**Harness.** A small custom agent loop with three tools: `list_files`, `read_file` (paged) and `run_python` (no network, 120 s timeout). The run stops at 60 steps, or after the same call repeats 3 times in a row.

**Scoring.**
- Code checks ([`scripts/grade_ib.py`](scripts/grade_ib.py)): numbers, table structure, colors, page numbers, footnotes and overlaps. The reference deck scores 100%, and injecting one error fails only the matching check.
- Blind human review ([`review/RUBRIC.md`](review/RUBRIC.md)): files carry random IDs. Each deck is judged better, same or worse than the original (after GDPval), the five decks in each case are ranked, and errors fall into 15 categories with penalties of 1, 5 and 25 for minor, major and critical (after MQM).

<details>
<summary><b>Full prompts (identical for all models)</b></summary>

System prompt (`SYSTEM` in [`scripts/run_ib.py`](scripts/run_ib.py)):

````text
You are an investment banking analyst. Tools: list_files, read_file (text files), run_python (task files,
including template.pptx, are in the working directory; python-pptx, openpyxl, pandas and numpy are available; files you
save in the working directory with .pptx or .xlsx extensions are kept between calls and are your deliverables; 120s
timeout; no network). You have up to 60 steps.

Read 00_brief.md first and build board_pages.pptx in the working directory exactly as the brief asks, starting from
template.pptx. Check the deck before you finish (open it again with python-pptx and inspect it). Then reply with one
```json block:
{"delivered": ["board_pages.pptx"], "answer": "the one-line reply the brief asks for", "notes": "one or two sentences"}
````

User message (`USER`):

````text
The MD's brief is in 00_brief.md; the template and data files are in the same folder. Please build the pages.
````

Brief: `00_brief.md` in each case folder, written as an MD's note to an analyst, about 1,000 to 1,300 words. Example: [MS-1](data/task_files_ib/MS-1/00_brief.md).

Truncation notice ([`harness/agent.py`](harness/agent.py), at most twice per run, same for all models):

````text
Your last reply was cut off at the output length limit before any tool call was sent. Send smaller pieces of code: build the deck over several run_python calls.
````

Step-budget notice (only in the ablation in section 5 of the report, `--budget-notice 45`):

````text
Step budget: you have used {step} of {max_steps} steps. If the deliverable is complete, stop checking and send your final ```json reply now. Otherwise finish the remaining work and reply within the next {max_steps - step} steps.
````

The `prompts/` folder holds prompts for the earlier calculation tasks (L1 to L5), not for the deck cases.

</details>

## 4. Repository Layout

| Path | Contents | Report section |
|---|---|---|
| `data/task_files_ib/<case>/` | Everything the model receives: brief `00_brief.md`, data files, template | 2 |
| `scripts/run_ib.py` | Runs the cases; prompts at the top of the file | 2 |
| `harness/`, `config/models.json` | Agent loop, tools, model and provider settings; `budget_notice_at` in `agent.py` is the step-budget notice | 2, 5 |
| `data/gold/ib_*.json`, `scripts/grade_ib.py` | Answer key (with the original's rounding tolerance) and the 497 code checks | 2, 3 |
| `scripts/ib_*_pack.py`, `scripts/ref_ib_*.py` | Reconstruct inputs from the original; build the reference deck and inject errors to test the grader | 2 |
| `results/ib_pilot/` | `runs.jsonl` scores and failed checks per run, `traj/` full trajectories, `files/` delivered decks, `superseded/` Gemini's first run that hit the output limit | 3, 4 |
| `review/` | Rubric `RUBRIC.md`, raw scores `human_scores.json` (blind IDs), unblinding key `blind_key.json` | 2, 3 |
| `report/per_deck_scores.md` | Scores for all 20 decks, the 14 critical errors, code-check misses and false alarms | 3, 4 |
| `scripts/analyze_human_scores.py` → `report/human_eval_summary.md` | Unblinded summary: ranks, penalty breakdown, spec vs. convention, rater vs. AI-assisted findings | 3, 7 |
| `scripts/analyze_insights.py` | Section 4 correlations, MS-1 table cell margins, long-task costs | 4 |
| `scripts/make_figures.py` → `report/figures/fig1` to `fig4` | Report figures 1, 2, 3 and 5 (plus `fig1_key_metrics_en.png` for this README); steps and seconds per step from trajectories | 3, 4 |
| `scripts/make_compare_figs.py` → `report/figures/fig5_*.jpg` | Report figures 4a to 4d (plus `fig5_ms1_table_en.jpg` for this README), from PowerPoint renders in `report/figures/render/` | 4.1 |
| `results/ib_stop_ctrl/`, `results/ib_stop_notice/` | Step-budget notice ablation, 3 runs each | 5 |
| Other `results/` folders, `report/tables.md` | The 37 earlier calculation tasks (incl. L4-M2, K1, K2), summarized by `scripts/summarize*.py` | 2, 4.4, 5 |
| `scripts/build_report_html.py`, `scripts/count_words.py` | Build the HTML report from `REPORT.md`; word count | |

Trajectories cited in the report: section 4.3, [`results/ib_pilot/traj/deepseek__deepseek-v4-pro-0813/GS-1_r1.json`](results/ib_pilot/traj/deepseek__deepseek-v4-pro-0813/GS-1_r1.json); section 4.4 (L4-M2), [`results/l4_pass1/traj/deepseek__deepseek-v4-pro-0813/M2_r1.json`](results/l4_pass1/traj/deepseek__deepseek-v4-pro-0813/M2_r1.json).

The report, rubric and reviewer notes are in Chinese, as the task required. Code, prompts and data are in English.

## 5. Reproduce

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt

# No model calls: recompute the human-review summary, section 4 numbers and figures
.venv/bin/python scripts/analyze_human_scores.py review/human_scores.json
.venv/bin/python scripts/analyze_insights.py
.venv/bin/python scripts/make_figures.py

# Dry run with the mock client, no cost
.venv/bin/python scripts/run_ib.py --tag try --cases GS-1 --models "DeepSeek V4 Pro" --max-cost 0 --mock

# Real run: set OPENROUTER_API_KEY in .env (see .env.example); a cost cap is required
.venv/bin/python scripts/run_ib.py --tag try --cases GS-1 --models "DeepSeek V4 Pro" --max-cost 1 --run-cap 0.5
```

Total spend for all experiments was $35.95, of which the deck study was $9.23.

## 6. Limitations

- One run per model per case: results show direction, not statistical significance.
- One human rater, who knew the study's hypotheses.
- The harness and grader were written with help from Claude Code, and a Claude model is among those tested. Findings that Claude Code surfaced and the rater confirmed account for 16% of all penalty points; the ranking was also checked using rater-only findings.

## 7. Data Notes

- The original bank pages, and comparison pages made from them, were used only for local scoring and are not in the repo. The source material is public SC 13E-3 exhibits on SEC EDGAR. The "correct answer" pages in `report/figures/render/` are rebuilt from the answer key, not the originals.
- Downloaded 10-K and 10-Q filings (about 130 MB) are not included; `scripts/fetch_10q.py` and related scripts fetch them again from EDGAR. Inputs to the calculation tasks are excerpts from these public filings; bank names that appear there are the companies' lenders or underwriters and are unrelated to the deck cases.
- The PPTX copies used for blind review are identical to those in `results/ib_pilot/files/` except for a cleared author field. Trial-run folders (`*_mock`, `*_smoke`, `smoke*`) are not included.
- Local paths in trajectories are replaced with `/Users/USER`.

## 8. Citation

```bibtex
@misc{ibdeckagenteval2026,
  title  = {IB Deck Agent Eval: Evaluating LLM Agents on Investment-Bank Board Deck Delivery},
  author = {LuLu1016},
  year   = {2026},
  url    = {https://github.com/LuLu1016/ib-deck-agent-eval}
}
```
