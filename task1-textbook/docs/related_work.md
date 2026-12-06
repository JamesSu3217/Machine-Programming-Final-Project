# 相近研究：题量、模型数、验证方法，以及对本项目的建议

2026-11-15 整理。数字都核对过原文或摘要页；只从摘要读到的、或只有二手总结的，在表里注明。

## 1. 相近研究一览

| 研究 | 做什么 | 题从哪来 | 题量 | 测了几个模型 | 怎么判对错 |
| --- | --- | --- | --- | --- | --- |
| **LCS-Bench**（NeurIPS 2026，教授组） | 教材 → Lean，整本书形式化 | Gallier, *Logic for Computer Science* | 327 个教材条目，派生出 5 个评测轨道，共 1,271 个实例（IAF 327、SSAF 116、IAF-D 327、DTP 420、ITP 81） | 14 个，分零样本、思考、智能体三种模式；IAF 每个评测重复 3 次 | Lean 类型检查，加上"定义等价检查器"。55% 的定理有机器证明，其余由人工专家审核。人工约 6 人月，600 多个问题单，约 30% 的核心定义是人工重写的 |
| **ProofNet**（2023） | 教材习题 → Lean 3 | 本科纯数学教材（Artin、Axler 等） | 371 | 4 个配置（Codex 加或不加检索、proofGPT 1.3B/6.7B） | 人工专家逐条判断（没有自动的等价检查）。Codex 能通过类型检查的结果里，大约一半是错的形式化 |
| **BLInD**（AAAI 2025） | 文字描述的贝叶斯网络 → 概率 | 合成：2–10 个二值变量的网络，模板生成文字 | 测试集 900（每种规模 100） | 3 个主模型（GPT-3.5、GPT-4、Llama3-70B），附录里还有几个 | pgmpy 精确推理算标准答案，±0.01 以内算对。比较了直接作答、CoT、写 Python（PAL）、Python 蒙特卡洛、写 ProbLog |
| **QUITE**（EMNLP 2024） | 文字描述的贝叶斯网络 → 概率 | bnlearn 等 14 个真实网络，切成 30 个子网；前提用 LLM 写成文字，约 8% 人工写 | 577 个问题（测试 230） | 3 个零样本模型（GPT-4 Turbo、Llama-3-8B、Mixtral），外加微调的 7B 模型 | 每个网络先写成等价的 ProbLog 算标准答案，相对误差 1e-4 以内算对。另外两位作者抽查 200 条数值前提，96.5% 无误 |
| Huang & Zhang（ACL 2025） | 文字 → PDDL（形式化）vs 直接规划 | 4 个规划领域，每个 100 题 | 400 | 11 个，包括 o3-mini 和 DeepSeek-R1 蒸馏版 | VAL 验证计划。题面分"重模板 / 中等 / 自然"三档，越自然越难；人工标注了 20–40 个错误 |
| He et al.（2025） | 图像 → PDDL vs 直接规划 | 真实机器人图像、ALFRED | 102 + 150（+ 旧集 10） | 2 个（GPT-4.1、Qwen2.5-VL-72B） | 规划器求解，并在模拟中执行计划 |
| **Planetarium**（NAACL 2025） | 文字 → PDDL | 模板生成 | 145,918 对（73 个任务） | 约 5 个（GPT-4o、o1-mini、Gemma 2 三个尺寸） | 自己写的 PDDL 等价算法（图同构）。GPT-4o：96.1% 能解析，94.4% 可解，但只有 24.8% 语义正确 |
| Text2World（ACL Findings 2025） | 文字 → PDDL 领域定义 | 人工筛选的公开领域 | 103 个（测试 101） | 16 个，来自 9 个模型家族 | 可执行性、和标准答案的相似度、组件 F1。人工标注一致性 Fleiss κ = 0.82，还做了 n-gram 污染检测 |
| MSA（Wong et al., 2025） | 情境 → WebPPL 模型 | 自己写的运动情境 | 18 个情境 × 8 个问题 = 144 | 1 个（Llama-3.1-70B） | 和人类判断的相关性（R²）。程序只检查能不能运行，不检查语义对不对 |
| From Word Models to World Models（2023） | 文字 → Church | 自己写的示例，4 个领域 | 示例性质，没有题库 | Codex | 没有定量评估 |
| AI4BayesCode（2026） | 文字 → 贝叶斯采样器 | posteriordb 为主 | 136 个模型 | 1–2 个（Claude Opus 4.7；GPT-5.5 只测了 16 个） | 和参考链比较 R-hat、覆盖率，加一份语义检查清单。论文自己承认通过验证的程序仍可能有静默错误 |
| MultiPL-E（2022/23） | 把 Python 题翻译到 18 种其他语言，含低资源语言 | 现成的 HumanEval、MBPP | 两套题 × 19 种语言 | 3 个（Codex、CodeGen、InCoder） | 单元测试（把测试也翻译过去） |
| OCaml 课程研究（Programming 2026） | OCaml 当低资源语言 | 课程作业、学生提交、概念题 | 3 套题（摘要没给数量） | 9 个 | 编译器 + 自动评分 + 人工评分 |
| To CoT or not to CoT（ICLR 2025） | CoT vs 交给符号求解器 | 现成数据集 | 20 个数据集 | 14 个 | 各数据集自带的判分 |

注：BLInD 的各方法准确率只读到了二手总结，表里没写具体数字。MultiPL-E 和 OCaml 研究只读了摘要页。

## 2. 规模上的规律

- **人工整理、每题有标准答案的题库，大多在 100 到 400 题之间**：ProofNet 371、LCS-Bench 327 个条目、Huang & Zhang 400、Text2World 101、QUITE 测试集 230、MSA 144。上万题的都是模板自动生成的（Planetarium），我们这种每题要人工写题面的做法走不到那个量级。
- **模型数从 1 到 16 个不等**。主会论文多是 10 个以上（LCS 14、Text2World 16、Huang & Zhang 11）；研讨会规模或方法类工作通常 2 到 5 个。
- **重复采样**：LCS-Bench 每个评测跑 3 次并报告标准误，和我们每题采样 3 次的做法一致。
- **难度旋钮**几乎每篇都有：BLInD 用变量数（2–10），Huang & Zhang 用题面的自然程度，Planetarium 用描述的抽象程度和题目大小。

## 3. 题量建议（final project 的一部分）

proposal 里写的"约 50 个种子、约 200 个实例"是合理的，处在人工题库的中下档。建议这样分配：

| 部分 | 种子数 | 实例数 | 作用 |
| --- | --- | --- | --- |
| 教材基础档（probmods，已有 16） | 20 左右 | 约 60（原题 + 换说法 + 改数字） | 基线和 E4 污染检查。pilot 里这一档已经接近满分，不用再加很多 |
| 难题档（agentmodels、problang、bnlearn、Grinstead & Snell，以及放大的 probmods 题） | 30–40 | 约 100–140 | 主比较。其中**至少 15–20 个要比 T4 更大或嵌套更深**（proposal 写的是"至少 10"，pilot 只有 2 个） |
| 难度扫描（E2） | 3–5 个模板 | 每个模板 4–6 档，共约 20–30 | 找出两种做法的交叉点 |

为什么难题档要有约 100 个实例：每题采样 3 次是相关的，统计时应该按题目算，而不是按样本算。准确率在 50% 附近时，95% 置信区间的半宽大约是：30 题 ±18 个百分点，60 题 ±13，100 题 ±10，200 题 ±7。用同一批题做配对比较（McNemar 检验），60–100 题大约能检出 15–20 个百分点的差距。pilot 里 T4 只有 2 题，没法下任何统计结论。

**模型**：现有 3 个，加 1 个前沿推理模型，再加 1 个开源模型，共 5 个，形式化和直接作答都分思考开 / 关。这和研讨会到 Findings 级别的工作相当。

**调用量估算**：难题档 120 个实例 × 5 个模型 × 4 种设置（直接作答、写 WebPPL，各分思考开关）× 3 次采样 ≈ 7,200 次；基础档 60 × 5 × 4 × 1 次 ≈ 1,200 次；Python 对照再加几千次。Qwen 开思考直接作答的中位时间是 4.5 分钟，要提前算好时间预算。

## 4. 别人的做法对本方案的修正和改进建议

### 验证准确性

1. **"答案对"和"题面没有歧义"是两件事，现在只验证了前一件。** 现有的 Python 分数解法验证的是参考程序算得对不对；但如果写题、写参考程序、写 Python 解的是同一个人或同一个模型，三者可能共享同一个误读。QUITE 请另外两位作者抽查 200 条前提（96.5% 无误），Text2World 报告了标注一致性（κ = 0.82）。**建议**：每道难题请一位队友，或者一个不参加评测的模型，只看题面独立建模求解，再报告一致率。不一致的题要么改题面，要么剔除。
2. **防止"循环评测"。** LCS-Bench 出题时用了 Claude Opus 和 GPT，所以专门检查了这两个模型是否只是略好于其他模型。如果我们的题目、参考程序或题面是在 Claude 协助下写的，评测时 Claude 也在里面，就应该做同样的检查，并在报告里说明。
3. **只比较返回值的分布，可能放过"答案对、模型错"的程序。** 程序可能用错误的模型碰巧得到同样的边缘分布。**建议**：返回格式要求几个关键变量的联合分布，而不是一个布尔值；或者一题问两三个问题。proposal 里已经计划用变异程序检验判分器，这一条要保留。
4. **把"能运行但答错"当作主要指标之一。** ProofNet 里能通过类型检查的有一半是错的；Planetarium 里 96% 能解析，只有 25% 正确；MSA 只检查能不能运行。我们用精确枚举比较整个分布，能直接量出这类静默错误，这本身就是一个可以写进贡献的点。
5. **容差做敏感性分析。** BLInD 用绝对误差 ±0.01，QUITE 用相对误差 1e-4，我们对直接作答用相对 2%（下限 0.0005）。建议同时报告相对 1%、2%、5% 和绝对 0.01 下的结果，说明结论不随容差改变。

### 实验设计

6. **题面的自然程度要在难题上测。** Huang & Zhang 发现题面越自然，形式化越难。我们的 pilot 在简单题上没看到差别（`variants/scenario.json`），但这个变量应该在难题档上再测一次，可以作为 E2 的一个维度。
7. **推理模型可能改变结论。** Huang & Zhang 发现 DeepSeek-R1 在复杂领域反而更适合直接规划，和我们"开思考后差距缩小"的发现一致。研究问题应该从"形式化更好吗"改成"在什么规模、什么思考预算下形式化更好"，并把成本（token、时间）作为第二个坐标轴。proposal 里已经有这个方向。
8. **Python 对照组要先定规则。** BLInD 里让模型写 Python 蒙特卡洛模拟的效果很好。如果我们的 Python 组允许模拟，概率很小的题（比如 0.01）会因为采样误差超出 2% 的容差。要么要求精确计算（枚举加分数运算），要么允许模拟但单独统计。
9. **低资源语言这个说法需要对照组来支撑。** MultiPL-E 是把同一套题翻译到多种语言来比较的。我们的 Python 对照加上 WebPPL 速查表（primer）消融，正好能把"不熟悉 WebPPL"和"不会建模"分开。这是把项目归到"低资源语言"方向的关键证据，建议在报告里明确这样表述。
10. **污染检查**：probmods 已经公开多年。E4（原题 vs 改写 vs 改数字）就是对应的做法。如果想再加一项，可以参考 Text2World：给模型题面的前 20 个 token，看它能不能续写出原文。

### 错误分析

11. ProofNet 和 Huang & Zhang 都只人工标注了几十个错误。我们的失败案例数量不多，**可以全部标注**，这比它们更完整。

## 5. 出题模型会不会偏向自己（11/15 补充）

| 研究 | 发现 | 对策 |
| --- | --- | --- |
| Silencer（NeurIPS 2025） | LLM 生成的数学、语言、常识题上，出题模型的分数平均偏高 0.06–0.10。偏差来源从大到小：标准答案错误 > 题目领域 > 措辞风格 | 多个模型出题并加权合并；互相改写对方的题。和人工基准的相关性从 0.655 升到 0.833 |
| When LLMs Benchmark Themselves（2025） | 翻译测试集由模型自己生成时偏向自己；加了多样性控制后，模型特有的措辞风格仍然存在 | 多样性过滤，只能部分缓解 |
| ProMQA（2024） | GPT-4o 和 Gemini 互相出题、互相作答，没发现模型在自己出的题上分数更高 | 交叉对比 |
| Panickssery et al.（NeurIPS 2024） | 模型当评委时能认出自己写的文字，并且偏爱自己的输出 | — |
| LCS-Bench | 出题流程用了 Claude Opus 和 GPT | 事后检查这两个模型是否只是略好于其他模型 |

本项目的对策写在 `CONSTRUCTION_PLAN.md` 第 6 节：

- 答案用精确计算核对，排除了"答案错误"这一项。
- 选种按事先定好的规则，控制"题目领域"这一项。
- 题面措辞在 6 个家族之间轮换。
- 盲解由两个非写手家族的模型做，组员裁决。
- 报告每个模型去掉自家题之后的准确率。

## 来源

- Silencer: https://arxiv.org/abs/2505.20738
- When LLMs Benchmark Themselves: https://arxiv.org/abs/2509.26600
- ProMQA: https://arxiv.org/abs/2410.22211
- LLM Evaluators Recognize and Favor Their Own Generations: https://arxiv.org/abs/2404.13076
- LCS-Bench: https://arxiv.org/abs/2606.26525
- ProofNet: https://arxiv.org/abs/2302.12433
- BLInD: https://arxiv.org/abs/2402.09614 ，代码 https://github.com/hlr/blind
- QUITE: https://arxiv.org/abs/2410.10449
- Huang & Zhang, On the Limit of Language Models as Planning Formalizers: https://arxiv.org/abs/2412.09879
- He et al., Vision Language Models Cannot Plan, but Can They Formalize?: https://arxiv.org/abs/2509.21576
- Planetarium: https://arxiv.org/abs/2407.03321
- Text2World: https://aclanthology.org/2025.findings-acl.1337.pdf
- MSA, Modeling open-world cognition as on-demand synthesis of probabilistic models: https://arxiv.org/abs/2507.12547
- From Word Models to World Models: https://arxiv.org/abs/2306.12672
- AI4BayesCode: https://arxiv.org/abs/2605.18476
- MultiPL-E: https://arxiv.org/abs/2208.08227
- Evaluating LLMs in the Context of a Functional Programming Course（OCaml）: https://programming-journal.org/2026/11/5/
- To CoT or not to CoT?: https://arxiv.org/abs/2409.12183
- 低资源语言代码生成综述（Joel et al.）: https://arxiv.org/abs/2410.03981
