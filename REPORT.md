# 投行 board deck 交付评测：DeepSeek V4 Pro 与四个主流模型对比

作者：陆露 | 日期：2026-12-10 | 代码、数据和 trajectory：[GitHub 仓库](https://github.com/LuLu1016/ib-deck-agent-eval)

## 摘要

本文以 SEC 公开的 4 份投行 board deck（take-private 交易中提交董事会的估值材料）为标准答案，反推输入数据，让五个模型在同一 harness 下各做 3 页 PPT，用 497 项代码检查和人工盲评打分。

1. **计算已不是瓶颈，差距出现在 render 之后。** 代码检查通过率只差 6.2 个百分点，人工扣分差 5.6 倍；14 个致命错误中 12 个是内容出界或遮挡，只有 GPT 没有致命错误。
2. **代码检查是有偏的代理指标**，只查出人工所标错误的 19%。
3. **DeepSeek 最便宜，但交付不稳定。** 4 个案例共 $0.35，不到 GPT 的四成；但只有 2 个在 60 步内答复，总用时是 GPT 的 13 倍。

**排序：** GPT-6.2 Sol > Claude Sonnet 5.5 > Gemini 4 Hydrogen > Qwen4 Max > DeepSeek V4 Pro。

## 1. 引言

- **研究问题：** 在投行 board deck 这一真实场景中，Agent 能否从原始数据算出估值，并按时交付可直接使用的 PPT？差距来自哪里？
- **为什么选这个场景：** 我曾在纽约一家投行的 AI Infra 组担任 IB 分析师。board deck 同时考计算、工具使用、模板与行业惯例、长程规划和自查。

本文写给 DeepSeek Agent 产品与模型团队：第 3 节给出完成情况和排序，第 4 节解释原因，第 6.2 节讨论模型变强后评测如何调整。

## 2. 方法

**任务。** 前期 37 道 10-K 计算题加难 6 轮后，五个模型正确率仍在 90% 以上，没有区分度（第 5 节）。因此改用 SEC SC 13E-3 附件中两宗交易的 4 份 board deck，记为案例 1（JPM-1）到案例 4（MS-1）。我从原版反推底层数据，模型自行计算并做成 3 页。

**输入。** 共用的系统提示词设定分析师角色、工具和 60 步上限，要求交付前自查；用户消息只有一句（英文），大意是“题面在 `00_brief.md`，请做出这几页”。题面以 MD 口吻写成，约 1000 到 1300 个英文词，规定版式、色值、脚注和逐页内容，数据另附 6 到 9 个文件。题面写得细是为了评分有据，代价是比真实指令长得多（第 6.2 节）。

**控制变量。** 同一 harness、提示词和三个工具（列文件、读文件、断网运行 Python），不为任何模型调优。DeepSeek 因账户隐私设置只能走第三方托管（限 fp8 或 bf16），其余为原厂接口。

**评估。** 代码检查覆盖数字、表格结构、配色、页码、脚注和重叠，参考答案满分。人工盲评对照原版判断优劣（参考 GDPval），案例内排序，错误分 15 类，轻微、严重、致命各扣 1、5、25 分（参考 MQM）。

## 3. 结果

### 3.1 主要指标

每个模型每个案例运行 1 次，评分人 1 名。成本和用时为 4 个案例合计，粗体为最优。

| 模型 | 按时答复 | 人工平均排名 | 致命错误 | 代码检查 | 总成本 | 总用时（分钟） | 与原版相当 |
|---|---|---|---|---|---|---|---|
| GPT | **4/4** | **1.2** | **0** | **98.2%** | $0.91 | **12.4** | **1/4** |
| Claude | **4/4** | 2.5 | 3 | 96.8% | $2.60 | 19.5 | 0/4 |
| Gemini | **4/4** | 3.0 | 3 | 97.2% | $3.17 | 20.7 | 0/4 |
| Qwen | **4/4** | 3.8 | 3 | 95.6% | $1.69 | 49.7 | 0/4 |
| DeepSeek | 2/4 | 4.5 | 5 | 92.0% | **$0.35** | 164.2 | 0/4 |

![图 1](figures/fig1_key_metrics.png)

图 1：代码检查差距小，人工扣分、成本和用时差距大。

![图 2](figures/fig3_cost_quality.png)

图 2：DeepSeek 最便宜，但质量最低、用时最长。

### 3.2 排序与理由

| 排名 | 模型 | 理由 |
|---|---|---|
| 1 | GPT | 唯一没有致命错误，两两胜率 94%，最快 |
| 2 | Claude | 3 个案例前二，步数最少；但案例 4（MS-1）有 3 个致命错误 |
| 3 | Gemini | 略好于 Qwen，但成本最高 |
| 4 | Qwen | 较慢，案例 2（GS-1）三页标题都出界 |
| 5 | DeepSeek | 成本最低，但 2/4 按时答复，致命错误最多 |

第 3、4 名差距很小（评分人标注扣分每份 27.0 对 27.5）。

## 4. 分析

### 4.1 错误归因

![图 3](figures/fig2_penalty_source.png)

图 3：除 GPT 外，layout 扣分占总扣分的 58% 到 83%。

14 个致命错误中，10 个是表格或文字 render 后出界、压住注释，2 个是标签或标题遮挡，图表系列错误和数据标签错误各 1 个。

图 4 对比同一页的正确答案、DeepSeek 和 GPT。

![图 4a](figures/fig5_ms1_table.jpg)

图 4a：GPT 把单元格上下边距设为 0，DeepSeek 保留默认边距，每行多约 0.1 英寸，累积后出界（相关性观察，未做对照）。

![图 4b](figures/fig5_gs1_table.jpg)

图 4b：DeepSeek 查过重叠，但只比较声明尺寸。

![图 4c](figures/fig5_jpm1_chart.jpg)

图 4c：DeepSeek 的错误影响阅读，GPT 的主要影响美观。

![图 4d](figures/fig5_ms1_dcf.jpg)

图 4d：数值算对，表头写错，读者会读错数。

### 4.2 代码检查为什么偏离人工判断

代码检查读文件里声明的属性，人看 render 后的页面，两者因此会分歧：图 4b 的表格按声明放得下，render 后被撑高出界（漏判）；案例 4（MS-1）中 GPT 的表格声明出界，render 后放得下（误判）。两种排名的相关性从 0.97（案例 1（JPM-1））到 0.29（案例 3（BOFA-1））不等；案例 3 中 DeepSeek 代码检查并列第一，人工排名却最后。

### 4.3 DeepSeek 的 trajectory：慢在哪里，为什么停不下来

![图 5](figures/fig4_trajectory.png)

图 5：案例 2（GS-1）中 DeepSeek 前 35 步用时 51.6 分钟（含 25.6 分钟卡顿）并已保存三页，之后 25 步仍在检查，到上限未答复。

- **现象：** DeepSeek 共 203 步，每步 49 秒；GPT 共 52 步，每步 14 秒。工具报错率相近（13% 和 12%）。
- **证据：** 案例 2（GS-1）中，它第 26 到 32 步反复调试表格合并，第 33 步遇到 25.6 分钟托管卡顿，第 35 步保存三页；此后一直做重叠检查，但只比较声明尺寸（图 4b）。
- **推测：** 它愿意自查，但缺少预算意识，也没有可信的“通过”信号，所以停不下来。
- **验证方法：** 提供 render 截图工具，看步数和致命错误是否同时下降。

### 4.4 其他发现

- **低单价会被步数抵消。** 计算题长题组（K2、E2、DR、DL）中，DeepSeek 每题 $0.13 到 $0.28，高于 GPT 的 $0.02 到 $0.15。
- **数据缺失时不报告。** L4-M2 删去期末股数后，其他模型报告缺失，DeepSeek 用加权平均股数顶替并照常给出 EV。只有一例，需更多样本验证。

## 5. 消融与未奏效的尝试

**步数将尽时提示收尾。** 案例 2（GS-1）第 45 步给 DeepSeek 加一条提示：已完成就直接答复。按时答复从 2/3 到 3/3，得分不变。每组只有 3 次，只能说明没有副作用。

**未奏效的尝试。** 计算题区分不出模型（第 2 节）；题面歧义会造成假差距：K1 措辞有歧义，通过率 45%，只改措辞的 K2 升至 95%。

## 6. 结论与建议

### 6.1 给 DeepSeek 的建议

| 建议 | 依据 | 验证指标 |
|---|---|---|
| 支持图片输入，提供 render 截图工具 | 12/14 个致命错误 render 后才可见 | 致命错误数、步数 |
| 训练时奖励在预算内交付 | 2/4 未答复 | 按时答复率 |
| 奖励如实说明数据缺失 | L4-M2 | 如实报告率 |
| Harness 步数将尽时提示收尾 | 第 5 节 | 按时答复率 |

### 6.2 模型变强后，评测如何调整

1. **用更短的真实 prompt 重测。** 同一案例准备详细和简短两版题面，看违反行业惯例的扣分增加多少。
2. **以真实工作成果为标准答案**，避免自拟规范被逐条满足。
3. **把能否交付作为首要指标：** 按时答复、文件能打开、版面放得下。
4. **以 render 结果判分**，用人工标注校准看图的 LLM-as-judge。
5. **测信息不全时的行为和多次运行稳定性**（如 Pass^k）。

## 7. 局限

- 每案例只运行 1 次，结果只说明方向。
- 评分人 1 名且了解研究假设。harness 和判分器由 Claude Code 协助编写，AI 复核补充占扣分 16%，排序已对照只看评分人标注的结果。
- 总花费 $35.95，其中 PPT 研究 $9.23。

## 附录：溯源索引

| 内容 | 仓库位置 |
|---|---|
| 题面、数据和模板 | [data/task_files_ib/](https://github.com/LuLu1016/ib-deck-agent-eval/tree/main/data/task_files_ib) |
| 提示词、harness 与模型设置 | [scripts/run_ib.py](https://github.com/LuLu1016/ib-deck-agent-eval/blob/main/scripts/run_ib.py)，[config/models.json](https://github.com/LuLu1016/ib-deck-agent-eval/blob/main/config/models.json) |
| 标准答案与代码检查 | [data/gold/](https://github.com/LuLu1016/ib-deck-agent-eval/tree/main/data/gold)，[scripts/grade_ib.py](https://github.com/LuLu1016/ib-deck-agent-eval/blob/main/scripts/grade_ib.py) |
| 运行记录、trajectory、交付的 PPT 和收尾提示实验 | [results/](https://github.com/LuLu1016/ib-deck-agent-eval/tree/main/results) |
| 盲评标准、原始评分和逐份扣分 | [review/](https://github.com/LuLu1016/ib-deck-agent-eval/tree/main/review)，[report/per_deck_scores.md](https://github.com/LuLu1016/ib-deck-agent-eval/blob/main/report/per_deck_scores.md) |
| 统计与作图脚本 | [scripts/](https://github.com/LuLu1016/ib-deck-agent-eval/tree/main/scripts) |
| 计算题与 L4-M2、K1、K2 | [report/tables.md](https://github.com/LuLu1016/ib-deck-agent-eval/blob/main/report/tables.md) |
