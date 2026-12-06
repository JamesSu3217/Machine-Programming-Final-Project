# Task 1 种子构建流程

本文记录 Task 1 题库的 77 个种子是怎么来的，供写 report 用。只写最终采用的做法。
种子的作用是告诉后续出题步骤"用哪个模型出题"；题面、参考程序和答案在之后的出题阶段做（见 `CONSTRUCTION_PLAN.md`）。

## 结果一览

- **77 个种子**，来自 6 个公开题源；全部按同一套规则从 1,090 个候选里抽出，没有指定入选的题。
- 类别：compute 29、nested 35、process 13。其中 7 个原模型含连续变量，出题时要离散化。
- 去向：基础档 25 个（保持教材规模，进 T1–T2），难题档 52 个（进 T3–T4）。难题档里 27 个要放大，25 个原规模就够大。
- 基础档里有教材原文的 22 个种子组成 E4 污染检查子集。

| 题源 | 种子数 | compute | nested | process |
| --- | ---: | ---: | ---: | ---: |
| probmods 第 2 版 | 21 | 10 | 10 | 1 |
| Grinstead & Snell | 17 | 5 | 0 | 12 |
| forestdb | 12 | 1 | 11 | 0 |
| problang | 11 | 4 | 7 | 0 |
| agentmodels | 9 | 2 | 7 | 0 |
| bnlearn | 7 | 7 | 0 | 0 |
| **合计** | **77** | **29** | **35** | **13** |

**种子存在哪里**：

- `bench/seeds/seeds.csv`：77 个种子的清单，一行一个。列：`seed_id`（S01–S77，按抽取顺序编号）、`cand_id`（候选编号）、`source`、`category`、`track`（basic / hard_scaled / hard_original）、`tier_range`、`e4`、`batch1`（第一批试做的 30 个）、`group`（模型组）、`file`、`line`、`heading`、`construction_note`（出题要点）、`dossier`。
- `bench/seeds/S01.md` … `S77.md`：每个种子的出处原文，包括抽中的代码块（同一模型族的全部代码块）或习题原文、同组其他候选的代码或题目、引用的例题、贝叶斯网络的变量表。
- 抽取的完整记录在 `bench/logs/selection.csv`，1,090 个候选每个都有状态和原因。

## 1. 原则

1. **只按规则**：选题全程不调用任何模型，也不看任何模型的表现。人工判断只看题目本身，每条都写明理由。
2. **所有候选同等对待**：没有指定入选的题。项目早期做 pilot 用的 26 道题也只是普通候选，按出处归入对应题源，和它改编的教材模型分在同一组。
3. **只用有公开出处的题**：没有公开出处的自拟题不设名额，不参加抽取。
4. **可复现**：抽取顺序由固定随机种子决定；同样的输入一定得到同样的结果。

## 2. 候选池

从 6 个公开题源收集候选，共 1,090 个：

| 题源 | 内容 | 候选怎么来 | 候选数 |
| --- | --- | --- | ---: |
| probmods 第 2 版 | 章节、练习、答案里的 WebPPL 代码 | 每个"模型族"一个候选（见下） | 132 |
| problang（WebPPL 版） | RSA 语用模型 | 同上 | 54 |
| agentmodels | MDP、POMDP、逆向规划、多智能体 | 同上 | 40 |
| forestdb | 社区生成模型库（98 个 WebPPL 模型） | 同上 | 135 |
| Grinstead & Snell, *Introduction to Probability* | 教材习题 | 每道习题一个候选，从 PDF 提取 | 695 |
| bnlearn 网络库 | 离散贝叶斯网络 | 每个网络一个候选 | 8 |
| pilot 题 | 早期 26 道题 | 按出处归入题源：22 道算 probmods，1 道算 problang；3 道没有公开出处，不参加抽取 | 26 |

**代码类题源的模型族**：

- 先抽出四本书的全部 WebPPL 代码块（probmods 632、problang 131、agentmodels 122、forestdb 554）。
- 每块用 WebPPL 0.9.15 跑两遍：一遍按原样跑，一遍把推理强制改成精确枚举。
- 能精确枚举的块，以及含连续分布、离散化后可用的块，按代码相似度把同一模型的逐步改写合并成一个"模型族"。
- 每个模型族是一个候选。

**Grinstead & Snell**：用 macOS PDFKit 从 PDF 提取文字，按题号切出 695 道习题。

## 3. 自动排除

规则一律写明原因，被排除的候选仍保留在记录里。共排除 528 个，剩 562 个。

- **G&S（499 个，一道题可以有几条原因）**：
  - 整节排除：连续变量、极限定理、生成函数、模拟练习。
  - 证明或推导题。
  - 编程或模拟任务。
  - 不是概率问题的纯计数或代数题。
  - 要看图、表或附录的题。
  - PDF 提取产生的碎片。
- **代码类（29 个）**：推理算法的演示代码、教程和画图示例、WebPPL 入门教程章节、重复书中内容的讲座幻灯片。

## 4. 合并同一模型（去重）

**判断标准**：

- 同一现象、同一生成结构，就算同一个模型。只是问的问题不同、换了标签或数字，也算同一个。
- 结构上加了新东西的另算，比如多了一层推理、多了一个隐变量、换了语义函数。
- 同一套框架用在不同现象上不算重复，比如 RSA 分别用在礼貌用语和夸张上。

**自动规则**（同一组的候选算同一个模型）：

1. 代码相似度不低于 0.75 的，同题源和跨题源都算，比如 forestdb 照搬 problang 的模型。
2. 同一文件、同一个具体小节标题下的代码块算同一组：
   - probmods 练习里"a)""b)"这种小问，按所属练习的大标题算。
   - 练习和它的答案算一组。
   - forestdb 一个页面算一个模型。
3. pilot 题并入它所改编的教材模型。放大版的 pilot 题并入它放大的那道题。
4. G&S 习题里写着"第 N 题""上一题""例 X.Y"的，并入被引用的题。引用同一个例题的习题算一组。

**人工合并**：代码看不出来的重复由人判断，共 32 组、179 个候选，每组带理由。这些判断写在 `bench/tools/make_dedupe_proposal.py`，生成 `bench/selection/review.csv`。例如：

- probmods 和 problang 里同一个指称游戏。
- agentmodels 餐馆网格世界里的正向规划和由轨迹反推偏好。
- G&S 的赌徒破产、生日问题、抛硬币等模式出现各算一组。

**forestdb 让位**：forestdb 的候选如果和其他题源的候选同组，由教材版本代表这个模型，forestdb 那个不抽。

合并后，562 个候选分成 324 个模型组。

## 5. 类别

类别按规则自动标：

- 代码类：模型族里有嵌套推理的算 nested。否则文件名或小节标题涉及序列、马尔可夫、游走、罐子、过程的算 process，其余算 compute。
- G&S：第 11、12 章（马尔可夫链、随机游走）和 4.3 节（悖论）算 process，其余算 compute。
- bnlearn：compute。

## 6. 抽取

**抽取顺序**：每个候选的顺序由 `sha256("20261115:" + 候选编号)` 决定，从小到大排。随机种子 20261115 是固定的，加入新候选不会打乱原有候选的先后。

**名额**（`bench/selection/quotas.json`）：

| 题源 | 名额 | 说明 |
| --- | ---: | --- |
| probmods | 47 | |
| problang | 14 | 约等于去重后不重复模型的数量 |
| agentmodels | 13 | 同上 |
| forestdb | 23 | 主要补充 nested 类 |
| G&S | 50 | 按类别分成 compute 12、process 38。process 题在其他题源里很少，38 是 G&S process 类全部的模型组数 |
| bnlearn | 8 | 全部网络 |
| **合计** | **155** | |

**逐个往下走**，每个候选落进下面一种结果：

1. 被排除的跳过。
2. 题源没有名额的跳过。
3. 所在模型组已经有种子的跳过，所以每组最多 1 个。
4. forestdb 的候选，如果它的模型在别的题源里也有，跳过。
5. 题源名额满了的进候补。
6. 其余的抽中。

**结果**：

- 名额全部用满，抽中 155 个。
- 跳过的：211 个因为同组已有种子，11 个是 forestdb 改编版，3 个没有名额。
- 进候补的 182 个。

## 7. 资格审核

逐个读 155 个抽中的候选，结论写进 `bench/selection/eligibility.csv`，每个都有 keep 或 drop 和理由。

**四条标准**：

1. 题干完整、能独立成题：不缺条件，不靠看不到的图表或前文。习题引用的书中例题可以写进题干。
2. 能精确枚举：离散有限，或者能自然地离散化、截断步数。
3. 有建模内容：不是证明题、纯矩阵运算，也不是两行的正向采样演示。
4. 不和排在前面的种子重复。

**重复从严**：

- 同一现象下，一个模型完全包含另一个，比如只多一层推理或一层层级，算重复。
- 判断时只和抽取顺序排在前面、已经留下的种子比，删排在后面的那个。
- 同一套框架用在不同现象上不算重复。

**删掉的不补**：被删的候选保留它的名额和分组，不会有新候选顶上来，其他种子不受影响。

**不因模型表现删题**：审核只看题目本身。

**结果**：留下 77 个，删掉 78 个。按主要原因分：

| 原因 | 个数 | 例子 |
| --- | ---: | --- |
| 和排在前面的种子重复 | 28 | 赌徒破产、网球平分和排在前面的醉汉游走都是两端吸收的随机游走 |
| 证明题、理论题或纯矩阵、代数题 | 19 | G&S 第 11 章的"求基本矩阵""求不动向量" |
| 质量低或没有建模内容 | 15 | 两行的正向采样、一步可得的贝叶斯公式演示 |
| 不能精确枚举 | 12 | 连续的线性回归和物理模拟、Dirichlet 过程 |
| 题干不全或错位 | 4 | PDF 断行导致题号错位 |

留下的种子，理由里写了出题要点，出题时照着做。比如：

- 抽中的代码块只是模型的一小段时，"以整组完整模型为准"。
- 吸收链问的是无限步的量，"无限步改成限定步数"。
- "参考程序不用 webppl-agents 库"。

## 8. 分基础档和难题档

按题源和类别决定每个种子进基础档还是难题档。规则在 `bench/selection/tracks.json`，按顺序取第一条匹配的：

| 题源 × 类别 | 种子数 | 去向 | 理由 |
| --- | ---: | --- | --- |
| probmods compute | 10 | 基础档 | 经典教材题，代码和答案公开，最可能被训练数据见过 |
| G&S compute | 5 | 基础档 | 计数题，书后有答案；放大后多半只增加有公式可套的算术 |
| problang nested | 7 | 基础档 | 知名的 RSA 例子，代码公开；让 E4 子集也有 nested 类 |
| bnlearn，不超过 8 个变量 | 3 | 基础档 | 整个网络很小，无可放大 |
| probmods nested | 10 | 难题档·放大 | 教材规模的嵌套题容易，放大后难度才拉开 |
| probmods process | 1 | 难题档·放大 | process 类少，难题档需要 |
| G&S process | 12 | 难题档·放大 | 步数、状态数是现成的旋钮 |
| problang compute | 4 | 难题档·放大 | 让难题档的 compute 类不少于 10 个 |
| agentmodels | 9 | 难题档·原规模 | 多步规划智能体，原题已经要缩小才能精确枚举 |
| forestdb | 12 | 难题档·原规模 | 研究模型，原规模就超出教材小题 |
| bnlearn，超过 8 个变量 | 4 | 难题档·原规模 | 大网络，截成能枚举的子网络 |

| 去向 | 种子数 | compute | nested | process |
| --- | ---: | ---: | ---: | ---: |
| 基础档（T1–T2） | 25 | 18 | 7 | 0 |
| 难题档·放大（T3–T4） | 27 | 4 | 10 | 13 |
| 难题档·原规模（T3–T4） | 25 | 7 | 18 | 0 |

- 难题档每类至少 11 个种子（compute 11、nested 28、process 13）。
- 基础档没有 process 类。
- 具体落在 T1 还是 T2、T3 还是 T4，要在出题阶段做出参考程序后，按 `CONSTRUCTION_PLAN.md` 第 3 节的规则测定。
- **E4 子集**：基础档里有教材原文的 22 个种子（probmods 10、problang 7、G&S 5）。bnlearn 没有教材题面，不在其中。

## 9. 导出

`bench/tools/export_seeds.py` 把抽取记录和分档规则合起来，写出 `bench/seeds/`：

- `seeds.csv`：按抽取顺序编号 S01–S77。
- `Sxx.md`：每个种子的出处原文。
  - 代码类：给出同一模型族的全部代码块，以及同组其他候选的代码。
  - G&S：从 PDF 提取习题全文和引用的例题，可能有断行，以原书为准。
  - bnlearn：变量、取值和父节点的表。
  - pilot 题：附 pilot 的题面，只作参考。

这一步不做任何判断，只整理已有的结果。

## 10. 复现

在 `task1-textbook/` 里依次运行：

```bash
python3 -I bench/tools/extract_gs.py
```

```bash
python3 -I bench/tools/select_seeds.py pool
```

```bash
python3 -I bench/tools/make_dedupe_proposal.py
```

```bash
python3 -I bench/tools/select_seeds.py draw
```

```bash
python3 -I bench/tools/export_seeds.py
```

- 第一条重新提取 G&S 习题，需要 macOS。已有 `bench/selection/gs_exercises.csv` 时可以跳过。
- 第二条建候选池，两两比较代码相似度，约 4 分钟。
- 第三条把人工合并写进审核表。
- 第四条抽取，并应用资格审核结论。
- 第五条导出种子。

`bench/logs/selection_meta.json` 记录随机种子、名额，以及候选池、审核表、资格审核表的哈希值。抽取和导出都连跑两遍核对过，输出逐字节相同。

## 11. 局限

- **模型族靠启发式合并。** 代码相似度和小节标题会漏掉换了写法的同一模型，所以另有人工合并。也会合并过头：调查时 problang 第 4 章的量词辖域模型被并进了标量含义那一族，没有单独成为候选；同一个模型由 forestdb 的 kids-scope 页面代表，已经抽中。
- **G&S 的习题从 PDF 文字切出。** 少数习题可能被合并或漏掉；抽中的每一道都逐题读过提取出的全文。
- **人工判断。** 人工合并和资格审核由 Claude 逐条给出理由，标准由组里事先定好，判断只看题目本身。所有判断和理由都在 `review.csv`、`eligibility.csv` 和 `make_dedupe_proposal.py` 里，可以逐条复查。

## 附录：77 个种子

按抽取顺序排列。"内容"是出题要点的开头，完整要点和出处原文在 `bench/seeds/` 里。

| 种子 | 候选编号 | 来源 | 类别 | 去向 | E4 | 内容 |
| --- | --- | --- | --- | --- | --- | --- |
| S01 | `forestdb:spector-rsa.md:215` | forestdb | nested | 难题·原规模 |  | Spector 的复数定指（the）同质性 RSA |
| S02 | `agentmodels:3b-mdp-gridworld.md:43` | agentmodels | nested | 难题·原规模 |  | 带转移噪声的网格世界 MDP 智能体（徒步） |
| S03 | `gs-3.2-25` | G&S | compute | 基础 | 是 | 电梯乘客 |
| S04 | `gs-3.2-18` | G&S | compute | 基础 | 是 | 全班瞎蒙 10 道判断题 |
| S05 | `probmods:solutions/hierarchical-models.md:22` | probmods | nested | 难题·放大 |  | 几袋弹珠共享一个原型的层级模型，含伪计数练习 |
| S06 | `gs-3.1-23` | G&S | compute | 基础 | 是 | 秘书问题 |
| S07 | `gs-4.1-43` | G&S | compute | 基础 | 是 | 世界大赛（先赢 4 场者胜）获胜概率 |
| S08 | `probmods:solutions/conditioning.md:333` | probmods | compute | 基础 | 是 | Bob 的微笑模型（nice 用 mem 持久、每天是否想要东西另抽） |
| S09 | `forestdb:codenames.md:371` | forestdb | compute | 难题·原规模 |  | Codenames 给线索的 RSA |
| S10 | `problang:08-lexical-uncertainty.md:127` | problang | compute | 难题·放大 |  | 词义不确定的 RSA（Anne/Bob 问答） |
| S11 | `pilot:P04` | probmods | compute | 基础 | 是 | probmods 'Trait Attribution'（学生考试失败：考试难还是学生不用功）（pilot P04） |
| S12 | `probmods:chapters/150-agents-as-programs.md:310` | probmods | compute | 基础 | 是 | 指称游戏 RSA |
| S13 | `gs-6.1-09` | G&S | compute | 基础 | 是 | craps 的加注期望收益 |
| S14 | `gs-11.2-09` | G&S | process | 难题·放大 |  | 每步跳到更大整数的吸收链，到达 5 的期望步数（至多 4 步，有限） |
| S15 | `gs-11.2-08` | G&S | process | 难题·放大 |  | 醉汉游走 |
| S16 | `gs-4.3-03` | G&S | process | 难题·放大 |  | 两张 A 问题（8 张牌版） |
| S17 | `agentmodels:5d-joint-inference.md:303` | agentmodels | nested | 难题·原规模 |  | 只看眼前奖励的智能体在老虎机里 |
| S18 | `problang:09-politeness.md:322` | problang | compute | 难题·放大 |  | 礼貌用语模型（Yoon 等）加二阶说话者的自我表现效用 |
| S19 | `forestdb:singh-uyeda-pronouns.md:268` | forestdb | nested | 难题·原规模 |  | 代词消解（主语策略/平行策略）的 RSA |
| S20 | `gs-11.1-19` | G&S | process | 难题·放大 |  | 两枚硬币（公平 / 两面都是正面）随机选一枚反复抛 |
| S21 | `problang:02-pragmatics.md:57` | problang | nested | 基础 | 是 | 标量含义 some/not all 的基本 RSA（L0、S1、L1） |
| S22 | `probmods:chapters/occams-razor.md:436` | probmods | compute | 基础 | 是 | 场景推断 |
| S23 | `probmods:solutions/conditioning.md:132` | probmods | nested | 难题·放大 |  | 咳嗽模型上比较干预和条件化（肺癌、感冒、咳嗽） |
| S24 | `agentmodels:7-multi-agent.md:146` | agentmodels | nested | 难题·原规模 |  | 井字棋递归博弈智能体 |
| S25 | `agentmodels:4-reasoning-about-agents.md:77` | agentmodels | compute | 难题·原规模 |  | 餐馆网格世界里由轨迹反推偏好 |
| S26 | `problang:03-nonliteral.md:232` | problang | nested | 基础 | 是 | 夸张（Kao 等） |
| S27 | `forestdb:social-meaning.md:16` | forestdb | nested | 难题·原规模 |  | 社会意义博弈（-in/-ing 变体与人设） |
| S28 | `probmods:chapters/bayesian-data-analysis.md:208` | probmods | nested | 难题·放大 |  | 科学家比较两个观察者模型（嵌套 BDA） |
| S29 | `agentmodels:5e-joint-inference.md:69` | agentmodels | nested | 难题·原规模 |  | 双曲贴现智能体（天真/老练）反推 |
| S30 | `probmods:solutions/social-cognition.md:153` | probmods | nested | 难题·放大 |  | Monty Hall |
| S31 | `probmods:chapters/150-agents-as-programs.md:120` | probmods | nested | 难题·放大 |  | 规划即推理的一步决策 |
| S32 | `forestdb:conventions.md:331` | forestdb | nested | 难题·原规模 |  | 重复指称中形成约定（丢掉冗余修饰语） |
| S33 | `forestdb:negatron.md:18` | forestdb | nested | 难题·原规模 |  | 否定句在不同语境（不存在/有替代物）下的 RSA |
| S34 | `probmods:chapters/learning-as-conditional-inference.md:468` | probmods | compute | 基础 | 是 | 因果力（noisy-OR 强度）估计 |
| S35 | `probmods:chapters/bayesian-data-analysis.md:302` | probmods | compute | 基础 | 是 | 选举调查 |
| S36 | `pilot:H09` | probmods | nested | 难题·放大 |  | agentmodels 第 7 章的 Schelling 协调博弈（pilot H09） |
| S37 | `agentmodels:4-reasoning-about-agents.md:748` | agentmodels | nested | 难题·原规模 |  | 老虎机里的最优 POMDP 智能体 |
| S38 | `probmods:chapters/conditioning.md:463` | probmods | compute | 基础 | 是 | 多种疾病、多种症状的 noisy-OR 医学诊断 |
| S39 | `probmods:exercises/occams-razor.md:21` | probmods | compute | 基础 | 是 | 数字游戏（大小原则） |
| S40 | `problang:07-generics.md:223` | problang | compute | 难题·放大 |  | 类属句（generics） |
| S41 | `bnlearn:earthquake` | bnlearn | compute | 基础 |  | earthquake 网络：5 个变量的盗窃/地震报警网络 |
| S42 | `gs-11.1-11` | G&S | process | 难题·放大 |  | 父子职业三状态马尔可夫链 |
| S43 | `problang:05-vagueness.md:290` | problang | nested | 基础 | 是 | 比较类推断 |
| S44 | `bnlearn:sachs` | bnlearn | compute | 难题·原规模 |  | sachs 网络：11 个变量的蛋白信号网络 |
| S45 | `probmods:chapters/social-cognition.md:20` | probmods | nested | 难题·放大 |  | 次品筛选机的容差推断（嵌套推断） |
| S46 | `problang:06-plurals.md:317` | problang | nested | 基础 | 是 | 复数谓词（集合/分配解读） |
| S47 | `pilot:P01` | probmods | compute | 基础 | 是 | probmods 条件化练习 5（洒水器和下雨）（pilot P01） |
| S48 | `gs-11.2-07` | G&S | process | 难题·放大 |  | Ehrenfest 模型（4 个球）把 0 和 4 设成吸收态 |
| S49 | `problang:05-vagueness.md:169` | problang | nested | 基础 | 是 | 程度形容词和模糊性（'贵'的阈值） |
| S50 | `gs-11.1-08` | G&S | process | 难题·放大 |  | 0/1 数字逐级传输、每级翻转概率 p |
| S51 | `pilot:P10` | probmods | compute | 基础 | 是 | probmods 'Of Blickets and Blocking'（blicket 探测器和后向阻断）（pilot P10） |
| S52 | `forestdb:kids-scope.md:13` | forestdb | nested | 难题·原规模 |  | 量词辖域歧义（every horse didn't jump） |
| S53 | `agentmodels:5d-joint-inference.md:86` | agentmodels | nested | 难题·原规模 |  | 拖延者（截止期限任务）反推贴现和效用 |
| S54 | `problang:app-05-quantifiers.md:254` | problang | nested | 基础 | 是 | 数量词加感知误差 |
| S55 | `forestdb:upadhye-aspect.md:151` | forestdb | nested | 难题·原规模 |  | 体貌（一次性/习惯性事件）解读的 RSA |
| S56 | `probmods:chapters/learning-as-conditional-inference.md:178` | probmods | process | 难题·放大 |  | Polya 罐子 |
| S57 | `pilot:H04` | probmods | nested | 难题·放大 |  | probmods 'A Communication Game'（教学：老师挑例子、学生递归推理）（pilot H04） |
| S58 | `gs-11.2-14` | G&S | process | 难题·放大 |  | 坐牢的 Smith 下注（第 13 题的情境） |
| S59 | `forestdb:adj-order-appendix.md:123` | forestdb | nested | 难题·原规模 |  | 形容词顺序 |
| S60 | `bnlearn:insurance` | bnlearn | compute | 难题·原规模 |  | insurance 网络：27 个变量，截成子网络 |
| S61 | `bnlearn:alarm` | bnlearn | compute | 难题·原规模 |  | alarm 网络：37 个变量，截成子网络 |
| S62 | `gs-11.2-28` | G&S | process | 难题·放大 |  | 抛硬币直到出现 HTH 的等待时间 |
| S63 | `forestdb:schizophrenia-urns.md:12` | forestdb | nested | 难题·原规模 |  | 自己的样本加别人的预测和信心，推断罐子里红球比例（嵌套推断） |
| S64 | `forestdb:overinf.md:91` | forestdb | nested | 难题·原规模 |  | 过度信息（overinformativeness）的放松语义 RSA |
| S65 | `problang:03-nonliteral.md:505` | problang | nested | 基础 | 是 | 隐喻（Kao 等） |
| S66 | `forestdb:incremental.md:15` | forestdb | nested | 难题·原规模 |  | 逐词（incremental）RSA |
| S67 | `probmods:solutions/04.1-agents-as-programs.md:148` | probmods | nested | 难题·放大 |  | 最后通牒博弈 |
| S68 | `probmods:chapters/hierarchical-models.md:524` | probmods | nested | 难题·放大 |  | X-bar 理论 |
| S69 | `problang:app-01-probability.md:101` | problang | compute | 难题·放大 |  | 三张双色卡片（Bertrand 盒子悖论） |
| S70 | `bnlearn:child` | bnlearn | compute | 难题·原规模 |  | child 网络：20 个变量，截成子网络 |
| S71 | `agentmodels:5c-myopic.md:477` | agentmodels | compute | 难题·原规模 |  | 餐馆搜索 POMDP 里只做短视更新的智能体 |
| S72 | `bnlearn:survey` | bnlearn | compute | 基础 |  | survey 网络：6 个变量的交通方式调查网络 |
| S73 | `gs-11.5-02` | G&S | process | 难题·放大 |  | 常春藤橄榄球队强/中/弱三状态链 |
| S74 | `gs-11.2-18` | G&S | process | 难题·放大 |  | 医学院四年 |
| S75 | `gs-11.2-12` | G&S | process | 难题·放大 |  | 三辆坦克同时开火的三方决斗，吸收链 |
| S76 | `bnlearn:asia` | bnlearn | compute | 基础 |  | asia 网络：8 个变量的 Asia 网络 |
| S77 | `agentmodels:3d-reinforcement-learning.md:222` | agentmodels | nested | 难题·原规模 |  | 后验采样强化学习（PSRL） |
