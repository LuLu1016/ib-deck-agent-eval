<div align="center">

# IB Deck Agent Eval

**投行 board deck 交付评测：DeepSeek V4 Pro 与四个主流模型对比**

[报告全文](REPORT.md) | [带图单文件报告（HTML）](report/report_final.html) | [逐份评分](report/per_deck_scores.md) | [运行记录与 trajectory](results/ib_pilot/)

</div>

## 目录

1. [简介](#1-简介)
2. [主要结果](#2-主要结果)
3. [评测设置](#3-评测设置)
4. [仓库结构](#4-仓库结构)
5. [复现](#5-复现)
6. [局限](#6-局限)
7. [数据说明](#7-数据说明)
8. [引用](#8-引用)

## 1. 简介

金融分析 Agent 的价值在于交出能直接用的文件，而不只是算对数字。本仓库以 SEC 公开的 4 份投行 board deck（take-private 交易中提交董事会的估值材料）为标准答案，反推其输入数据，让五个模型在同一 harness 下从原始数据算出估值并各做 3 页 PPT，再用 497 项代码检查和人工盲评打分。

- **场景真实：** 标准答案是投行实际交付给董事会的页面，不是自拟的规范。
- **端到端：** 模型要读题面和数据、写代码计算、按模板出 PPT，并在 60 步内答复。
- **以 render 结果为准：** 人工逐页查看 PowerPoint 渲染后的页面，代码检查只作辅助。
- **全程可追溯：** 每次运行的 trajectory、交付的 PPT、原始评分和揭盲对照都在仓库中。

## 2. 主要结果

| 模型 | 按时答复 | 人工平均排名 | 致命错误 | 代码检查 | 总成本 | 总用时（分钟） | 与原版相当 |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| GPT-6.2 Sol | **4/4** | **1.2** | **0** | **98.2%** | $0.91 | **12.4** | **1/4** |
| Claude Sonnet 5.5 | **4/4** | 2.5 | 3 | 96.8% | $2.60 | 19.5 | 0/4 |
| Gemini 4 Hydrogen | **4/4** | 3.0 | 3 | 97.2% | $3.17 | 20.7 | 0/4 |
| Qwen4 Max | **4/4** | 3.8 | 3 | 95.6% | $1.69 | 49.7 | 0/4 |
| DeepSeek V4 Pro | 2/4 | 4.5 | 5 | 92.0% | **$0.35** | 164.2 | 0/4 |

每个模型每个案例运行 1 次，评分人 1 名；成本和用时为 4 个案例合计，粗体为该列最优。

<p align="center"><img src="report/figures/fig1_key_metrics.png" width="90%"></p>

**主要发现**

1. **计算已不是瓶颈，差距出现在 render 之后。** 代码检查通过率只差 6.2 个百分点，人工扣分差 5.6 倍；14 个致命错误中 12 个是内容出界或遮挡，只有 GPT 没有致命错误。
2. **代码检查是有偏的代理指标**，只查出人工所标错误的 19%。
3. **DeepSeek 最便宜，但交付不稳定。** 4 个案例共 $0.35，不到 GPT 的四成；但只有 2 个在 60 步内答复，总用时是 GPT 的 13 倍。

**排序：** GPT-6.2 Sol > Claude Sonnet 5.5 > Gemini 4 Hydrogen > Qwen4 Max > DeepSeek V4 Pro。第 3、4 名差距很小。

同一页的对比（左：按标准答案重建的正确答案；中：DeepSeek；右：GPT。红框为错误位置）：

<p align="center"><img src="report/figures/fig5_ms1_table.jpg" width="100%"></p>

更多对比图、错误归因和 DeepSeek 的 trajectory 分析见 [报告第 4 节](REPORT.md#4-分析)。

## 3. 评测设置

**案例。** 4 份 board deck 来自 SEC SC 13E-3 附件中的两宗交易，记为 JPM-1、GS-1、BOFA-1、MS-1（均为代号）。每个案例要求做 3 页，代码检查项分别为 111、141、118、127，共 497 项。

**模型。** 全部通过 OpenRouter 调用，使用服务商默认参数，不为任何模型调优。

| 模型 | OpenRouter ID | 服务商 |
|---|---|---|
| DeepSeek V4 Pro | `deepseek/deepseek-v4-pro-0813` | 第三方托管，限 fp8 或 bf16 |
| GPT-6.2 Sol | `openai/gpt-6.2-sol` | OpenAI |
| Claude Sonnet 5.5 | `anthropic/claude-sonnet-5.5` | Anthropic |
| Gemini 4 Hydrogen | `google/gemini-4-hydrogen` | Google AI Studio |
| Qwen4 Max | `qwen/qwen4-max` | Alibaba |

DeepSeek 的官方接口因账户的不训练隐私设置无法使用，只能走第三方托管；其余模型锁定原厂、不允许回退。

**Harness。** 自写的 agent loop，三个工具：`list_files`、`read_file`（分页读取）、`run_python`（断网，120 秒超时）。上限 60 步，同一调用连续重复 3 次即终止。

**评分。**
- 代码检查（[`scripts/grade_ib.py`](scripts/grade_ib.py)）：数字、表格结构、配色、页码、脚注和重叠，参考答案满分，改错一处只有对应检查失败。
- 人工盲评（[`review/RUBRIC.md`](review/RUBRIC.md)）：文件随机编号，对照原版判断更好、相当或更差（参考 GDPval）；案例内 5 份排序；错误分 15 类，轻微、严重、致命各扣 1、5、25 分（参考 MQM）。

<details>
<summary><b>Prompt 原文（所有模型相同）</b></summary>

系统提示词（[`scripts/run_ib.py`](scripts/run_ib.py) 中的 `SYSTEM`）：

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

用户消息（`USER`）：

````text
The MD's brief is in 00_brief.md; the template and data files are in the same folder. Please build the pages.
````

题面：每个案例的 `00_brief.md`，以 MD 口吻写成，约 1000 到 1300 个英文词，例如 [MS-1](data/task_files_ib/MS-1/00_brief.md)。

输出被截断时的提示（[`harness/agent.py`](harness/agent.py)，每次运行最多 2 次，所有模型相同）：

````text
Your last reply was cut off at the output length limit before any tool call was sent. Send smaller pieces of code: build the deck over several run_python calls.
````

收尾提示（只用于报告第 5 节的消融实验，`--budget-notice 45`）：

````text
Step budget: you have used {step} of {max_steps} steps. If the deliverable is complete, stop checking and send your final ```json reply now. Otherwise finish the remaining work and reply within the next {max_steps - step} steps.
````

`prompts/` 目录中是前期计算题（L1 到 L5）的提示词，与 PPT 案例无关。

</details>

## 4. 仓库结构

| 路径 | 内容 | 报告章节 |
|---|---|---|
| `data/task_files_ib/<案例>/` | 模型拿到的全部输入：题面 `00_brief.md`、数据文件、模板 | 2 |
| `scripts/run_ib.py` | 运行案例；prompt 在文件开头 | 2 |
| `harness/`，`config/models.json` | agent loop、工具、模型和服务商设置；`agent.py` 的 `budget_notice_at` 是收尾提示 | 2，5 |
| `data/gold/ib_*.json`，`scripts/grade_ib.py` | 标准答案（含原版四舍五入的容差）和 497 项代码检查 | 2，3 |
| `scripts/ib_*_pack.py`，`scripts/ref_ib_*.py` | 从原版反推输入；生成参考答案 PPT，并可注入错误来测试判分器 | 2 |
| `results/ib_pilot/` | `runs.jsonl` 每次运行的得分和失败项，`traj/` 完整 trajectory，`files/` 交付的 PPT，`superseded/` Gemini 撞上输出上限的首次运行 | 3，4 |
| `review/` | 盲评标准 `RUBRIC.md`、原始评分 `human_scores.json`（盲评编号）、揭盲对照 `blind_key.json` | 2，3 |
| `report/per_deck_scores.md` | 20 份逐份打分、14 个致命错误、代码检查的漏判和误判 | 3，4 |
| `scripts/analyze_human_scores.py` → `report/human_eval_summary.md` | 揭盲汇总：排名、扣分分项、违反题面和惯例、评分人标注和 AI 复核补充 | 3，7 |
| `scripts/analyze_insights.py` | 第 4 节的相关系数、MS-1 表格边距、长题组花费 | 4 |
| `scripts/make_figures.py` → `report/figures/fig1` 到 `fig4` | 报告图 1、2、3、5；步数和每步用时从 trajectory 计算 | 3，4 |
| `scripts/make_compare_figs.py` → `report/figures/fig5_*.jpg` | 报告图 4a 到 4d；输入是 `report/figures/render/` 下的 PowerPoint 截图 | 4.1 |
| `results/ib_stop_ctrl/`，`results/ib_stop_notice/` | 收尾提示消融，各 3 次 | 5 |
| `results/` 其余目录，`report/tables.md` | 前期 37 道计算题（含 L4-M2、K1、K2），`scripts/summarize*.py` 汇总 | 2，4.4，5 |
| `scripts/build_report_html.py`，`scripts/count_words.py` | 由 `REPORT.md` 生成 HTML；字数统计 | |

报告第 4.3 节引用的 trajectory：[`results/ib_pilot/traj/deepseek__deepseek-v4-pro-0813/GS-1_r1.json`](results/ib_pilot/traj/deepseek__deepseek-v4-pro-0813/GS-1_r1.json)；第 4.4 节的 L4-M2：[`results/l4_pass1/traj/deepseek__deepseek-v4-pro-0813/M2_r1.json`](results/l4_pass1/traj/deepseek__deepseek-v4-pro-0813/M2_r1.json)。

## 5. 复现

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 不调用模型：重算人工评分汇总、第 4 节数字和图
.venv/bin/python scripts/analyze_human_scores.py review/human_scores.json
.venv/bin/python scripts/analyze_insights.py
.venv/bin/python scripts/make_figures.py

# 用 mock client 跑通流程，不花钱
.venv/bin/python scripts/run_ib.py --tag try --cases GS-1 --models "DeepSeek V4 Pro" --max-cost 0 --mock

# 真实运行：在 .env 中设置 OPENROUTER_API_KEY（见 .env.example），必须给出花费上限
.venv/bin/python scripts/run_ib.py --tag try --cases GS-1 --models "DeepSeek V4 Pro" --max-cost 1 --run-cap 0.5
```

全部实验的总花费为 $35.95，其中 PPT 研究 $9.23。

## 6. 局限

- 每个案例每个模型只运行 1 次，结果只能说明方向，不足以判断显著性。
- 评分人 1 名，了解研究假设。
- harness 和判分器由 Claude Code 协助编写，被测模型中也有 Claude。AI 复核补充（Claude Code 找到、经评分人确认的条目）占总扣分的 16%，排序已对照只看评分人标注的结果。

## 7. 数据说明

- 原版投行页面及由它生成的对照页只用于本地评分，不在仓库中。原始材料是 SEC EDGAR 上公开的 SC 13E-3 附件。`report/figures/render/` 中的“正确答案”是按标准答案重建的页面，不是原版。
- 下载的 10-K、10-Q 原文（约 130 MB）不在仓库中，可用 `scripts/fetch_10q.py` 等脚本从 EDGAR 重新下载。计算题的输入摘录自这些公开文件，其中出现的银行名称是公司的贷款方或承销商，与 board deck 案例无关。
- 盲评用的 PPT 副本与 `results/ib_pilot/files/` 中的文件相同，只清除了作者字段。试运行目录（`*_mock`、`*_smoke`、`smoke*`）未收录。
- trajectory 中的本机路径已替换为 `/Users/USER`。

## 8. 引用

```bibtex
@misc{ibdeckagenteval2026,
  title  = {IB Deck Agent Eval: Evaluating LLM Agents on Investment-Bank Board Deck Delivery},
  author = {LuLu1016},
  year   = {2026},
  url    = {https://github.com/LuLu1016/ib-deck-agent-eval}
}
```
