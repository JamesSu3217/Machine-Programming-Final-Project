### 4.3 Liar's Dice（`liars-dice/initial-baseline`）

#### 4.3.1 运行台账

逐题权威文件是 `results/four_models_72/matched.csv`（1,152 行 = 4 模型 × 思考关/开 × 2 方法 × 72 题；`ea22a2a` 与 `44115c7` 中内容相同）。运行 ID 记为 `D/<模型>/<off|on>`。下表每行的计数由本审查从 `matched.csv` 重算（E-X01、E-X05），并与子审计的独立重算一致（E-D02）。

| 运行 ID | Direct ✓ | WebPPL 首次 ✓ | WebPPL 最终 ✓ | 首次能运行 | 收到反馈 / 修复成功 | API 调用（D / W） | token（D / W） | 异常明细 |
|---|---:|---:|---:|---:|---|---|---|---|
| `D/claude/off` | 35 | 67 | 67 | 72 | 0 / 0 | 72 / 72 | 150,595 / 133,700 | Direct 2 次 `stop=refusal`（Q64、Q65），计错；WebPPL 5 个 `wrong_distribution` |
| `D/claude/on` | 69 | 64 | 64 | 72 | 0 / 0 | 72 / 72 | 560,791 / 150,819 | WebPPL 8 个 `wrong_distribution`；72 次 WebPPL 调用里只有 38 次产生思考 token |
| `D/gpt/off` | 11 | 31 | 32 | 70 | 2 / 1 | 72 / 75 | 41,868 / 82,875 | WebPPL 39 个 `wrong_distribution`，全部恰为 0 或 1 |
| `D/gpt/on` | 67 | 71 | 71 | 72 | 0 / 0 | 72 / 72 | 211,274 / 102,040 | Direct 2 次正常结束但无可解析数值 |
| `D/deepseek/off` | 28 | 37 | 47 | 47 | 25 / 10 | 72 / 112 | 309,588 / 186,667 | 最终 11 个程序始终未运行；Direct 1 次无数值 |
| `D/deepseek/on` | 71 | 60 | 71 | 61 | 11 / 11 | 72 / 83 | 970,402 / 385,132 | 无截断 |
| `D/glm/off` | 16 | 18 | 27 | 35 | 37 / 9 | 72 / 139 | 294,677 / 229,439 | **Direct 8 次在 16,000 token 处截断**；最终 23 个程序始终未运行 |
| `D/glm/on` | 52 | 50 | 56 | 64 | 8 / 6 | 72 / 80 | 3,048,938 / 641,299 | **Direct 15 次在 64,000 token 处截断**（输出 64,000、思考 63,998）；WebPPL 16 个 `wrong_distribution`，14 个恰为 1.0 |

- 计划数 = 实际数，16 个单元各 72 题，键 `(model, setting, method, case)` 唯一，无缺失、无重复（E-X05）。
- 参数（`ldice/textbook/models.json`、各 provider 脚本，【直接观察】）：模型 ID `claude-sonnet-5-5`、`gpt-6.1-terra`、`deepseek-flash`、`glm-5.2`；输出上限 16,000 / 64,000；不发送 temperature；最多 2 次修复。`models.json` 里 Claude、GPT 条目写着 `provider: "bedrock"`，但 `sonnet_pilot.py` 的默认值和 `scripts/report_sonnet55_72.py:50` 的断言都是 `anthropic`，GPT 脚本直连 `api.openai.com`（E-D05）。实际走哪条路由只有被忽略的 `runs/` 里的记录能证明，本审查未见到。
- **运行日期未知**：公开 CSV 没有任何调用时间戳，只能由提交时间给出上界：Sonnet、DeepSeek ≤ 12-19 21:51；Terra、GLM pilot ≤ 12-20 07:05；GLM 其余 ≤ 12-20 18:33。
- **运行所用代码 SHA 未知**：题面、答案、提示词模板和判分代码自 `07f722c`（12-19）起没有变化（E-D04），所以四个模型在仓库层面用的是同一套题和模板；但“实际发出的提示词与仓库模板相同”只有报告脚本里的断言作间接证据。
- GLM 的 288 个 trial 由 smoke（1）、pilot（48）、batch1–9（239）顺序拼成，每个（题，条件）只被一个批次覆盖；已删除的 `results/glm_pilot`、`results/glm_on_t14`、`results/terra_pilot` 与最终表对应行逐值相同（E-D06）。没有发现按准确率取舍批次的证据。缓存按请求体哈希寻址，同一请求只存一次回复；“是否有人删缓存后重取”无法从仓库判断。

#### 4.3.2 关键数字复算

| 报告位置 | 报告值 | 复算值 | 结论 |
|---|---|---|---|
| `full_results.tex` Dice 8 行（n、Direct、First、Final、Runs、Recovered、Δ、Tokens） | 见表 | 全部相同 | 一致（E-X01、E-D02） |
| 95% CI（34 个 position 聚类，10,000 次） | 见表 | 用仓库内 `compare72.py:126–146` 的算法和种子可逐位复现；本审查换实现和种子，端点差 ≤0.6pp | 一致 |
| results.tex:14 思考关 15–44pp | 15.3–44.4 | 同 | 一致 |
| results.tex:39 T1–T4 合并 80 / 73 of 120（关），118 / 109（开） | — | 80 / 73，118 / 109 | 一致（E-M05） |
| results.tex:41–42 组合族 10/168 vs 100（关），141 vs 153（开），token 0.23 | — | 10 / 100，141 / 153，910,916 / 3,923,545 = 0.232 | 一致 |
| results.tex:43–44 GLM 22/42，15 次触顶，WebPPL 答对其中 9 题 | — | 22，15（输出全为 64,000），9 | 一致（E-X05） |
| **results.tex:72 “107 of 576 programs run and are wrong”** | 107 | **106** | **差 1**。DeepSeek 思考关 Q66（`E48_dual_3_1`）预测 0.70559、目标 0.69883，在 τ 容差内被计为正确，同时因分布状态为 `wrong_distribution` 又被数进 107。435 + 107 + 35 = 577 ≠ 576 |
| results.tex:73 “72 of the 107 return exactly 0 or 1” | 72 / 107 | 72 / 106 | 分子一致，分母同上 |
| results.tex:73 正确答案都在 (0.07, 0.92) | — | 0.0737–0.9109 | 一致 |
| results.tex:76–77 Claude 13 个静默错误，11 个 misattribution，其中 10 个 Direct 正确 | 13 / 11 / 10 | 13 / 11 / 10 | 数值一致；机制表述见 4.3.4 |
| results.tex:80、82 决策 217 vs 225（关），277 vs 270（开） | — | 同 | 一致 |
| appendix.tex:250 题族数 3/15/6/6/6/12/12/12 | — | 同 | 一致 |
| appendix.tex:253–254 设计检查 | — | 三族各 6/6 分布在 0.5 两侧；配对题最小位移 0.075；捷径最小偏差 2.06τ | 一致（E-D03） |
| appendix.tex:61 1e-6 下 Claude 思考开的差距反转 | — | Direct 5/72，WebPPL 64/72 | 一致 |
| appendix `tab:pilot`（48 题早期 pilot） | 见表 | 从 `ea22a2a:liars-dice/results/cross_model/scores.jsonl` 取回后复算，12 个数全部相同 | 一致，但数据**只在历史提交**（E-D07） |
| checklist.tex:117 约 $10 + CNY 112 | — | USD 10.46，CNY 111.98（按标价估算） | 一致 |

72 题参考答案：子审计自写穷举（精确分数，枚举 6^n 个有序骰面和类型）与 `dataset/answers.jsonl` 72/72 完全相同，题面、答案可由入库生成器按固定种子逐字节重建（E-D03）。“An independent WebPPL enumeration confirms every answer to within 1e-9”（appendix.tex:247）有代码（`scripts/build_dataset.py:35–40`），**没有运行记录**，本机也未执行 WebPPL，判为证据不足。

#### 4.3.3 证据断点

报告结论 → `paper_numbers.py` / `make_tables.py`（本机，未推送）→ `matched.csv`（已推送，可复算）→ **断点** → 模型原始回复、生成的 WebPPL 程序、逐次调用记录（在被忽略的 `runs/`，不在仓库）。因此：

- “预测值 → 判分 → 汇总 → 论文数字”这一段已全量独立复算。
- “回复文本 → 预测值”（答案抽取、程序执行、状态、token、stop 原因）无法复核。
- 39 个 GPT、30 个 GLM 的 0/1 退化程序成因无法核实，报告自己也说明了这一点（results.tex:74）。

#### 4.3.4 需要降级或补充披露的表述

1. **misattribution 的证据层级**。“11 个程序用 observer 的点数给 bid 加权”（results.tex:76）是对源码的陈述，而源码不在仓库。可公开验证的只有：这 11 个预测值与同一局面随机策略题的参考答案相差 <1e-6（E-X07），以及 `failures.csv` 里“只改一处后恢复精确答案”的记录值。此外这 11 例是 **6 道共用同一模板的 T1/T2 题在两个思考设置下的重复**（关 5、开 6）；另 2 道措辞不同的 T3 private-hand 题 Claude 4/4 全对，其他三个模型没有一例出现同样的数值模式。附录的代码清单已注明是示意而非模型原文。
2. **题族设计的事后性未披露**。`EXPERIMENTS.md`：“The first 24 questions informed the design of the remaining 48”；`ea22a2a:liars-dice/data/extension48/README.md:9`：“The original results informed this design. The extension deliberately emphasizes diagnostic problems”。nested、sensor、dual 三族（36 题）是在看过前 24 题的结果后加入的，而“10/168 对 100”主要来自这三族。具体题目的抽取只看 oracle、不看模型输出。报告对 two-street 写了“designed after we saw ceiling effects”，对 Dice 没有相应说明。
3. **已做未报的消融**。`ea22a2a:liars-dice/results/sonnet55_72/ablation24/` 是加了“避免 JavaScript 数组回调”等指引的 Enhanced 提示词，只在 Sonnet 5.5、24 题上做过，结果持平（关 22/24 对 22/24，开 21/24 对 22/24）。该目录在 `44115c7` 被删除，报告没有提到，而 discussion.tex:11 推测这类提示“might prevent many”。这项消融是在本来没有运行失败的模型上做的，对该推测既不支持也不否定。
4. **pilot 表的解读**。Sonnet 4.6 的 16/48 来自 1e-6 口径和事后抽取；同一批回答按 τ 口径是 48/48，且它实际写了解释（违反 answer-only 指令）。“禁止推理使直接作答几乎无用”只被 Haiku 4.5 和 DeepSeek V3.2 两行支持。pilot 用 temperature 0.5、另一套 48 题，报告未写。
5. **截断与拒答**。GLM 思考关的 8 次 16k 截断、Claude 的 2 次 refusal 没有在正文出现；“thinking off 时 Direct 的失败是算错”对 GLM 不完全成立（56 个失败里 8 个是截断）。
