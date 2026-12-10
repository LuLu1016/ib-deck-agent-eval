<div align="center">

# IB Deck Agent Eval

**Evaluating LLM agents on investment-banking board presentations**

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

IB Deck Agent Eval tests whether an LLM agent can build investment-banking presentation pages from raw data. Each case is based on a board presentation filed with the SEC in a take-private transaction. We reconstruct the inputs an analyst would have had (financial data, the page template and a written brief from the MD). The agent computes the valuation and builds three PowerPoint pages, which we compare with the original pages.

We evaluate DeepSeek V4 Pro, GPT-6.2 Sol, Claude Sonnet 5.5, Gemini 4 Hydrogen and Qwen4 Max in the same harness. Each deck is scored by 497 automated checks on the PPTX file and by a blind human review of the rendered pages. All trajectories, delivered decks and raw scores are included in this repository.

## 2. Main Results

| Model | Replied in budget | Mean human rank | Critical errors | Code checks | Total cost | Total time (min) | On par with original |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| GPT-6.2 Sol | **4/4** | **1.2** | **0** | **98.2%** | $0.91 | **12.4** | **1/4** |
| Claude Sonnet 5.5 | **4/4** | 2.5 | 3 | 96.8% | $2.60 | 19.5 | 0/4 |
| Gemini 4 Hydrogen | **4/4** | 3.0 | 3 | 97.2% | $3.17 | 20.7 | 0/4 |
| Qwen4 Max | **4/4** | 3.8 | 3 | 95.6% | $1.69 | 49.7 | 0/4 |
| DeepSeek V4 Pro | 2/4 | 4.5 | 5 | 92.0% | **$0.35** | 164.2 | 0/4 |

One run per model per case and a single human rater. Cost and time are totals over the four cases. The best value in each column is in bold.

<p align="center"><img src="report/figures/fig1_key_metrics_en.png" width="90%"></p>

**Findings**

1. Code-check pass rates are close (92.0% to 98.2%), but the mean human penalty per deck ranges from 10.0 to 55.8. Most of the gap is layout: 12 of the 14 critical errors are content that runs off the slide or overlaps other content. GPT-6.2 Sol is the only model with no critical error.
2. The automated checks found 19% of the errors marked in the human review. They read the shape sizes declared in the file, so they miss problems that only appear after rendering, such as table rows that grow taller than declared.
3. DeepSeek V4 Pro had the lowest cost, $0.35 for the four cases (38% of GPT-6.2 Sol's cost). It sent a final reply within the 60-step limit in 2 of 4 cases, and its total run time was 164 minutes against 12 minutes for GPT-6.2 Sol.

Ordered by mean human rank: GPT-6.2 Sol, Claude Sonnet 5.5, Gemini 4 Hydrogen, Qwen4 Max, DeepSeek V4 Pro. Gemini 4 Hydrogen and Qwen4 Max are close.

Example from case MS-1, page 2. Left: reference rebuilt from the answer key. Middle: DeepSeek V4 Pro. Right: GPT-6.2 Sol. Red boxes mark errors.

<p align="center"><img src="report/figures/fig5_ms1_table_en.jpg" width="100%"></p>

More examples, the error analysis and the DeepSeek V4 Pro trajectory analysis are in [section 4 of the report](REPORT.md#4-分析) (Chinese).

## 3. Evaluation Setup

**Cases.** The four decks come from SC 13E-3 exhibits in two transactions. We refer to them as JPM-1, GS-1, BOFA-1 and MS-1; these are case IDs only. Each case asks for three pages and has 111, 141, 118 and 127 automated checks respectively (497 in total).

**Models.** All models are called through OpenRouter with default sampling settings and no per-model tuning.

| Model | OpenRouter ID | Provider |
|---|---|---|
| DeepSeek V4 Pro | `deepseek/deepseek-v4-pro-0813` | Third-party hosts, fp8 or bf16 only |
| GPT-6.2 Sol | `openai/gpt-6.2-sol` | OpenAI |
| Claude Sonnet 5.5 | `anthropic/claude-sonnet-5.5` | Anthropic |
| Gemini 4 Hydrogen | `google/gemini-4-hydrogen` | Google AI Studio |
| Qwen4 Max | `qwen/qwen4-max` | Alibaba |

The DeepSeek first-party endpoint is not available under our account's no-training privacy setting, so DeepSeek V4 Pro runs on third-party hosts restricted to fp8 or bf16. The other models are pinned to their first-party provider with fallback disabled.

**Harness.** A minimal agent loop with three tools: `list_files`, `read_file` (paged) and `run_python` (no network, 120 s timeout). A run ends when the model sends its final reply, after 60 steps, or when the same tool call is repeated three times in a row.

**Scoring.**
- Automated checks ([`scripts/grade_ib.py`](scripts/grade_ib.py)) cover numbers, table structure, colors, page numbers, footnotes and overlaps. We validated them by grading the reference deck (100%) and copies with single injected errors (only the matching check fails).
- Human review ([`review/RUBRIC.md`](review/RUBRIC.md)) is blind: files are shuffled and renamed with random IDs. The rater compares each deck with the original page (better, on par or worse, following GDPval), ranks the five decks within each case, and logs errors in 15 categories with MQM-style penalties of 1, 5 and 25 points for minor, major and critical errors.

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

Brief: each case folder has a `00_brief.md`, written as instructions from an MD to an analyst (about 1,000 to 1,300 words). Example: [MS-1](data/task_files_ib/MS-1/00_brief.md).

Truncation notice ([`harness/agent.py`](harness/agent.py)), sent at most twice per run when output is cut off before any tool call:

````text
Your last reply was cut off at the output length limit before any tool call was sent. Send smaller pieces of code: build the deck over several run_python calls.
````

Step-budget notice, used only in the ablation in section 5 of the report (`--budget-notice 45`):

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

The report, rubric and reviewer notes are written in Chinese. Code, prompts and task data are in English.

## 5. Reproduce

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt

# Recompute the human-review summary, analysis numbers and figures (no model calls)
.venv/bin/python scripts/analyze_human_scores.py review/human_scores.json
.venv/bin/python scripts/analyze_insights.py
.venv/bin/python scripts/make_figures.py

# Dry run with the mock client (no API calls)
.venv/bin/python scripts/run_ib.py --tag try --cases GS-1 --models "DeepSeek V4 Pro" --max-cost 0 --mock

# Real run: set OPENROUTER_API_KEY in .env (see .env.example). --max-cost is required.
.venv/bin/python scripts/run_ib.py --tag try --cases GS-1 --models "DeepSeek V4 Pro" --max-cost 1 --run-cap 0.5
```

Total API spend was $35.95 across all experiments, of which $9.23 was for the deck cases.

## 6. Limitations

- Each model was run once per case, so the results show direction but not statistical significance.
- A single rater scored all 20 decks. File identities were hidden, but the rater knew the study's hypotheses.
- The harness and grader were written with Claude Code, and a Claude model is among those evaluated. Errors first found by Claude Code and then confirmed by the rater account for 16% of all penalty points. Penalty points from rater-found errors alone are: GPT-6.2 Sol 28, Claude Sonnet 5.5 107, Gemini 4 Hydrogen 108, Qwen4 Max 110, DeepSeek V4 Pro 182 ([`report/human_eval_summary.md`](report/human_eval_summary.md)).

## 7. Data Notes

- The original pages, and comparison images made from them, were used only for local scoring and are not included. The source documents are public SC 13E-3 exhibits on SEC EDGAR. The reference pages in `report/figures/render/` are rebuilt from the answer key.
- The 10-K and 10-Q filings (about 130 MB) are not included; `scripts/fetch_10q.py` and related scripts download them from EDGAR. The calculation-task inputs are excerpts from these filings. Bank names that appear in them refer to the companies' lenders or underwriters and are unrelated to the deck cases.
- The PPTX files used for blind review are the files in `results/ib_pilot/files/` with the author field cleared. Trial-run folders (`*_mock`, `*_smoke`, `smoke*`) are not included.
- Local paths in trajectories have been replaced with `/Users/USER`.

## 8. Citation

```bibtex
@misc{ibdeckagenteval2026,
  title  = {IB Deck Agent Eval: Evaluating LLM Agents on Investment-Banking Board Presentations},
  author = {LuLu1016},
  year   = {2026},
  url    = {https://github.com/LuLu1016/ib-deck-agent-eval}
}
```
