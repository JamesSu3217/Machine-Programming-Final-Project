# 在什么条件下，生成并执行 WebPPL 能比直接作答多答对题？

建议以工作流比较为主线。论文的贡献是测出差异发生在哪一步、对哪些模型和评分指标成立。不同任务保留不同的题型、标准和实验单位。模型出现相反方向的结果时，保留它们并量化它们对结论的影响。

## 一、正文的取舍

| 位置 | 要回答的问题 | 放什么 | 避免的推论 |
|---|---|---|---|
| 引言末段 | 一次生成和带执行反馈的流程能否得出相同结论？ | Direct、WebPPL 首次、WebPPL 最终三个终点 | 外部求解、语言特性和重试预算各自的因果贡献 |
| 方法表 | 三个任务的共同点和差异是什么？ | 输入、输出、评分、聚类单位、样本数和反馈条件 | 全局难度排名 |
| 图一 | 哪些模型的差值跨过零？ | 32 格全部出现，仅标最终差值，首轮留空心点 | 用胜出格数做显著性检验 |
| 结果一 | 首次形式化有没有优势？ | Dice 组合题与首次答对数，另报全题库 | 将事后扩展集视作独立验证 |
| 结果二 | 最终差距在什么情况下出现？ | Textbook 有效输出分解及同源题比较 | 把无数值直接当成截断，把条件准确率当作因果效应 |
| 结果三 | 换模型或换目标后是否仍成立？ | Poker 概率分布与决策并列，保留正反结果和天花板 | 从分布预测推断实战策略更优 |
| 附录 | 读者能否检查上述取舍？ | 全部计数、区间、容差、题族、错误状态、额外模型与更正记录 | 隐去对结论有实质影响的限制 |

![Paired differences](workflow_gaps.png)

**图注建议**　Each row compares WebPPL with a single direct answer on the same items. Open circles show the first attempt and filled circles the final score after up to two execution or format repairs. Lines connect observed scores and do not denote uncertainty. All failures remain in the denominator. The supplement reports intervals clustered by seed or position. Scoring criteria differ across tasks.

## 二、可直接使用的英文稿

### Suggested title

Formalize or Answer Directly? When Execution Feedback Changes the Comparison in Probabilistic Reasoning

### Abstract draft

We compare direct numerical answers with generated WebPPL programs on textbook probability problems, Liar’s Dice, and Texas Hold’em. We evaluate four model families on the same items within each benchmark and report both the first program and the final result after up to two repairs. On the textbook set with thinking enabled, every model scored below direct answering on the first attempt and above it after repairs. Of the 140 additional correct responses in aggregate, 128 came from the net difference on pairs with a missing output. On a diagnostic subset of Liar’s Dice with thinking disabled, the first program already outperformed direct answering for all four models. In an exploratory two-street poker test, final programs matched more reference distributions but yielded fewer correct decisions. These results show how attempt limits, answer availability, and the choice of evaluation target affect comparisons of direct and program-based reasoning.

### Evaluation design

We preserve each task’s scoring rule and compare methods within model, thinking configuration, and task. Each trial pairs one direct response with the first program and the final program for the same question and sample index. Only execution or output-format failures qualify for feedback. The first-attempt comparison matches generation counts. The final comparison evaluates the deployed workflows under different retry allowances. Neither comparison controls for total tokens or execution cost. We retain unanswered trials in all primary denominators. We treat the four model families as fixed and resample entire textbook seeds or game positions, retaining all corresponding questions, repetitions, models, and methods. Intervals describe sensitivity to the observed mix of cases. They do not quantify variability across independent reruns or new models.

### Results

**The first program and the final program can lead to opposite conclusions.** With thinking enabled, all four models scored below Direct on their first textbook program and above it after repairs. Across 1,448 matched trials, Direct answered 1,212 correctly, the first program 1,139, and the final program 1,352. The final workflow gained 180 correct answers on problems missed by Direct and lost 40 in the opposite direction. In 151 of the gains, Direct had returned no usable answer. In 23 of the losses, WebPPL had returned no usable answer. The remaining 12 net gains came from 1,222 pairs with two usable outputs. This accounting describes where the observed difference occurs. It cannot predict what Direct would achieve with a larger output budget.

**The Dice advantage is visible before repair in a specific subset.** With thinking disabled, the first program answered 94 of 168 compositional trials correctly, compared with 10 for Direct and 100 after repair. The first-attempt advantage held for all four models. On T1–T4, the corresponding counts were 59, 80, and 73 out of 120. The compositional subset includes Joint, Nested, Sensor, and Dual. The latter three families were developed after early evaluations, so this comparison is exploratory. On the 18 paired positions in those three families, both variants were correct in 1 of 72 model–position combinations for Direct, 24 for the first program, and 27 for the final program. Claude accounted for 18 of the 27 complete successes, while GLM accounted for none.

**The poker result depends on both the model and the outcome.** With thinking enabled, Direct answered all 180 river trials correctly, leaving no room for an accuracy gain on this test. With thinking disabled on the exploratory two-street set, Direct, first programs, and final programs matched 36, 34, and 45 of 64 reference distributions, respectively. Final programs gained 13 correct predictions for GPT and six for GLM, tied for Claude, and lost ten for DeepSeek. The aggregate gain of nine became a loss of four when GPT was omitted. Under the same scoring protocol, Direct yielded 52 correct call/fold decisions and final programs yielded 47. These eight boards therefore provide limited support for a general decision advantage.

### Limits to interpretation

The three benchmarks differ in response formats, selection procedures, and feedback. Two-street boards were selected after the river study. The textbook evaluation used a 64,000-token output limit with thinking enabled. After the evaluation, a reference naming mismatch was corrected on 16 textbook items. Excluding those items preserved the positive final gap for all four models. Original game responses and generated programs were unavailable for independent replay. We report recorded outcomes and distinguish author-reported interventions from independently verified mechanisms. No comparison isolates a WebPPL-specific effect from external computation or matched-budget resampling.

## 三、诊断表怎样做

### 直接分解成可观测的事件

每一行都满足同一个等式，最终净增正确数 = Direct 无有效数值且 WebPPL 正确的次数 − WebPPL 无有效数值且 Direct 正确的次数 + 双方均有数值时的净增正确数。最后一项是计数差，不能直接加减条件准确率。

| 任务与设置 | 配对数 | 仅 Web 对 | 仅 Direct 对 | 双方都有数值时的净差 | 涉及缺失的净差 | 总净差 |
|---|---:|---:|---:|---:|---:|---:|
| Textbook On | 1,448 | 180 | 40 | +12 | +128 | +140 |
| Dice 组合 Off | 168 | 93 | 3 | +85 | +5 | +90 |
| Dice 组合 On | 168 | 20 | 8 | +1 | +11 | +12 |
| River Off | 180 | 9 | 25 | −7 | −9 | −16 |
| Two-street Off | 64 | 19 | 10 | +15 | −6 | +9 |

无有效数值可能对应拒答、截断、格式错误或程序无法执行。只有日志支持的样本才报告具体停止原因。双方均有输出是事后筛选的子集，保留全样本为主结果。更改 Direct 与 WebPPL 的重复采样配对方式可能改变两侧具体计数，净正确数差不变。

### 只在具备可比较对照的地方谈难度

- **Textbook** 使用 36 个同源且跨 T3/T4 的 seed，包含嵌套 20、计算 9、过程 7。每档 36 × 3 × 4 = 432 次。On 时 Direct 从 382 降至 332，WebPPL 最终从 404 降至 392。两方法的差距扩大 8.80 个百分点，按 seed 成组重采样的 95% 区间为 [3.01, 15.05]。首次生成的扩大值只有 3.01 个百分点，区间见 matched_scale.csv。Off 时最终扩大 6.48，区间 [−2.08, 15.28]。不要从两组各自的区间推断 On 与 Off 本身显著不同。此分析属于事后对照，不能确立单变量的连续难度曲线。
- **Dice** 使用题族和同局面变体。保持 T1–T4、Joint、Nested、Sensor、Dual 的原始名称。组合组与非组合组只用于描述，前 24 与后 48 的采集批次是另一维度。Nested、Sensor、Dual 各有 6 对。配对全对要求两个数值都正确，不能保证程序内部语义完全正确。
- **Poker** 报告 15 块 River 牌面各三策略和 8 块 Two-street 牌面各两风格。两套牌面、提示和选题规则都变了，不能把两套分数相减当成增加一轮的因果效应。Two-street Off 按整块牌面两个版本都答对计，Direct 16/32，WebPPL 首次 13/32，最终 17/32。相较于逐题 +9，整组只多 1 组。
- **模型异质性** 四模型不是随机抽样。按模型并排报告。Two-street Off 逐个去掉 Claude、GPT、DeepSeek、GLM 后的净差依次为 +9、−4、+19、+3，分母均为 48。留一法检验结论对模型构成的敏感性，不作为删除某模型的依据。

### 分清观察、诊断和解释

| 证据层级 | 可以写进论文 | 不应跨越的边界 |
|---|---|---|
| 结果可复算 | 缺少数值、有效但超容差、得分从错变对、输出恰为 0/1 | 从数值猜程序实现 |
| 行为测试 | 同局面两个条件都答对、决策一致、反序与改权重探针通过率 | 从有限探针推断程序等价 |
| 局部干预 | 有原程序、最小补丁、修改前后预测及复现记录时，报告特定逻辑对该样本造成的差异 | 从一次改动推断整类错误均属同一原因 |
| 分支作者已报告但无法独立重放 | 例如 Claude 的 13 例及 DeepSeek Q42，明确写为分支作者的离线诊断 | 宣称本次复核重新执行过原程序 |

Dice 采用主判分 correct。按该标准，576 个程序中 435 对、106 个有数值但错、35 个无数值。106 个中有 72 个输出 0 或 1，GPT 40、GLM 30、DeepSeek 2。这里“0 或 1”是观测到的输出特征，不能直接命名为某种建模错误。建议仅在附录放一张完整分类表。若要给机制案例，选有原件可重放的程序，原始分数保持不变。

### 推荐补充材料顺序

1. 32 个主单元的 Direct、首次、最终、配对及区间；Gemini/Qwen 仅列有完整两路结果的额外条件。注明各家 thinking 实现和反馈差异。
2. Textbook 16 题的原判、更正、整体剔除，保留变更时间线。更正后的最终差距 +9.67 pp，剔除后 +10.68 pp；剔除后 GPT 首次与 Direct 持平，其余三家首次落后。避免声称所有首次反转都对更正不敏感。
3. 分数容差敏感性。Poker Two-street Off 的净差从 TVD 0.001 的 +9，到 0.02 的 +4，再到 0.05 的 −3。后两项取自 RESEARCH_AUDIT §4.5.4。保持原始阈值为主指标。给出按模型的原始误差分布及有效输出率。
4. 按模型给总 token、修复 token 与延迟可用性。没有等预算直接重试时，只讨论现有工作流。
5. 探索性扩展集、缺失原始回复和可复现范围。公开可用的评分产物与生成原始回复所需的私有缓存分开列出。

## 四、论文和代码如何支持这些呈现选择

以下引用支持评测设计或呈现方式。表中的实验数值来自本项目，不是文献中的数据。代码为静态查阅，未运行外部仓库。

| 文献与实现 | 可借鉴的具体做法 |
|---|---|
| [HELM](https://arxiv.org/abs/2211.09110) · [RunSpec 源码](https://github.com/stanford-crfm/helm/blob/main/src/helm/benchmark/run_spec.py) | 评测场景、适配方式和指标分别声明。本项目的统一性来自实验问题与比较方式。 |
| [What are the best systems?](https://arxiv.org/abs/2202.03799) | 任务聚合可能改变结论。避免把不同阈值、采样次数和局面数的任务加成一个胜率。 |
| [BLInD](https://arxiv.org/html/2402.09614v2) · [QUITE](https://aclanthology.org/2024.emnlp-main.153/) | 直接推理与形式化求解的近邻工作。QUITE 按因果、证据、解释消除等结构分析推理能力，支持保留任务内结构标签。 |
| [LiveCodeBench](https://arxiv.org/abs/2403.07974) · [任务分派源码](https://github.com/LiveCodeBench/LiveCodeBench/blob/main/lcb_runner/runner/scenario_router.py) | codegeneration、selfrepair 独立调度，启发把首次和最终成绩分列。 |
| [InterCode](https://arxiv.org/abs/2306.14898) · [项目](https://intercode-benchmark.github.io/) | 直接研究带执行反馈的交互流程。将可反馈的错误和停止规则写入方法。 |
| [Is Self-Repair a Silver Bullet?](https://arxiv.org/abs/2306.09896) · [作者仓库](https://github.com/theoxo/self-repair) | 仓库的分析说明列出不同预算下的通过率和 token 统计。计入额外调用以后，修复收益需要比较预算。 |
| [CheckList](https://aclanthology.org/2020.acl-main.442/) · [测试类型源码](https://github.com/marcotcr/checklist/blob/master/checklist/test_types.py) | MFT、INV、DIR 分别对应基本功能、不变性、方向性。可用来解释反序、改权重和方向测试分别覆盖什么。 |
| [Contrast Sets](https://aclanthology.org/2020.findings-emnlp.117/) · [作者数据仓库](https://github.com/allenai/contrast-sets) | 在改动少量条件的相关变体上评测。整组全对是本项目选择的严格补充指标。 |
| [EvalPlus](https://arxiv.org/abs/2305.01210) · [评分源码](https://github.com/evalplus/evalplus/blob/master/evalplus/evaluate.py) | 分别保留 base_status 和 plus_status，扩展成功要求基础与附加测试都通过。对照原始概率判分和语义探针。 |
| [Adding Error Bars to Evals](https://arxiv.org/html/2411.00640v1) | 依据题目配对差与相关组处理不确定性。本项目采用成组 bootstrap，固定模型组合。 |
| [BIG-Bench Extra Hard](https://arxiv.org/abs/2502.19187) · [作者仓库](https://github.com/google-deepmind/bbeh) | 原测试饱和后单列更有区分度的扩展题。保留原题作为基准，并说明选题发生时间。 |
| [Are Emergent Abilities of Large Language Models a Mirage?](https://arxiv.org/abs/2304.15004) | 同一批预测在不同指标下可能产生不同表象。并列阈值准确率、连续误差和决策质量。 |

## 五、复算

在本目录运行 `python paired.py`，需要 Python、NumPy、Matplotlib。读取上级目录下 `audit_evidence_20261220/paper_repro_tip/data` 的四个 CSV 文件。无需模型调用。脚本对照原审计的 gaps.csv 校验 32 个主单元。图和表按四款共同模型生成；同一模型名按审计中的标签匹配，不能保证三个任务后端是同一修订。

- [paired.csv](paired.csv) 每行一个任务子集 × 模型 × 思考设置。All 汇总四款固定模型，任务子集互有重叠，不能加总。decision 行只报告最终决策，留空首次决策。decision 行的有效性依据概率输出状态判定。
- [matched_scale.csv](matched_scale.csv) 按同一个 seed 成组抽样，T4 减 T3。差距的变化为 (W4−D4)−(W3−D3)。每个 seed 下各有三次生成，不宣称随机数同步。
- [complete_sets.csv](complete_sets.csv) Dice 限 Q37–72 的 18 对；Poker 保留整块牌面的两种或三种变体。分母为模型与局面组合数，并非独立局面数。
- [主图 PDF](workflow_gaps.pdf) 和 [PNG](workflow_gaps.png)。区间为 10,000 次整组有放回抽样的百分位数，随机种子 727。重复抽样保留同组题目与四模型的共同波动。多项事后分析仅作描述，未经多重比较校正。小样本、饱和组的区间可能偏窄或退化。这里的结论针对题库和这四款模型。

