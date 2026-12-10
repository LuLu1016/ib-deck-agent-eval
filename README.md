# 投行 board deck 交付评测

DeepSeek V4 Pro 与 GPT-6.2 Sol、Claude Sonnet 5.5、Gemini 4 Hydrogen、Qwen4 Max 的对比。报告全文见 [REPORT.md](REPORT.md)；带图的单文件版本见 [report/report_final.html](report/report_final.html)（下载后用浏览器打开）。

![核心指标](report/figures/fig1_key_metrics.png)

## 报告内容在哪里

| 路径 | 内容 | 报告章节 |
|---|---|---|
| `data/task_files_ib/<案例>/` | 模型拿到的全部输入：题面 `00_brief.md`、数据文件、模板 | 2 |
| `scripts/run_ib.py` | 运行案例；系统提示词 `SYSTEM` 和用户消息 `USER` 在文件开头 | 2 |
| `harness/`，`config/models.json` | Agent loop、三个工具、模型和服务商设置；`agent.py` 的 `budget_notice_at` 是收尾提示 | 2，5 |
| `data/gold/ib_*.json`，`scripts/grade_ib.py` | 标准答案（含原版四舍五入的容差）和 497 项代码检查 | 2，3 |
| `scripts/ib_*_pack.py`，`scripts/ref_ib_*.py` | 从原版反推输入；生成参考答案 PPT，并可注入错误来测试判分器 | 2 |
| `results/ib_pilot/` | `runs.jsonl` 每次运行的得分和失败项，`traj/` 完整 trajectory，`files/` 交付的 PPT，`superseded/` Gemini 撞上限的首次运行 | 3，4 |
| `review/RUBRIC.md`，`review/human_scores.json`，`review/blind_key.json` | 人工盲评标准、原始评分（盲评编号）、揭盲对照 | 2，3 |
| `report/per_deck_scores.md` | 20 份逐份打分、14 个致命错误、代码检查的漏判和误判 | 3，4.1，4.2 |
| `scripts/analyze_human_scores.py` → `report/human_eval_summary.md` | 揭盲汇总：排名、扣分分项、违反题面和惯例、评分人标注和 AI 复核补充 | 3，7 |
| `scripts/analyze_insights.py` | 第 4 节的相关系数、MS-1 表格边距、长题组花费；步数和每步用时由 `make_figures.py` 从 trajectory 计算 | 4 |
| `scripts/make_figures.py` → `report/figures/fig1` 到 `fig4` | 图 1、2、3、5 | 3，4 |
| `scripts/make_compare_figs.py` → `report/figures/fig5_*.jpg` | 图 4a 到 4d：正确答案、DeepSeek、GPT 同页对比；输入是 `report/figures/render/` 下的 PowerPoint 截图 | 4.1 |
| `results/ib_stop_ctrl/`，`results/ib_stop_notice/` | 收尾提示消融，各 3 次 | 5 |
| `results/` 其余目录，`report/tables.md` | 前期 37 道计算题（含 L4-M2、K1、K2），`scripts/summarize*.py` 汇总 | 2，4.4，5 |
| `scripts/build_report_html.py`，`scripts/count_words.py` | 由 `REPORT.md` 生成 HTML；字数统计 | |

第 4.3 节引用的 trajectory：`results/ib_pilot/traj/deepseek__deepseek-v4-pro-0813/GS-1_r1.json`；第 4.4 节的 L4-M2：`results/l4_pass1/traj/deepseek__deepseek-v4-pro-0813/M2_r1.json`。

## 复现

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 不调用模型：重算人工评分汇总、第 4 节数字和图
.venv/bin/python scripts/analyze_human_scores.py review/human_scores.json
.venv/bin/python scripts/analyze_insights.py
.venv/bin/python scripts/make_figures.py

# 用假客户端跑通流程，不花钱
.venv/bin/python scripts/run_ib.py --tag try --cases GS-1 --models "DeepSeek V4 Pro" --max-cost 0 --mock

# 真实运行需要 .env 里的 OPENROUTER_API_KEY，且必须设花费上限
.venv/bin/python scripts/run_ib.py --tag try --cases GS-1 --models "DeepSeek V4 Pro" --max-cost 1 --run-cap 0.5
```

## 没有放进仓库的内容

- 原版投行页面及由它生成的对照页：只用于本地评分。原始材料是 SEC EDGAR 上公开的 SC 13E-3 附件，案例用代号 JPM-1、GS-1、BOFA-1、MS-1 表示。`report/figures/render/` 中的“正确答案”是按标准答案重建的页面，不是原版。
- 下载的 10-K、10-Q 原文（约 130 MB）：可用 `scripts/fetch_10q.py` 等脚本从 EDGAR 重新下载。计算题的输入摘录自这些公开文件，其中出现的银行名称是公司的贷款方或承销商，与 board deck 案例无关。
- 盲评用的 PPT 副本：与 `results/ib_pilot/files/` 中的文件相同，只清除了作者字段。
- 试运行目录（`*_mock`、`*_smoke`、`smoke*`）。
- trajectory 中的本机路径已替换为 `/Users/USER`。
