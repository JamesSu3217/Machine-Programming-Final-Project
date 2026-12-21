# RESEARCH_AUDIT｜EN.601.727 Machine Programming 期末项目独立审查

- 审查对象：`F:\Courses\EN.601.727 Machine Programming\Machine-Programming-Final-Project`（`origin` = `github.com/JamesSu3217/Machine-Programming-Final-Project`，6 个分支）及论文草稿 `main:Report/`
- 审查时间：2026-12-20 22:00 至 22:40（−05:00）；远端在开始和结束时各核对一次，6 个分支的 SHA 没有移动
- 审查方式：只读。原工作区未切换分支、未 fetch / pull、未改任何文件，唯一的新增是本报告
- 标注约定：【直接观察】【独立复算】【合理推断】【无法判断】；证据编号 `E-*` 的原件定位见 11.2 节

## 1. 执行摘要

### 1.1 四个问题的回答

**现行 Proposal 完成了多少，还缺什么？**

以 README 的 “Expected Outcomes” 为准（原始 Proposal 文件不在仓库和本机），拆成 25 项，麻将 1 项按用户确认取消。现行必做 24 项：完成 15 项，部分完成 7 项，未完成 2 项，**严格完成率 15 / 24 = 62.5%**。

- 未完成：近似推理方法对比（P-14）、Python 对照（P-18）。
- 部分完成：难题档的三本教材没有用（P-03）；难度扫描已出题未运行，只有 T3 对 T4 两档对比（P-05）；Gemini、Qwen 只有 Textbook 思考关（P-15）；TVD 只在 Hold'em 作主指标（P-20）；regret 和延迟没有进报告（P-22、P-23）；失败分析只有自动分类（P-24）。

分母来自本审查对 README 的拆分，是暂定值。

**哪些问题能解释，哪些因材料缺失无法判断？**

- 根因已验证：论文的汇总脚本没有推送（I-01）；Textbook 16 题判分更正的来龙去脉和影响（I-04）；“107” 应为 106（I-06）；DeepSeek river 的归因写错（I-10）；若干计数和措辞出入（I-18）。
- 有证据支持但未确定：思考开时 Textbook 的优势是否只是 64k 输出上限造成的（I-03）；Claude 的 “misattribution” 是否如论文所述的源码错误（I-09）。
- 因材料缺失无法判断：Liar's Dice 和 Hold'em 从回复到预测值的一段，原始回复和程序在队友本地的 `runs/` 里（I-13）；两个游戏任务的实际调用日期、`deepseek-flash` 在三个任务上是否同一修订（I-15）；原始 Proposal 的全部承诺（I-14）。

**三个分支哪些数字能公平比较？**

三个分支是同一比较（Direct 对 WebPPL）在三个任务上的实例，不是三种方法。

- 可以比：各任务内部的配对差的方向和显著性；首次尝试的配对差；同一模型内的 token 比。
- 不可以比：跨任务的绝对准确率、模型的跨任务排名、合并准确率（Textbook 占 73%，难题三倍加权，判据不同）、Hold'em 与另两个任务的修复成功率（反馈内容不同）。
- 任务内部的配对是干净的：样本集合完全相同，失败都留在分母里。

**现在可以开始写作、做展示，还是需要先补实验？**

可以写，也可以准备展示，**不需要先补实验，但需要先改表述并补一处交付**。交之前必须完成的事都不需要新的模型调用：推送汇总脚本；并列给出首次尝试口径；写明 16 题更正的影响；思考开的结论带上“64k 上限、最多两次修复”的条件；改正第 4 节列出的出入；把 README 更新到现状。要把现在的摘要原样当作研究论文的结论，证据不够，需要公平重试预算、更高上限、Python 对照和重复运行这几类补跑。

### 1.2 最重要的事实

1. **论文里的数字是真的。** 本审查从分支上的逐 trial 记录独立重算了主表全部 32 个单元和正文一百多个数字，准确率、配对差、token 比全部相同，区间在随机误差内。计数级的出入只有两处各差 1。没有发现伪造、硬编码、手工改分、漏算失败或答案泄漏。三个任务的参考答案都经独立重算吻合（Dice 72 / 72、Hold'em 68 / 68；Textbook 两份解 165 / 165 一致，按题面抽查 9 / 9）。
2. **但标题结论的口径需要限定。** “WebPPL 更准”比的是最多 3 次生成加报错反馈对 1 次直接作答。只比第一次生成：思考关时 16 个单元里 5 个显著有利于 WebPPL、4 个显著有利于 Direct；思考开时 0 个有利于 WebPPL、6 个显著有利于 Direct，平均差 −9.4 个百分点（论文口径为 +2.4）。
3. **思考开时 Textbook 上的优势来自 Direct 没写完。** 四个模型思考开的 Direct 失败共 236 个，其中 197 个是在 64,000 token 上限内没有给出数值。只看 Direct 给出了数值的 trial，两种方法的差是 +0.6、+1.5、−2.6、−3.7。
4. **Textbook 思考开的显著性依赖一次事后判分更正。** E1 跑完后，团队把 16 道题参考程序的返回值名字改成提示词要求的名字并重判，223 条 trial 由错变对；四个单元的差由 −4.4、−0.8、+0.6、+6.6（区间都含 0）变为 +5.8 到 +14.6（都不含 0）。更正本身有依据，把这 16 题从两种方法里都去掉结论同向。分支文档完整记录了这件事，论文只有附录的一句话。
5. **聚合代码没有发布。** 生成论文表格和图的脚本及合并数据只在本机 `Final_Project\paper\`，不在任何远端分支；论文的 checklist 写的是“仓库包含生成每个图表的脚本”。本审查用这些脚本的副本从分支快照重建，输出与论文一致。

### 1.3 最大风险

| 风险 | 后果 | 解除条件 |
|---|---|---|
| 摘要和引言按现在的写法提交 | 被问到“只比一次生成呢”“提高上限呢”“改过判分吗”时，现有文字站不住 | 行动 A-02、A-03、A-04 |
| checklist 第 5 项与仓库不符 | 可复现性声明不实 | 行动 A-01 |
| “frozen before any tested model saw them”“exact rational / hand-written / independent” | 字面不成立，属于诚信类表述问题 | 行动 A-05 |
| 把 Dice 的组合题族和 two-street 当作确证性结果 | 两者都是看过结果后设计的 | 行动 A-06 |

### 1.4 核实范围与最影响判定的不确定性

- 远端：6 个分支全部核实，本地与远端 SHA 相同；GitHub 上没有 Issues、PR、Release、CI 记录。
- **这是一份部分审查**，以下范围没有覆盖：
  - 没有重新执行任何 WebPPL 程序（本机未装，指令不允许安装依赖），所以“程序 → 输出”这一步只做了保存值之间的一致性检查。
  - Liar's Dice 和 Hold'em 的原始回复不在仓库，“回复 → 预测值”无法核对。
  - 队友电脑和云端的材料未知。
  - 原始 Proposal 和课程评分标准未找到。
- 最影响判定的三个不确定性：提高输出上限后思考开的差距是否消失；给 Direct 同样的重试机会后差距还剩多少；Dice 和 Hold'em 的单次采样结果有多稳定。三者都需要新的模型调用才能回答。
- 续查起点：取回两个 `runs/` 目录和 `proposal/` 目录后，从 5.3 节的清单继续。

## 2. 审查范围与分支快照

### 2.1 快照与“最新”的含义

| 项目 | 实际观察（【直接观察】，证据 E-G01–E-G06） |
|---|---|
| 审查起止 | 开始 2026-12-20 22:00:22 -05:00（Eastern Standard Time）；远端复查时间见 2.5 |
| Git 根目录 | `F:/Courses/EN.601.727 Machine Programming/Machine-Programming-Final-Project`（`git rev-parse --show-toplevel`） |
| HEAD | `44115c784963abe564ce44556a786b5b0292860c`，分支 `liars-dice/initial-baseline` |
| 工作区差异 | `.gitignore` 未提交修改 1 行（追加 `Claude_Code_Research_Audit_Prompt.md`）；暂存区为空 |
| 未跟踪 / 被忽略 | 仅 `Claude_Code_Research_Audit_Prompt.md`（被忽略）；审查新增 `RESEARCH_AUDIT.md`（未跟踪） |
| 其他 worktree / stash | 无 / 无 |
| shallow / sparse / submodule / LFS | 否 / 未启用 / 无 `.gitmodules` / 全局配置了 LFS filter，但 6 个分支都没有 LFS 指针文件（唯一的 `.gitattributes` 是 `poker/.gitattributes`，只把图片标为 binary） |
| 远端 | `origin` = `https://github.com/JamesSu3217/Machine-Programming-Final-Project.git`（公开仓库，fetch refspec `+refs/heads/*:refs/remotes/origin/*`，非单分支抓取） |
| 远端公告 | `git ls-remote origin`：6 个 `refs/heads/*`、0 个 tag、0 个 `refs/pull/*` |
| GitHub 侧记录 | 未认证 REST API：`private=false`，Issues 0，Pull Requests 0，Releases 0，Actions runs 0，`pushed_at=2026-12-21T02:58:59Z` |
| 取证方式 | 在项目外 `…\scratchpad\audit\mirror.git` 做 `git clone --mirror`，6 个 ref 的 SHA 与 `ls-remote` 逐一相同；再从 mirror 为每个分支检出只读副本（`wt_main`、`wt_yibo`、`wt_dice`、`wt_dice_ea22a2a`、`wt_poker`、`wt_feas`、`wt_huazhu`）。原工作区未切换分支、未 fetch/pull |

“最新”在本报告中分五个含义使用，避免混用：

| 含义 | Textbook | Liar's Dice | Hold'em |
|---|---|---|---|
| 最新代码（分支尖端） | `26837bb`（12-20 18:32，只改展示材料；实验代码与结果自 `ad6db0c` 12-05 起未变） | `44115c7`（12-20 21:56，整理数据集、删除旧实验） | `6b1315c`（12-20 16:42） |
| 最近一次尝试 | E1 思考开的 Gemini（完成 295 次 Direct）与 Qwen（144 次 Direct）未跑完，两者都没有 WebPPL 记录 | GLM-5.2 分批运行（smoke、pilot、batch1–9） | two-street 补充集 `holdem-styles-v1` |
| 最近一次完整有效运行 | E1：4 个家族 × 思考关/开 × 2 方法，各 362 trial；另有 Gemini、Qwen 思考关各 362 | 4 个模型 × 思考关/开 × 2 方法 × 72 题 = 1,152 trial | river 720 trial + two-street 256 trial |
| 团队选用（论文数据钉住的提交） | `26837bb` | **`ea22a2a`（不是当前尖端 `44115c7`）** | `6b1315c` |
| 历史结果 | pilot（26 题，早期模型）只留说明 | 48 题 pilot（Haiku 4.5、Sonnet 4.6、DeepSeek V3.2）等在 `44115c7` 被删除，仍可从 `ea22a2a` 及更早提交取回 | v1/v2 协议与 pilot 运行未发布（见第 5 节） |

论文钉住的 Dice 提交 `ea22a2a` 与当前尖端 `44115c7` 之间有 145 个文件变动（其中 108 个是删除或改名），但论文读取的 `results/four_models_72/matched.csv`、`paired.csv`、`comparison.csv` 没有变化：用两个提交分别重建论文数据，输出逐字节相同（E-M03）。

### 2.2 分支清单

本地与远端 6 个分支一一对应，SHA 相同，均无领先、落后或分叉；没有只在本地或只在远端出现的分支。

| 分支 | SHA（远端 = 本地） | 相对 `main` 的 merge-base | 独有提交数 / 文件数 | 最近相关提交 | 用途（按内容识别） | 实验产物 | 检查深度 |
|---|---|---|---|---|---|---|---|
| `main` | `7367420f…` | — | 4（另 3 个是共同祖先）/ 24 | 12-20 21:58 `Update .gitignore`；12-20 20:58 `Updated many`（报告草稿第 2 版） | README（Proposal 文本）与 `Report/` 论文草稿 | 无逐样本数据；只有 7 张图 PDF 和 2 个表格片段 | 全部文本逐文件阅读；表格与正文数字全部回溯 |
| `Yibo-task1-textbook` | `26837bb9…` | `0b162a2` | 5 / 10,289 | 12-05 21:49 `ad6db0c`（题库、E1 runner 与结果）；12-20 四个提交只加 `presentation/` | Task 1 教材题 | `schemeB-pilot/results/e1/`：7,679 个逐 trial JSON（含原始回复、代码、判分）+ `costs.csv` + `summary.md` | 结果 JSON 全量程序化；代码、文档精读；题库全量程序化 + 抽样手算 |
| `liars-dice/initial-baseline` | `44115c78…` | `0b162a2` | 5 / 128 | 12-20 21:56 | Task 2 Liar's Dice | `results/*_72/` 的逐题 CSV（无原始回复，除 Sonnet repair-audit 外无程序源码） | 结果 CSV 全量；5 个提交的历史逐一检查；代码精读 |
| `fengyu/poker-baseline` | `6b1315c5…` | `0b162a2` | 6 / 76 | 12-20 16:42（两个提交同一时间戳） | Task 2 Texas Hold'em | `poker/results/{cases,attempts,summary,…}.csv`（脱敏后的逐 trial 与逐回复表，无原始回复与程序源码） | 结果 CSV 全量；数据集与参考答案全量独立重算；代码精读 |
| `fengyu/dataset-feasibility` | `1789aa4a…` | `0b162a2` | 1 / 16 | 12-03 18:51 | PokerBench / PHH / Tenhou 可行性；是 poker 分支的祖先 | `Feasibility/results/dataset_audit.json`、6 个示例 `.wppl` | 文档与脚本阅读 |
| `Huazhu---Dataset-Search` | `c3d59f62…` | `0b162a2` | 1 / 4 | 12-03 18:55 | 扑克与麻将数据源调研（文档型） | 仅 `dataset_research/DATASET_REPORT.md`，自述“no successfully validated raw dataset sample” | 全文阅读 |

三个实验分支之间没有合并关系：它们都从 `0b162a2`（12-03）分出，彼此的内容互不包含，`main` 也没有合并任何实验分支。跨分支的数字靠复制进入对方：Hold'em 分支的 `team_comparison.csv` 复制了 Textbook（`ad6db0c`）和 Dice（`977d174`）的汇总；Dice 分支的 `ldice/textbook/*` 改编自 Textbook 分支的 runner。

预期的“三个主要实验分支”与实际相符：Textbook、Liar's Dice、Hold'em 各一条。它们不是同一方法的三种实现，而是**同一比较（Direct vs WebPPL，思考关/开）在三个任务族上的三次实例化**，各由一人负责。另外三条分支是报告草稿和两份前期调研。

### 2.3 仓库以外、但决定论文数字的本机材料

论文的汇总脚本和合并数据**不在任何远端分支**，只存在于本机非 Git 目录 `F:\Courses\EN.601.727 Machine Programming\Final_Project\paper\`（E-M01）。其中 `scripts/{build_data,make_tables,make_figures,illustrations,paper_numbers,build_examples}.py` 生成 `data/*.csv`、`tables/*.tex` 和全部图。`main:Report/` 下的 19 个文件与该目录同名文件 SHA-256 相同，2 个表格片段只差换行符。

该目录的 `README.md` 写明数据来自 `Yibo-task1-textbook@26837bb`、`liars-dice/initial-baseline@ea22a2a`、`fengyu/poker-baseline@6b1315c`。本审查把这些脚本的副本放到项目外，用 mirror 检出的三个快照重跑（E-M02–E-M05）：

- `data/textbook_trials.csv`、`dice_trials.csv`、`gaps.csv`、`team_comparison.csv` 与本机论文数据逐字节相同；`poker_*.csv` 换行符归一后相同。
- `tables/full_results.tex`、`extra_models.tex` 和 `sections/appendix.tex` 与 `main` 分支上的版本换行符归一后相同。
- `paper_numbers.py` 的输出与正文引用的汇总数字一致（逐项对照见第 4 节）。

结论：**从已推送的分支快照到论文表格与正文数字，这条聚合链可以在本机完整重建**；但重建所需的脚本本身没有推送，其他人只凭 GitHub 仓库无法重建（问题 I-01）。

### 2.4 覆盖清单

| 范围 | 做了什么 | 没做什么 / 限制 |
|---|---|---|
| `main` | 全部 `.tex`、表格、README 逐行阅读；`references.bib` 113 条中被引用的 48 条程序化核对存在性，其中 6 条联网核对 | 图 PDF 未逐像素核对，只看了本机 `previews/*.png` 中的 2 张并与数据对照 |
| Textbook 结果 | 7,679 个 JSON 全量解析、独立重判分、全表复算；随机与定向抽样人工核对原始回复 | 没有重跑任何模型或 WebPPL 程序 |
| Textbook 题库 | 154 题、77 种子全量统计；冻结版本全量 diff；抽样独立重算参考答案 | 出题阶段 LLM 调用日志只做统计，未逐条阅读 |
| Liar's Dice | 6 个结果目录的 CSV 全量；72 题 oracle 全量独立重算；5 个提交的增删历史 | 模型原始回复与生成的程序不在仓库，无法从回复重判分 |
| Hold'em | `cases.csv`（976 行）、`attempts.csv`（1,122 行）全量；61 题参考后验全量独立重算；手牌牌型独立评估 | 原始回复、程序源码、journal 在被忽略的本地目录 `poker/runs/`，不在仓库 |
| 前期调研两条分支 | 文档全文 | 未访问文档中的外部数据源 |
| 队友电脑与云端 | — | **未知**：`poker/runs/full-v3`、`poker/runs/styles-v1`、Dice 的原始回复、原始 Proposal 文件都不在本机 |
| 麻将 | 仅记录原始承诺与变更依据 | 按用户确认，已从现行分母中排除 |

### 2.5 远端复查

审查结束前（2026-12-20 22:36:06 −05:00）再次执行 `git ls-remote origin`：6 个分支的 SHA 与开始时完全相同，远端没有移动。原工作区复查：HEAD 仍为 `44115c7`（`liars-dice/initial-baseline`），`.gitignore` 的未提交修改与审查前相同（SHA-256 `7C3C78EE…B94E`），没有新的 reflog 条目，唯一的变化是新增未跟踪文件 `RESEARCH_AUDIT.md`。**审查截止点：上述 6 个 SHA。**

## 3. Proposal 逐项验收

### 3.1 Proposal 的来源与版本

| 文档 | 位置与时间 | 可得性 | 在本节的用途 |
|---|---|---|---|
| 根 `README.md` 的 “2. Expected Outcomes” | 全部 6 个分支同一 blob `7c69b2bd…`；提交 `7a02451`、`0b162a2`（12-03 17:55–17:56），此后未改 | 可读 | **现行可得的唯一 Proposal 文本**，下表 P-01 至 P-25 以它为准 |
| `proposal/final_proposal.md`、`proposal/proposal_draft.md`、`WebPPL期末项目方案报告.pdf` | 只被 `Yibo-task1-textbook:task1-textbook/docs/PLAN.md:5` 引用 | **不在任何分支，也不在本机** | 无法核对。`PLAN.md` 说 RQ1–RQ4 和实验条件“沿用 proposal draft” |
| `task1-textbook/docs/PLAN.md` | 文内标注 11-15 起草、更新到 12-05；Git 中 12-05 一次性提交 | 可读 | Task 1 的后续计划（E1–E4、统计方法、时间表），列为 PL-01 至 PL-10 |
| `Feasibility/feasibility_report.md`、`dataset_research/DATASET_REPORT.md` | 12-03 | 可读 | Task 2 的前期可行性结论 |
| 课程要求、评分标准、里程碑、会议记录 | — | **未找到**（仓库与本机课程目录均无） | 无法对照课程硬性要求 |

**限制**：原始 Proposal 文件缺失，下面的清单是从 README 重建的**暂定清单**，不能声称已核对全部承诺。如果 `final_proposal.md` 与 README 有出入，分母和判定都要重算。README 提交于 12-03，晚于 Task 1 的多数构建决定（11-15 起），所以它更像中期共识而不是最初提案。

### 3.2 范围变更记录

| 变更 | 依据 | 对分母的处理 |
|---|---|---|
| 麻将相关实验剔除 | 用户在审查指令中确认。仓库侧的相容记录：`Feasibility/feasibility_report.md:77,91`（“do not yet fulfill the proposal's strategic-opponent requirement for Mahjong”“Treat the existing Mahjong probes as secondary”）、`poker/results/INTEGRATION.md:7` | P-09 判“已取消”，不进分子分母 |
| Python control 推迟 | `PLAN.md:382`（12-03：“Python 对照和坑点速查表的消融等 E1 全部做完再考虑”）；`poker/protocol.json` `"python_control": false`；`Report/sections/discussion.tex:17` 承认没有 | 只是推迟，**没有取消的依据**，仍计入必做 |
| 种子规模 100–200 → 77 | `PLAN.md:54–57`（11-16、11-21，有理由） | README 没有写数量，不单列 |
| Gemini、Qwen 思考开停止 | `PLAN.md:384–387`（12-05：预算线、超时） | 模型覆盖仍计入必做，判部分完成 |
| E2、E4“先不做” | `PLAN.md:389`（12-05） | 属 PLAN 层，见 3.5 |

### 3.3 验收矩阵（README 层，必做）

判定用“完成、部分完成、未完成、证据不足、已取消”。“实现证据”指代码或数据存在，“执行证据”指有运行结果。分支缩写：TB = `Yibo-task1-textbook@26837bb`，LD = `liars-dice/initial-baseline@44115c7`，PK = `fengyu/poker-baseline@6b1315c`。

| P-ID | 原文短摘与出处（README 行号） | 现行要求与验收条件 | 对应分支与运行 | 实现证据 | 执行与结果证据 | 判定及依据 | 缺口与下一步 |
|---|---|---|---|---|---|---|---|
| P-01 | “deliver an automated benchmark and evaluation pipeline with two task families”（16） | 两个任务族都有可自动运行的出题、评测、判分流程 | TB、LD、PK 全部运行 | 三套 runner 与判分器 | 7,679 + 1,152 + 976 个 trial 记录 | **完成**。保留：三套流程各在未合并的分支上，跨任务汇总脚本未推送（I-01） | 合并或至少推送汇总脚本 |
| P-02 | “An easy tier from Probabilistic Models of Cognition”（18） | 基础档题来自 ProbMods | TB | `bench/seeds/seeds.csv`：probmods 21 个种子；基础档 25 个种子 | E1 的 T1、T2 结果 | **完成** | — |
| P-03 | “a hard tier built from agentmodels, problang, MacKay, Koller & Friedman, Grinstead & Snell and Blitzstein & Hwang”（18–20） | 难题档来自这六个来源 | TB | 实际来源：agentmodels 9、problang 11、G&S 17，另加 forestdb 12、bnlearn 7 | E1 的 T3、T4 结果 | **部分完成**。MacKay、Koller & Friedman、Blitzstein & Hwang 没有使用（`PLAN.md:145,408`：“还没下载”）；forestdb、bnlearn 是新增来源 | 报告已如实只列实际来源；README 应同步 |
| P-04 | “covering nested agents, large computations and random processes”（20） | 三类题都有 | TB | nested 70、compute 58、process 26 | E1 分类别结果 | **完成** | — |
| P-05 | “Difficulty knobs (number of variables, recursion depth) show how each approach scales”（20–21） | 沿某个旋钮连续放大，给出两种做法随规模的变化 | TB | E2 扫描 11 题已构建并冻结；36 个种子有 T3/T4 两个大小 | **E2 没有运行**；只有 T3 对 T4 的两点比较 | **部分完成**。有档位对比，没有扫描曲线 | 运行 E2，或把结论收窄为“两档对比” |
| P-06 | “every reference answer is checked by an independent Python solution”（21） | 每题有独立 Python 解并与参考程序一致 | TB | `build_problems/verify/` 165 个、`answers/` 165 个 | 全量重算两份分布 TV < 1.6e-12；按题面独立重算 9 题全对 | **完成（有保留）**。48/154 题的 Python 解是浮点；两份程序同一作者（Claude）、同一份事实表，团队记录过共同失效（I-07） | 修正“exact rational”“hand-written”“independent”的措辞 |
| P-07 | “Liar's Dice … Small pilots will assess difficulty”（23–25） | 有 Liar's Dice pilot | LD 历史提交 | `ea22a2a:liars-dice/results/cross_model/` | 48 题 × 3 个早期模型 | **完成**。数据只在历史提交 | 报告引用了这张表，应保留可取回的路径 |
| P-08 | “Texas Hold'em …”（23–25） | 有 Hold'em pilot | `fengyu/dataset-feasibility`、PK | `Feasibility/pilot.py`；P01、S00 两块 pilot 板 | Feasibility 未评测 LLM；P01、S00 的结果未发布 | **完成**（可行性层面）。pilot 的模型结果不可见 | 取回 P01、S00 结果 |
| P-09 | “Japanese Mahjong”（23） | — | — | Feasibility 有 3 道麻将概率题，被 `.gitignore` 排除 | 无 | **已取消**（用户确认） | README 仍写着麻将，应更新 |
| P-10 | “assess difficulty, data availability and whether exact reference answers are feasible”（25） | 有可行性结论 | `fengyu/dataset-feasibility`、`Huazhu---Dataset-Search` | 两份报告、`dataset_audit.json` | 结论：做 river 决策题；麻将放次要 | **完成**。保留：`DATASET_REPORT.md` 自述是文档调研，未验证数据样本 | — |
| P-11 | “build several dozen tasks on the most promising game(s)”（25–26） | 数十道题 | LD、PK | 72 + 61 题 | 全部评测 | **完成** | — |
| P-12 | “Each task is a decision from a game position, with an exact answer under a stated opponent model”（26） | 题面给出对手策略，参考答案精确 | LD、PK | 题面明示策略；oracle 代码 | 72 + 68 题参考答案由本审查的子审计独立重算，全部精确相等 | **完成**。题目问的是概率或三元分布，决策由判分器从后验推出 | — |
| P-13 | “against non-adversarial and adversarial (bluffing) opponents”（26–27） | 两类对手都有 | LD、PK | Dice：random / truth-dependent / private-hand；Hold'em：random / omniscient / private | 有分策略结果 | **完成** | — |
| P-14 | “For large positions we also compare approximate inference methods”（27） | 至少一种近似推理与精确推理的对比 | 无 | 全部分支的代码与文档中只出现这句 README 原文，没有 MCMC、rejection、SMC 等实现 | 无 | **未完成**。所有协议只用 `Infer({method: 'enumerate'})` | 做，或在 README 与报告中明确放弃 |
| P-15 | “models from the Claude, GPT, Gemini, DeepSeek, Qwen and GLM families, among others”（29） | 六个家族在两个任务上都评测 | TB、LD、PK | 配置齐全 | 四个家族在三个任务上完整；Gemini、Qwen 只有 Textbook 思考关（思考开只跑了 295 次、144 次 Direct 后中止）；游戏任务没有这两家 | **部分完成** | 报告已说明；README 应同步 |
| P-16 | “answering directly or in WebPPL with run-error feedback”（30） | 两种做法，WebPPL 有报错反馈 | TB、LD、PK | 三套 runner，最多 2 次修复 | 全部运行 | **完成** | 三个任务的反馈内容和触发条件不同，见第 6 节 |
| P-17 | “with thinking off and on”（30） | 两种思考设置 | TB、LD、PK | 各家的原生开关 | 四个家族齐全 | **完成**。保留：Claude 的“off”是 `between_tools` + medium effort，“on”是 adaptive，部分“on”调用思考 token 为 0 | 在正文说明 |
| P-18 | “plus a Python control”（30–31） | 用 Python 形式化的对照组 | 无 | TB 无代码（`PLAN.md:298`）；PK `python_control: false` | 无 | **未完成**。有明确依据：`discussion.tex:17` “without a Python control” | 做，或把“低资源语言”相关论断降级 |
| P-19 | “execution success rate”（31） | 报告程序可运行比例 | TB、LD、PK | 状态字段 | 主表 Runs 列 | **完成** | — |
| P-20 | “probabilistic accuracy (total variation distance)”（31） | 以 TVD 衡量分布准确性 | TB、LD、PK | Hold'em 以 TVD ≤ 0.001 为主判据；Textbook 记录了 `grade.tv`；Dice 的 `status` 用 TV < 0.001 | 报告只在 Hold'em 用 TVD；Textbook、Dice 的主指标是单个关键数值的相对容差 | **部分完成** | 报告 Textbook 的整分布正确率（`EXPERIMENTS.md` 第 10 节已有） |
| P-21 | “semantic correctness”（31–32） | 区分“能运行”与“分布正确” | TB、LD、PK | 状态分类；Hold'em 的反序、改权重探针；Sonnet 的骰子分布探针 | 静默错误计数；326/327、102/106 | **完成**（自动分类层面） | — |
| P-22 | “decision quality (accuracy, regret)”（32） | 决策正确率与 regret | LD、PK | PK `cases.csv` 有 `decision_correct`、`regret`；LD `scoring.py` 有 regret | 报告给了决策正确数；**regret 在报告中没有出现**，Dice 的逐题表没有决策列 | **部分完成** | 报告 regret，或从承诺中删去 |
| P-23 | “cost (tokens, latency)”（32） | token 与延迟 | TB、LD、PK | TB `costs.csv` 有 `seconds`；PK `attempts.csv` 有 `api_s`；LD 的公开表无延迟 | 报告给了 token 比和每答对一题的费用；**延迟在报告中没有出现**；Hold'em 花费未报告 | **部分完成** | 补延迟与 Hold'em 花费 |
| P-24 | “We analyze failures to separate modeling from WebPPL errors”（32–33） | 失败归因到建模错误或语言错误 | TB、LD、PK | 自动分类（始终未运行 / 运行但错）；JS 数组回调的正则统计；Sonnet 骰子程序的自动编辑审计 | results.tex 第 4.3 节 | **部分完成**。没有人工标注（`E1_REPORT.md:501–506` 列为后续）；GPT、GLM 的 0/1 退化程序成因未知；误归因结论的源码不可核 | 抽样人工标注 Textbook 失败程序（源码在仓库） |
| P-25 | “the project works if the benchmark separates the conditions and shows where each approach fails”（33–34） | 条件之间能拉开差距，并指出各自的失败方式 | 全部 | — | 思考关时 16 个单元中 8 个区间有利于 WebPPL、2 个有利于 Direct；失败类型分布不同 | **完成**。保留：差距的大小依赖修复次数和输出上限，见第 7 节 | — |

### 3.4 计数

现行必做项 24 项（P-01 至 P-25，去掉已取消的 P-09）：

| 状态 | 数量 | 项 |
|---|---:|---|
| 完成 | 15 | P-01、02、04、06、07、08、10、11、12、13、16、17、19、21、25 |
| 部分完成 | 7 | P-03、05、15、20、22、23、24 |
| 未完成 | 2 | P-14、P-18 |
| 证据不足 | 0 | — |
| 已取消（不计入） | 1 | P-09 |

**严格完成率 = 15 / 24 = 62.5%**（部分完成不折算）。这个比例的分母来自本审查对 README 的拆分，不是来自原始 Proposal；拆分粒度变化会改变数值，但不会改变两个事实：近似推理对比和 Python control 没有做，难度扫描只做到两档对比。

### 3.5 后续计划层（Task 1 的 `PLAN.md`，范围待确认）

这些条目写在团队内部计划里，是否属于对课程的承诺要看缺失的 `proposal_draft.md`。不计入 3.4 的分母。

| PL-ID | 计划内容与出处 | 状态 | 依据 |
|---|---|---|---|
| PL-01 | E1 主比较（`PLAN.md:209`） | 完成（四个家族） | 见第 4 节 |
| PL-02 | E2 难度扫描（:61, 210） | 已构建未运行 | 题库中 `variant=="sweep"` 11 题；`results/` 下只有 `e1/` |
| PL-03 | E3 全部失败案例人工标注（:211） | 未完成 | 只有自动分类 |
| PL-04 | E4 污染检查（:36–42, 212） | 已构建未运行 | 44 题已冻结，无结果 |
| PL-05 | WebPPL 坑点速查表消融（:203） | 未完成 | 唯一相关的是 Dice 分支在 Sonnet、24 题上的 Enhanced 提示词，已删除且未报告 |
| PL-06 | 容差敏感性：相对 1%、5%，绝对 0.01（:282） | 未完成（Textbook） | 报告只讨论了游戏任务的 1e-6 |
| PL-07 | McNemar 配对检验（:287） | 未完成 | `E1_REPORT.md:506` 列为后续 |
| PL-08 | 用变异程序检验判分器（:290） | 证据不足 | 代码与文档中未找到 |
| PL-09 | 写手家族 × 作答家族交互（`CONSTRUCTION_PLAN.md:385`） | 未完成 | 只有“去掉自家题 ≤1.9pp” |
| PL-10 | 采样档、口语版题面、续写探针（:84, 60, 349） | 未做（选做） | — |

### 3.6 计划外新增

不用来抵消 3.3 的缺口。

| N-ID | 内容 | 位置 | 状态 |
|---|---|---|---|
| N-01 | Hold'em two-street 补充集（8 板 × 2） | PK `data/holdem-styles-v1/` | 已运行；事后设计，已标注 exploratory |
| N-02 | 两条路线一致性分析（agree → correct） | appendix `tab:agreement` | 已报告；本审查从原始 JSON 重算，24 个数全部一致 |
| N-03 | Hold'em 语义探针（反序、改权重） | PK `semantic.py` | 已运行；只能核对标志计数 |
| N-04 | Sonnet 骰子程序的分布探针与自动编辑审计 | LD `scripts/probe_sonnet55.py`、`proposal_metrics.py` | 已运行；程序源码不在仓库 |
| N-05 | Enhanced WebPPL 提示词消融（Sonnet，24 题） | `ea22a2a:liars-dice/results/sonnet55_72/ablation24/` | 已运行，已从尖端删除，报告未提 |
| N-06 | Textbook 16 题判分更正与本地重判 | TB `fix_names_1205.py`、`regrade_1205.py` | 已完成，文档有披露；论文只有一句话 |
| N-07 | 每个种子两个实例（77 × 2） | TB | 已完成 |
| N-08 | “两条路线用同一模型对打整局 Liar's Dice”（discussion.tex:35 的 ongoing work）；展示讲稿提到的六人桌 Hold'em 200 手 | 仅文字 | **仓库中没有任何产物** |

### 3.7 未决项

1. 原始 Proposal 是否包含 README 没有的承诺（例如 RQ4、E1–E4 的条目），需要 `final_proposal.md`。
2. P-14、P-18 是正式放弃还是继续做，需要团队决定并写入报告。
3. 课程是否对重复次数、统计检验、代码提交方式有硬性要求，需要课程评分标准。

## 4. 实验实现与结果复核

### 4.1 从结论到运行的追溯链

```
论文结论（main:Report/sections/*.tex）
  └─ 表 full_results / extra_models、图 1–6、A1（main:Report/tables, figures）
       └─ make_tables.py / make_figures.py / paper_numbers.py          ← 只在本机 Final_Project\paper\scripts，未推送
            └─ data/{textbook_trials,dice_trials,poker_trials,gaps,team_comparison}.csv   ← 只在本机，未推送
                 └─ build_data.py（未推送）读取三个分支快照：
                      ├─ Textbook  @26837bb  results/e1/**/*.json + costs.csv      ← 含原始回复、程序、逐次判分
                      ├─ Dice      @ea22a2a  results/four_models_72/{matched,paired,comparison}.csv   ← 只有评分表
                      └─ Hold'em   @6b1315c  results/{cases,summary,breakdown,team_comparison}.csv    ← 只有脱敏评分表
```

逐级核对结果：

| 环节 | 本审查做了什么 | 结果 |
|---|---|---|
| 论文文本 ↔ 本机论文目录 | 21 个文件比 SHA-256 | 19 个相同，2 个表格片段只差换行符（E-M02） |
| 分支快照 → `data/*.csv` | 把 `build_data.py` 的副本放到项目外，对 mirror 检出的快照重跑 | 8 个 CSV 与本机数据相同（3 个只差换行符）；Dice 用 `ea22a2a` 或 `44115c7` 结果相同（E-M03） |
| `data/*.csv` → 表格 | 重跑 `make_tables.py` 副本 | `full_results.tex`、`extra_models.tex`、`appendix.tex` 与 `main` 上的版本相同（E-M04） |
| `data/*.csv` → 正文数字 | 重跑 `paper_numbers.py` 副本并逐项对照正文 | 输出与正文一致，例外见各小节（E-M05） |
| 逐 trial 记录 → 每个单元的计数 | 用自写脚本不经团队汇总代码重算 32 + 2 个单元 | 准确率、Δ、token 比全部相同（E-X01） |
| 原始回复 → 判分（仅 Textbook） | Direct 4,058 条用三种抽取实现重判；WebPPL 3,620 条用保存的数值重判 | 0 处不一致（E-T03、E-X04） |
| 预测值 → 判分（Dice、Hold'em） | 用表内预测值和独立重算的参考答案重判 | 0 处不一致（E-X05、E-X06、E-H04、E-D02） |
| 回复 → 预测值（Dice、Hold'em） | 无法做 | 原始回复不在仓库 |
| 程序 → 输出（全部任务） | 没有重新执行任何 WebPPL 程序 | 本机未安装 WebPPL，按指令不安装依赖 |
| 图 | 看了 Figure 1、3 的预览图并与数据对照；Figure 1 的引文、报错和修复行与 `results/e1/{direct,repair}/gpt/S24-2__0.json` 相符 | 其余图未逐点核对（E-M08） |

需要注意的口径：`full_results.tex` 的 Textbook 行和 Dice 的 Claude、GPT、DeepSeek 行并不是直接从这两个分支读出来的，而是从 Hold'em 分支的 `poker/results/team_comparison.csv` 转抄（该文件由 `integrate.py` 读取 Textbook@`ad6db0c` 和 Dice@`977d174` 生成），GLM 的 Dice 行再由 `build_data.py` 从 Dice@`ea22a2a` 追加。数值上三条来源一致（E-X01 的 `team_match` 检查），唯一的差别在 Runs 列：`T/claude/on` 82.0% 对 82.3%、`T/glm/off` 49.2% 对 49.4%，原因是转抄表把首个程序为 `format_mismatch` 的 trial 不算作“能运行”，而正文“521 / 297 个首个程序失败”用的是另一口径。

### 4.2 主表复算（32 个主单元 + 2 个附加单元）

“报告”列取自 `main:Report/tables/full_results.tex`；“复算”由本审查从逐 trial 表独立计算，bootstrap 为自写实现（numpy，10,000 次，按种子 / position / board 聚类，比率估计，百分位区间）。**“首次 Δ”是论文没有给出区间的口径：一次 WebPPL 生成对一次 Direct 生成。**

| 运行 ID | n | Direct ✓ | 首次 ✓ | 最终 ✓ | 最终 Δ 报告 [CI] | 最终 Δ 复算 [CI] | 首次 Δ 复算 [CI] | token 比 报告 / 复算 |
|---|---:|---:|---:|---:|---|---|---|---|
| `T/claude/off` | 362 | 254 | 304 | 330 | +21.0 [13.2, 29.4] | +21.0 [13.0, 29.5] | +13.8 [5.7, 22.2] | 1.55 / 1.55 |
| `T/claude/on` | 362 | 328 | 295 | 349 | +5.8 [1.2, 11.2] | +5.8 [1.1, 11.2] | **−9.1 [−16.5, −2.5]** | 0.38 / 0.38 |
| `T/gpt/off` | 362 | 134 | 268 | 306 | +47.5 [37.2, 57.3] | +47.5 [37.4, 57.1] | +37.0 [25.9, 47.7] | 2.94 / 2.94 |
| `T/gpt/on` | 362 | 324 | 320 | 356 | +8.8 [3.8, 14.6] | +8.8 [3.8, 14.9] | −1.1 [−7.1, 4.6] | 1.04 / 1.04 |
| `T/deepseek/off` | 362 | 220 | 138 | 205 | −4.1 [−13.7, 5.5] | −4.1 [−13.7, 5.8] | **−22.7 [−33.9, −11.7]** | 1.52 / 1.52 |
| `T/deepseek/on` | 362 | 300 | 287 | 334 | +9.4 [3.2, 16.3] | +9.4 [3.1, 16.2] | −3.6 [−10.5, 3.8] | 0.60 / 0.60 |
| `T/glm/off` | 362 | 121 | 150 | 202 | +22.4 [12.6, 31.9] | +22.4 [12.7, 31.7] | +8.0 [−2.2, 18.2] | 1.71 / 1.71 |
| `T/glm/on` | 362 | 260 | 237 | 313 | +14.6 [7.9, 22.2] | +14.6 [7.7, 22.3] | −6.4 [−15.3, 2.3] | 0.66 / 0.66 |
| `T/gemini/off`（low） | 362 | 302 | 294 | 328 | +7.2 [−0.6, 15.4] | +7.2 [−0.6, 15.4] | −2.2 [−10.4, 6.3] | — / 0.49 |
| `T/qwen/off` | 362 | 214 | 188 | 236 | +6.1 [−3.2, 15.4] | +6.1 [−3.4, 15.4] | −7.2 [−17.2, 2.8] | — / 0.48 |
| `D/claude/off` | 72 | 35 | 67 | 67 | +44.4 [24.1, 66.7] | +44.4 [23.9, 66.7] | +44.4 [23.9, 66.7] | 0.89 / 0.89 |
| `D/claude/on` | 72 | 69 | 64 | 64 | −6.9 [−15.4, 1.5] | −6.9 [−15.3, 1.5] | −6.9 [−15.3, 1.5] | 0.27 / 0.27 |
| `D/gpt/off` | 72 | 11 | 31 | 32 | +29.2 [13.4, 44.3] | +29.2 [13.7, 44.4] | +27.8 [11.1, 44.0] | 1.98 / 1.98 |
| `D/gpt/on` | 72 | 67 | 71 | 71 | +5.6 [0.0, 12.3] | +5.6 [0.0, 12.5] | +5.6 [0.0, 12.5] | 0.48 / 0.48 |
| `D/deepseek/off` | 72 | 28 | 37 | 47 | +26.4 [8.1, 47.0] | +26.4 [8.3, 47.1] | +12.5 [−6.1, 33.8] | 0.60 / 0.60 |
| `D/deepseek/on` | 72 | 71 | 60 | 71 | +0.0 [−4.2, 3.7] | 0.0 [−4.3, 3.7] | **−15.3 [−24.3, −7.4]** | 0.40 / 0.40 |
| `D/glm/off` | 72 | 16 | 18 | 27 | +15.3 [0.0, 30.0] | +15.3 [0.0, 30.1] | +2.8 [−14.9, 21.2] | 0.78 / 0.78 |
| `D/glm/on` | 72 | 52 | 50 | 56 | +5.6 [−6.6, 19.4] | +5.6 [−6.6, 19.4] | −2.8 [−14.3, 9.8] | 0.21 / 0.21 |
| `H-river/claude/off` | 45 | 45 | 45 | 45 | +0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1.14 / 1.14 |
| `H-river/claude/on` | 45 | 45 | 45 | 45 | +0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 1.12 / 1.12 |
| `H-river/gpt/off` | 45 | 41 | 40 | 45 | +8.9 [0.0, 20.0] | +8.9 [0.0, 20.0] | −2.2 [−11.1, 6.7] | 2.07 / 2.07 |
| `H-river/gpt/on` | 45 | 45 | 40 | 45 | +0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | **−11.1 [−22.2, −2.2]** | 1.70 / 1.70 |
| `H-river/deepseek/off` | 45 | 45 | 20 | 26 | −42.2 [−53.3, −31.1] | −42.2 [−53.3, −31.1] | **−55.6 [−66.7, −42.2]** | 1.12 / 1.12 |
| `H-river/deepseek/on` | 45 | 45 | 40 | 43 | −4.4 [−11.1, 0.0] | −4.4 [−11.1, 0.0] | **−11.1 [−22.2, −2.2]** | 2.51 / 2.51 |
| `H-river/glm/off` | 45 | 34 | 22 | 33 | −2.2 [−17.8, 11.1] | −2.2 [−17.8, 11.1] | **−26.7 [−40.0, −11.1]** | 1.49 / 1.49 |
| `H-river/glm/on` | 45 | 45 | 33 | 45 | +0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | **−26.7 [−40.0, −15.6]** | 1.24 / 1.24 |
| `H-2s/claude/off` | 16 | 16 | 15 | 16 | +0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | −6.2 [−18.8, 0.0] | 0.85 / 0.85 |
| `H-2s/claude/on` | 16 | 15 | 14 | 14 | −6.2 [−25.0, 12.5] | −6.2 [−25.0, 12.5] | −6.2 [−25.0, 12.5] | 0.60 / 0.60 |
| `H-2s/gpt/off` | 16 | 1 | 13 | 14 | +81.2 [62.5, 100.0] | +81.2 [62.5, 100.0] | +75.0 [50.0, 100.0] | 2.31 / 2.31 |
| `H-2s/gpt/on` | 16 | 14 | 11 | 16 | +12.5 [0.0, 25.0] | +12.5 [0.0, 31.2] | −18.8 [−56.2, 18.8] | 1.23 / 1.23 |
| `H-2s/deepseek/off` | 16 | 16 | 0 | 6 | −62.5 [−87.5, −31.2] | −62.5 [−87.5, −31.2] | **−100.0** | 1.13 / 1.13 |
| `H-2s/deepseek/on` | 16 | 16 | 13 | 15 | −6.2 [−18.8, 0.0] | −6.2 [−18.8, 0.0] | **−18.8 [−37.5, −6.2]** | 0.92 / 0.92 |
| `H-2s/glm/off` | 16 | 3 | 6 | 9 | +37.5 [18.8, 62.5] | +37.5 [12.5, 62.5] | +18.8 [−12.5, 43.8] | 1.17 / 1.17 |
| `H-2s/glm/on` | 16 | 16 | 13 | 16 | +0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | −18.8 [−37.5, 0.0] | 0.31 / 0.31 |

容差依据：计数和比例要求完全相同（实际全部相同）；区间端点允许蒙特卡洛误差（10,000 次时约 ±0.3pp）加一个离散步长（Hold'em 为 1/n）。所有单元“区间是否含 0”的结论与报告相同。

由这张表得到的汇总（四个主家族，E-X01）：

| 口径 | 思考关 | 思考开 |
|---|---|---|
| 报告：合并准确率 Direct → 首次 → 最终 | 51.5 → 59.3 → 71.2 | 86.5 → 80.5 → 93.6 |
| 复算：同上 | 51.5 → 59.3 → 71.2（1,020 / 1,174 / 1,410 of 1,980） | 86.5 → 80.5 → 93.6（1,712 / 1,593 / 1,853 of 1,980） |
| 报告：16 个单元最终 Δ 的均值 | +13.9 | +2.4 |
| 复算：同上 | +13.9 | +2.4 |
| 报告：区间有利于 WebPPL / Direct / 含 0 | 8 / 2 / 6 | 4 / 0 / 12 |
| 复算（最终 Δ） | 8 / 2 / 6 | 4 / 0 / 12 |
| **复算（首次 Δ）：均值** | **+1.7** | **−9.4** |
| **复算（首次 Δ）：有利于 WebPPL / Direct / 含 0** | **5 / 4 / 7** | **0 / 6 / 10** |
| 四个评测集等权的准确率 | 57.4 → 59.0 → 71.3 | 92.2 → 82.8 → 94.6 |

“8 / 2”“4 / 0”的计数把下界恰为 0.0 的三个单元（`D/gpt/on`、`D/glm/off`、`H-river/gpt/off`）算作“含 0”，这是保守的处理。未做多重比较校正。

### 4.3 Textbook（`Yibo-task1-textbook`）

#### 4.3.1 运行台账

`task1-textbook/schemeB-pilot/results/e1/` 下 22 个目录，7,679 个 JSON（E-T01）。每条记录含完整提示词、原始回复、提取的程序、逐次判分、用量和 `called_at`。全部调用发生在 **2026-12-05 00:10–17:41（−05:00）**；记录里的 `model_id` 来自配置而不是服务端返回值；`temperature` 全为 null；`max_retries` 全为 2。

| 运行 ID | Direct 文件 / 状态 | WebPPL 文件 / 最终状态 | 说明 |
|---|---|---|---|
| `T/claude/off` | 362：pass 254、wrong 108 | 362：pass 329、wrong_dist 18、runtime 10、timeout 4、syntax 1 | `S77__0`：整分布正确但取关键值时第二次运行超时，按错计（团队已披露） |
| `T/claude/on` | 362：pass 328、wrong 12、no_answer 21、api_timeout 1 | 362：pass 347、wrong_dist 7、其余 8 | Direct 20 次 64k 截断、1 次 refusal、1 次三连超时 |
| `T/gpt/off` | 362：pass 134、wrong 225、no_answer 3 | 362：pass 300、wrong_dist 26、runtime 34、其余 2 | 无截断 |
| `T/gpt/on` | 362：pass 324、wrong 10、no_answer 28 | 362：pass 356、wrong_dist 3、其余 3 | 28 次未截断但明确表示无法给出数值（27 次在 T4） |
| `T/deepseek/off` | 362：pass 220、wrong 126、no_answer 16 | 362：pass 200、wrong_dist 34、runtime 60、syntax 58、其余 10 | Direct 16 次 16k 截断 |
| `T/deepseek/on` | 362：pass 300、wrong 4、no_answer 58 | 362：pass 331、wrong_dist 9、其余 22 | Direct 58 次 64k 截断 |
| `T/glm/off` | 362：pass 121、wrong 225、no_answer 16 | 362：pass 199、wrong_dist 48、syntax 74、runtime 39、其余 2 | Direct 17 次截断（其中 1 次仍抽到数值） |
| `T/glm/on` | 362：pass 260、wrong 13、no_answer 89 | 362：pass 312、wrong_dist 13、其余 37 | Direct 89 次 64k 截断；Direct 分两段跑（01–03 时 233 条，17 时 129 条） |
| `T/gemini/off` | 362：pass 302、wrong 22、no_answer 38 | 362：pass 328 | “思考关”实为最低思考档 |
| `T/qwen/off` | 362：pass 214、wrong 14、no_answer 134 | 362：pass 233 | Direct 134 次截断 |
| `T/gemini/on` | **295**（缺 67） | 无 | 在预算线停止；只有 Direct |
| `T/qwen/on` | **144**（1 条 `api_error`，有效 143；44 条超时） | 无 | 因超时率停止；只有 Direct |

（WebPPL 一列的状态是整分布口径 `grade.status`；计分用关键值口径 `key.status`，两者在主 8 个单元有 23 条分叉：22 条关键值对而整分布不对、1 条相反。）

- 10 个完整单元无缺失、无重复。分母都是 362，失败全部计入。
- **运行所用代码 SHA 未知**：代码、题库、结果在 12-05 21:49 的单个提交 `ad6db0c` 里一起进入 Git，晚于全部调用；文档记载运行期间改过 `providers.py` 和 `run_b.py`。可以确认的是：4,058 条 Direct 提示词与已提交模板和冻结题面逐字相同，3,620 条 WebPPL 提示词含冻结题面和 `return_spec`（E-T09）。
- **被覆盖的记录不可见**：续跑逻辑只重做 `api_error` 的文件并覆盖；文档记载多次重跑，运行日志被 `.gitignore` 排除。

#### 4.3.2 关键数字复算

主表 8 行见 4.2。正文其余数字：

| 报告位置 | 报告值 | 复算值 | 结论 |
|---|---|---|---|
| results.tex:35 T3→T4 Direct 降 16–32pp，到 50%–80% | — | 15.8 / 18.8 / 29.5 / 31.7；50.0–80.3 | 一致 |
| results.tex:35 WebPPL 降 1–11pp，79.5%–97.7% | — | 0.6 / 3.9 / 8.8 / 11.3；79.5–97.7 | 一致 |
| results.tex:36 nested 类 Direct 62–84%，增益 +9.9 到 +20.9，唯一四家都显著 | — | 62.1–84.1；+9.9 / +14.3 / +12.6 / +20.9，区间下界 1.2–10.8；compute 只有 DeepSeek 显著，process 无 | 一致（E-X03） |
| results.tex:61 思考关失败 684/719 为错数 | — | 684 / 719 | 一致 |
| results.tex:62 思考开错数 39，“answers that never arrive (196)” | 196 | no_answer 196 + api_timeout 1 = **197** | 差 1 |
| results.tex:62 DeepSeek、GLM 触顶 58、89 次，GPT “declines” 28 次 | — | 58 / 89 / 28 | 一致；28 条回复子审计逐条读过，均明确表示不借助计算无法给出数值 |
| results.tex:63 有数字时 95–99% 正确 | — | 95.2–98.7 | 一致 |
| results.tex:66 首个程序失败 521、297；修复恢复 183、213 | — | 521 / 297；183 / 213 | 一致 |
| results.tex:67 始终未运行 289、69；运行但错 116、27 | — | 289 / 69；116 / 27 | 一致 |
| results.tex:69 JS 数组回调 3/2,374、98/364、37/158 | — | 用本机 `build_data.py` 的正则 `\.(filter|map|reduce|some|every|forEach)\s*\(` 得 3 / 98 / 37；排除 `_.` 前缀则为 3 / 92 / 34 | 用团队脚本可复现；数值对正则定义敏感（I-18） |
| results.tex:97 每答对一题 $0.026 对 $0.120；GPT 98.3%、约 $0.008 | — | $0.0259 / $0.1197；98.3%、$0.0083 | 一致 |
| appendix `tab:agreement` 24 个数 | 见表 | 本审查从原始 JSON 重算，全部相同（E-X04） | 一致 |
| appendix.tex:234 去掉自家题影响 ≤1.9pp | — | 最大 1.89pp（DeepSeek 思考关 Direct） | 一致 |
| appendix.tex:57 类型错误不修复影响 6/2,896 | — | 6 | 一致 |
| appendix.tex:171 Gemini、Qwen 在 T4 各 +24.2pp | — | 63.6 → 87.9；33.3 → 57.6 | 一致 |
| appendix.tex:25 “Gemini … after 295 of 724 direct trials” | 295 / 724 | Direct 计划数是 362；724 是两种方法合计 | 分母表述不准 |
| checklist.tex:117 四家 Textbook 约 $187 | — | $186.86（按标价） | 一致 |

#### 4.3.3 12-05 的 16 题判分更正：报告中没有写出的数字

E1 跑完后，团队发现 16 道题的参考程序返回值用的是题源里的内部名字（如 “B”），而提示词里的 `return_spec` 要求模型返回故事里的名字（如 “Harbor House”）。按提示词写对的程序因此被判错。团队改了这 16 题参考程序的返回名和 `query`，用已保存的程序在本地重判（`fix_names_1205.py`、`regrade_1205.py`；记录在 `docs/EXPERIMENTS.md` 第 9、10 节和 `FROZEN.txt`）。

本审查从每条记录的 `regraded_1205` 字段还原了更正前的判定（E-T04）：

| 运行 ID | 更正前最终 ✓ | 更正后最终 ✓ | 更正前 Δ [CI] | 更正后 Δ [CI] | 两种方法都去掉这 16 题（n = 316）的 Δ [CI] |
|---|---:|---:|---|---|---|
| `T/claude/off` | 299 | 330 | +12.4 [1.4, 23.3] | +21.0 [13.0, 29.4] | +22.5 [13.9, 31.7] |
| `T/gpt/off` | 273 | 306 | +38.4 [27.5, 49.2] | +47.5 [37.6, 57.3] | +45.9 [35.3, 56.4] |
| `T/deepseek/off` | 191 | 205 | −8.0 [−18.3, 2.4] | −4.1 [−13.5, 5.5] | −0.9 [−10.7, 9.2] |
| `T/glm/off` | 190 | 202 | +19.1 [9.2, 28.9] | +22.4 [12.9, 32.0] | +25.0 [15.3, 34.9] |
| `T/claude/on` | 312 | 349 | **−4.4 [−13.5, 4.0]** | +5.8 [1.2, 11.0] | +6.3 [1.0, 12.4] |
| `T/gpt/on` | 321 | 356 | **−0.8 [−10.2, 8.2]** | +8.8 [3.8, 14.7] | +10.1 [4.6, 16.6] |
| `T/deepseek/on` | 302 | 334 | **+0.6 [−9.3, 9.9]** | +9.4 [2.9, 16.2] | +10.8 [4.0, 18.1] |
| `T/glm/on` | 284 | 313 | **+6.6 [−2.6, 15.9]** | +14.6 [7.6, 22.0] | +15.5 [8.4, 23.2] |

判断：

- **更正本身站得住。** 题面、`return_spec`、关键答案和概率都没有变（冻结前后全量 diff 恰为这 16 题的 `reference` 和 `query`，SHA-256 与 `FROZEN.txt` 吻合，E-T05）；被改掉的判分惩罚的是“按提示词要求命名”。不依赖改名是否正确的处理（两种方法都去掉这 16 题）给出同向、同样显著的结果。
- **披露不够。** 思考开时 Textbook 四个单元“区间不含 0”的结论，在更正前一个都不成立；引言里“思考开时 16 个区间中 4 个有利于 WebPPL”说的正是这 4 个单元。论文只在 appendix.tex:230 用一句话说“renamed … no probability or key answer changed”，没有说更正发生在看到结果之后，也没有说它使 223 条主 trial 由错变对。
- 更正只可能有利于 WebPPL（Direct 只比一个数）。应在正文或附录给出上表，并把“去掉 16 题”的结果作为稳健性检验。

#### 4.3.4 思考开时的优势来自哪里

把思考开的 Textbook 配对差拆开（E-X02、E-X03）：

| 运行 ID | 全部 trial 的 Δ | Direct 没给出数值的 trial 数（其中 WebPPL 答对） | 只看 Direct 给出了数值的 trial：n，Direct，WebPPL，Δ |
|---|---|---|---|
| `T/claude/on` | +5.8 | 22（19） | 340，96.5%，97.1%，+0.6 |
| `T/gpt/on` | +8.8 | 28（27） | 334，97.0%，98.5%，+1.5 |
| `T/deepseek/on` | +9.4 | 58（42） | 304，98.7%，96.1%，−2.6 |
| `T/glm/on` | +14.6 | 89（63） | 273，95.2%，91.6%，−3.7 |

T4 上更明显：Direct 没给出数值的比例是 17% / 20% / 34% / 46%（Claude / GPT / DeepSeek / GLM）；在 Direct 给出了数值的 T4 trial 上，两种方法的准确率是 96.4 对 95.5、97.1 对 98.1、97.7 对 94.3、93.0 对 93.0。

这是有条件的描述，不是因果估计（没给出数值的题本身更难）。它说明的是：**思考开时 Textbook 上的优势，数值上几乎全部由“Direct 在 64,000 token 上限内没有产出答案”加上“WebPPL 有两次修复机会”构成**；一旦 Direct 写出了数字，它和修复后的 WebPPL 一样准。论文在 results.tex:63 自己写了“the bottleneck is budget more than reasoning quality”，但 results.tex:19 的“reliable advantage”和摘要都没有带这个条件。

#### 4.3.5 采样方差与加权

- T3、T4 每题 3 次采样。三次结果不一致的题目占比（E-X02）：思考关 Direct 18%–35%、WebPPL 8%–40%；思考开 Direct 9%–26%、WebPPL 5%–22%。也就是说，**单次采样的条件（Dice、Hold'em、Textbook 的 T1/T2）有相当的运行间噪声**，而报告的区间只反映题目之间的差异。
- 百分比是 trial 加权，T3、T4 占 312/362 = 86%。按每题等权重算，Δ 小 0.7–5.1pp，方向不变（例如 `T/gpt/off` +47.5 → +42.4，`T/claude/on` +5.8 → +4.6）。
- 2% 相对容差对 Direct 偏宽：容差收紧到 1%、0.5% 时 Direct 下降而 WebPPL 基本不变，Δ 变大（E-T12）。现行容差对主结论是保守的。

#### 4.3.6 题库的核查结果

| 报告声明（位置） | 核查 | 结论 |
|---|---|---|
| 77 种子、154 题、58 / 70 / 26、T1–T4 为 26 / 24 / 60 / 44、362 trial（benchmark.tex:18–20） | 全量程序化统计 | 全部相同（E-T05） |
| 分档规则与阈值 300（appendix.tex:228） | 154 题逐题核对 | 0 例违反。未披露：阈值锚定在 pilot 中 Direct 0/6 的两道题上（`CONSTRUCTION_PLAN.md:145`，`PLAN.md:93`） |
| “frozen before any tested model saw them”（benchmark.tex:21） | 时间戳、调用日志、文档 | **字面不成立**，见 I-05 |
| 16 题更正只改名（appendix.tex:230） | 冻结前后全量 diff | 属实 |
| “computed twice, in Python with exact rational arithmetic and by a hand-written WebPPL program”（benchmark.tex:6） | 读 `verify/*.py`、构建文档 | 两份解一致（165/165，TV < 1.6e-12）。但 48/154 题的 Python 解是浮点；参考程序由 Claude 或脚本生成；两份解同一作者、同一事实表（I-07） |
| 独立重算 | 按固定哈希规则抽 9 题（3 类 × 4 档），只读题面重算 | 9/9 与参考答案一致（E-T15）。其余 145 题只验证了两份团队程序彼此一致 |
| 种子抽取“stratified random sampling within fixed quotas”（appendix.tex:224） | 独立重放抽取 | 1,090 个候选的状态与日志逐行相同（E-T06）。但名额迭代调整过，两格是全取，抽中 155 个后由 Claude 做资格审核删掉 78 个 |
| “about 715 Grinstead and Snell exercises” | `gs_exercises.csv` | 695 |
| “the pair straddles the T3/T4 boundary”（52 个难题种子） | 统计 | 只有 36 对跨线，12 对同在 T3，4 对同在 T4 |
| Answer: “one probability”（`tab:benchmark`） | `truth.json` | 19/154 题的关键答案是期望值（不在 [0,1]） |
| 写手轮换、检查者来自其他家族 | `assignments.csv` 与 1,093 条调用日志 | 属实；没有因检查未过或模型表现而删题的记录（E-T08） |
| 难度扫描与污染检查“built and frozen … but were not run” | 题库与结果目录 | 属实 |

一个待复查的信号：`S02`（T4，参考答案 0.6778）上，4 个家族的 6 个程序和 2 个 Direct 答案聚集在 0.627–0.628，参考答案只被 GPT 的程序复现（E-T11）。题面是否有第二种合理读法没有裁决，涉及每个单元 3 条 trial。

### 4.4 Liar's Dice（`liars-dice/initial-baseline`）

#### 4.4.1 运行台账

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

#### 4.4.2 关键数字复算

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
| results.tex:76–77 Claude 13 个静默错误，11 个 misattribution，其中 10 个 Direct 正确 | 13 / 11 / 10 | 13 / 11 / 10 | 数值一致；机制表述见 4.4.4 |
| results.tex:80、82 决策 217 vs 225（关），277 vs 270（开） | — | 同 | 一致 |
| appendix.tex:250 题族数 3/15/6/6/6/12/12/12 | — | 同 | 一致 |
| appendix.tex:253–254 设计检查 | — | 三族各 6/6 分布在 0.5 两侧；配对题最小位移 0.075；捷径最小偏差 2.06τ | 一致（E-D03） |
| appendix.tex:61 1e-6 下 Claude 思考开的差距反转 | — | Direct 5/72，WebPPL 64/72 | 一致 |
| appendix `tab:pilot`（48 题早期 pilot） | 见表 | 从 `ea22a2a:liars-dice/results/cross_model/scores.jsonl` 取回后复算，12 个数全部相同 | 一致，但数据**只在历史提交**（E-D07） |
| checklist.tex:117 约 $10 + CNY 112 | — | USD 10.46，CNY 111.98（按标价估算） | 一致 |

72 题参考答案：子审计自写穷举（精确分数，枚举 6^n 个有序骰面和类型）与 `dataset/answers.jsonl` 72/72 完全相同，题面、答案可由入库生成器按固定种子逐字节重建（E-D03）。“An independent WebPPL enumeration confirms every answer to within 1e-9”（appendix.tex:247）有代码（`scripts/build_dataset.py:35–40`），**没有运行记录**，本机也未执行 WebPPL，判为证据不足。

#### 4.4.3 证据断点

报告结论 → `paper_numbers.py` / `make_tables.py`（本机，未推送）→ `matched.csv`（已推送，可复算）→ **断点** → 模型原始回复、生成的 WebPPL 程序、逐次调用记录（在被忽略的 `runs/`，不在仓库）。因此：

- “预测值 → 判分 → 汇总 → 论文数字”这一段已全量独立复算。
- “回复文本 → 预测值”（答案抽取、程序执行、状态、token、stop 原因）无法复核。
- 39 个 GPT、30 个 GLM 的 0/1 退化程序成因无法核实，报告自己也说明了这一点（results.tex:74）。

#### 4.4.4 需要降级或补充披露的表述

1. **misattribution 的证据层级**。“11 个程序用 observer 的点数给 bid 加权”（results.tex:76）是对源码的陈述，而源码不在仓库。可公开验证的只有：这 11 个预测值与同一局面随机策略题的参考答案相差 <1e-6（E-X07），以及 `failures.csv` 里“只改一处后恢复精确答案”的记录值。此外这 11 例是 **6 道共用同一模板的 T1/T2 题在两个思考设置下的重复**（关 5、开 6）；另 2 道措辞不同的 T3 private-hand 题 Claude 4/4 全对，其他三个模型没有一例出现同样的数值模式。附录的代码清单已注明是示意而非模型原文。
2. **题族设计的事后性未披露**。`EXPERIMENTS.md`：“The first 24 questions informed the design of the remaining 48”；`ea22a2a:liars-dice/data/extension48/README.md:9`：“The original results informed this design. The extension deliberately emphasizes diagnostic problems”。nested、sensor、dual 三族（36 题）是在看过前 24 题的结果后加入的，而“10/168 对 100”主要来自这三族。具体题目的抽取只看 oracle、不看模型输出。报告对 two-street 写了“designed after we saw ceiling effects”，对 Dice 没有相应说明。
3. **已做未报的消融**。`ea22a2a:liars-dice/results/sonnet55_72/ablation24/` 是加了“避免 JavaScript 数组回调”等指引的 Enhanced 提示词，只在 Sonnet 5.5、24 题上做过，结果持平（关 22/24 对 22/24，开 21/24 对 22/24）。该目录在 `44115c7` 被删除，报告没有提到，而 discussion.tex:11 推测这类提示“might prevent many”。这项消融是在本来没有运行失败的模型上做的，对该推测既不支持也不否定。
4. **pilot 表的解读**。Sonnet 4.6 的 16/48 来自 1e-6 口径和事后抽取；同一批回答按 τ 口径是 48/48，且它实际写了解释（违反 answer-only 指令）。“禁止推理使直接作答几乎无用”只被 Haiku 4.5 和 DeepSeek V3.2 两行支持。pilot 用 temperature 0.5、另一套 48 题，报告未写。
5. **截断与拒答**。GLM 思考关的 8 次 16k 截断、Claude 的 2 次 refusal 没有在正文出现；“thinking off 时 Direct 的失败是算错”对 GLM 不完全成立（56 个失败里 8 个是截断）。

### 4.5 Texas Hold'em（`fengyu/poker-baseline`）

#### 4.5.1 运行台账

逐 trial 文件 `poker/results/cases.csv`（976 行）和逐回复文件 `attempts.csv`（1,122 行）。运行 ID 记为 `H-river/<模型>/<off|on>`（数据集 `holdem-v1`，P02–P16）和 `H-2s/<模型>/<off|on>`（`holdem-styles-v1`，S01–S08）。计数由本审查重算（E-X01、E-X06），与子审计一致（E-H02）。

| 运行 ID | n | Direct ✓ | 首次 ✓ | 最终 ✓ | 首次能运行 | 反馈 / 修复成功 | 始终未运行 / 运行但错 | token（D / W） |
|---|---:|---:|---:|---:|---:|---|---|---|
| `H-river/claude/off` | 45 | 45 | 45 | 45 | 45 | 0 / 0 | 0 / 0 | 51,251 / 58,558 |
| `H-river/claude/on` | 45 | 45 | 45 | 45 | 45 | 0 / 0 | 0 / 0 | 65,135 / 72,929 |
| `H-river/gpt/off` | 45 | 41 | 40 | 45 | 40 | 5 / 5 | 0 / 0 | 22,656 / 46,870 |
| `H-river/gpt/on` | 45 | 45 | 40 | 45 | 40 | 5 / 5 | 0 / 0 | 33,652 / 57,088 |
| `H-river/deepseek/off` | 45 | 45 | 20 | 26 | 27 | 18 / 6 | **6 / 13** | 63,698 / 71,505 |
| `H-river/deepseek/on` | 45 | 45 | 40 | 43 | 41 | 4 / 3 | 1 / 1 | 77,708 / 195,087 |
| `H-river/glm/off` | 45 | 34 | 22 | 33 | 27 | 18 / 11 | 6 / 6 | 49,352 / 73,463 |
| `H-river/glm/on` | 45 | 45 | 33 | 45 | 33 | 12 / 12 | 0 / 0 | 346,420 / 428,434 |
| `H-2s/claude/off` | 16 | 16 | 15 | 16 | 15 | 1 / 1 | 0 / 0 | 34,984 / 29,906 |
| `H-2s/claude/on` | 16 | 15 | 14 | 14 | 16 | 0 / 0 | 0 / 2 | 51,137 / 30,922 |
| `H-2s/gpt/off` | 16 | 1 | 13 | 14 | 13 | 3 / 1 | 2 / 0 | 11,885 / 27,460 |
| `H-2s/gpt/on` | 16 | 14 | 11 | 16 | 11 | 5 / 5 | 0 / 0 | 26,175 / 32,170 |
| `H-2s/deepseek/off` | 16 | 16 | 0 | 6 | 2 | 14 / 6 | 8 / 2 | 55,551 / 62,803 |
| `H-2s/deepseek/on` | 16 | 16 | 13 | 15 | 14 | 2 / 2 | 0 / 1 | 95,942 / 88,305 |
| `H-2s/glm/off` | 16 | 3 | 6 | 9 | 7 | 9 / 3 | 5 / 2 | 40,905 / 48,053 |
| `H-2s/glm/on` | 16 | 16 | 13 | 16 | 13 | 3 / 3 | 0 / 0 | 409,440 / 125,472 |

- 计划数 = 实际数；全部 `split=evaluation`、`protocol=poker-v3`、`sample=0`。全量一致性扫描（序号、token 求和、first/final 关系、重复键等 17 项）0 处异常（E-H05）。
- 全部 1,122 次回复的 `stop` 为 `stop` 或 `end_turn`，没有截断、没有超时；程序失败全部是 `runtime`（174 次）。Direct 的 4 次 `invalid_output` 都来自 GLM 思考关，原因无法从公开数据判断。
- 参数（`protocol.json`、`plan.py:10–27`）：同样的四个模型 ID，16,000 / 64,000，不发 temperature，最多 2 次修复，程序在无网络的 Docker 内跑，60 秒上限。
- **运行日期未知**：公开数据没有时间戳。v3 代码引用的 Dice 提交 `977d174` 是 12-20 07:05，结果提交是 12-20 16:42，运行应在 12-19 到 12-20 之间（【推断】）。
- **先冻结后运行无法由 Git 证明**：v3 运行代码与 two-street 数据集（`8042d49`）和全部结果（`6b1315c`）的提交时间同为 12-20 16:42:42。river 的题目文件自 `d1fad65`（12-17）后未变，这一点可以证明。子审计用入库的提示词、数据和协议离线重建了两个请求清单，SHA-256 与文档记录一致（E-H03），说明入库内容能重现文档声称的请求。
- `Claude` 的“thinking on”是 adaptive：two-street 的 16 次 WebPPL 调用思考 token 全为 0，river WebPPL 45 次里 13 次为 0，river Direct 45 次里 8 次为 0（E-X06）。DeepSeek、GLM 思考关没有可核的 reasoning 字段。

#### 4.5.2 关键数字复算

| 报告位置 | 报告值 | 复算值 | 结论 |
|---|---|---|---|
| `full_results.tex` Hold'em 16 行 | 见表 | 计数与比例全部相同 | 一致（E-X01、E-H02） |
| 16 行的 95% CI | 见表 | 按仓库算法（`random.Random(72)`）逐位复现；本审查换实现后有 2 个端点差一个 6.25pp 的离散步长（`H-2s/gpt/on` 上界 25.0 对 31.2，`H-2s/glm/off` 下界 18.8 对 12.5） | 一致；8 个 board 时区间端点不稳定，但都不改变“是否含 0” |
| results.tex:47 river Direct 345/360（思考开 180/180），WebPPL 327 | — | 345（165 + 180），327 | 一致 |
| results.tex:48 two-street 思考关 Direct 36/64，+14.1pp [6.3, 21.9]，GPT 1→14，GLM 3→9 | — | 36；+14.1 [6.2, 21.9]；1→14；3→9 | 一致 |
| results.tex:16 DeepSeek river 45→26 | — | 45→26 | 数字一致，**归因不成立**，见下 |
| results.tex:82 river 决策 336 vs 358 | — | 336 / 358 | 一致 |
| results.tex:98 river token 比 1.1–2.5 | — | 1.12–2.51 | 一致 |
| appendix.tex:61 1e-6 下 supplement Direct 97→75，WebPPL 106 不变 | — | 97→75，106 | 一致 |
| appendix.tex:263 语义探针 326/327、102/106，五个例外 | — | 标志计数 326/327、102/106、1 + 4 | 计数一致；例外的成因是对源码的陈述，源码不在仓库 |
| appendix.tex:257–258 策略概率与 call EV 公式 | — | 与 `benchmark.py:19–27,123–136` 相同 | 一致 |

参考答案：子审计自写 7 张牌评估器和精确分数 oracle，重算 252 手的牌型与摊牌结果、68 题（含 pilot）的后验、call EV 和最优动作，与 `answers.jsonl` 全部精确相等；再用自算参考对 944 个有效预测全量重判，0 处不一致（E-H04）。本审查另用 `cases.csv` 的预测列和目标列重算 TVD，与 `correct` 列 0 处不一致（E-X06）。

#### 4.5.3 证据断点

报告结论 → 本机脚本 → `cases.csv` / `attempts.csv`（已推送，脱敏后的评分表）→ **断点** → `poker/runs/full-v3`、`poker/runs/styles-v1`（原始回复、提取的程序、journal、反馈诊断、语义探针诊断、花费账本、时间戳；被 `poker/.gitignore` 的 `runs/` 忽略，团队文档明确不发布）。另有：

- P01（48 trial）和 S00（64 trial）两块 pilot 板的结果未导出；v1、v2 协议在 P01 上的试跑只在文档里描述。
- `Datasets/PokerBench/*.csv` 被根 `.gitignore` 忽略，“牌面取自 PokerBench 测试集”只有 `source_row` 行号和文档里的文件 SHA-256 作证，无法核对。
- 参考程序 `reference.wppl` 与 Python oracle 的一致性只有文字声明，没有日志。

#### 4.5.4 需要修正或补充披露的表述

1. **DeepSeek river 的归因（results.tex:16）**。原文说 DeepSeek 掉分是“because many of its programs never run”，并举 river 45→26。该单元 19 个失败里 **13 个是跑通但分布错，只有 6 个始终没跑起来**（`cases.csv`：`pass` 26、`wrong_distribution` 13、`runtime` 6；E-X06）。two-street 上才是以跑不起来为主（8 对 2）。
2. **two-street +14.1pp**。数字正确且已标注 exploratory，但还应说明：净 +9 题 = GPT +13、GLM +6、**DeepSeek −10**；首次尝试口径下 WebPPL 34 < Direct 36，优势来自修复；TVD 容差放到 0.02 时差距缩到 +4 题，0.05 时反转为 −3（E-H06）；同一组的 call/fold 决策 Direct 更高（52/64 对 47/64）；独立单位只有 8 块按参考答案差异挑出的板。
3. **Hold'em 协议与正文描述的差异未列入 `tab:protocol`**：（a）修复反馈是白名单脱敏后的诊断（`plan.py:104–134`、`v3.py:100–110`），不是 protocol.tex:17 所写的原始报错；（b）Direct 要求三个概率各写至少 8 位小数（`v3.py:27–29`）；（c）WebPPL 一侧由 harness 直接注入 `hands` 数组，模型不用抄表（`v3.py:38–40, 88–97`）。它们不影响 Hold'em 内部的配对比较，但影响跨任务比较修复成功率，也使“Both methods receive the same problem text”在 Hold'em 上只对题面成立。
4. **规则文字与标签不一致**。规则写“trips or better”，表格和 `hands` 里的 category 是 `trips`、`straight`、`flush`、`full house` 等。按字面查表的程序会静默算错：supplement 的 7 个静默错误中有 5 个与“未识别标签落空”的假设数值吻合到 1e-7（E-H07）。报告把其中 Claude 的 2 个归为“omitted a case”，但没有提示题面自身的歧义。
5. **pilot 板数量**。appendix.tex:260 写“One further board”，实际是 P01 和 S00 两块（`plan.py:69`）。
6. **成本**。checklist.tex:117 只给了 Textbook 和 Dice 的花费，没有 Hold'em；公开数据只有 token 数（评测部分合计 2,884,916）。

### 4.6 最可信的一组结果及其适用边界

按证据链的完整程度排序：

1. **Textbook E1，四个家族，思考关 / 开**（`T/*`，2,896 对）。唯一能从原始回复一路核到论文数字的部分；判分经三种实现交叉验证；题库冻结前后有指纹；更正前的判定可以逐条还原。适用边界：结论是“在 16k / 64k 输出上限、WebPPL 最多两次修复、Direct 单次生成的条件下”的结论；思考开的优势依赖 12-05 的判分更正（或等价地，依赖去掉那 16 题）；程序输出本身没有被重新执行验证。
2. **Liar's Dice 72 题**（`D/*`，576 对）。从预测值到论文数字全部可复算，参考答案经独立穷举验证，结果文件入库后未被改写。适用边界：回复到预测值这一段不可核；每条件一次采样；后 48 题的题族是看过前 24 题结果后设计的。
3. **Hold'em river**（`H-river/*`，360 对）。同上，可复算，参考答案和牌型经独立评估器验证。适用边界：思考开时 Direct 已到天花板，只能说明“这类小计算题上形式化没有收益”，不能区分方法。
4. **Hold'em two-street**（`H-2s/*`，128 对）。数字可复算，但只有 8 块事后挑选的板，结论对容差和模型构成敏感，只宜作为探索性观察。

没有一组结果的 WebPPL 程序输出被本审查重新执行过；也没有一组结果有两次以上独立运行（Textbook 的 T3/T4 除外）。

## 5. 问题诊断与缺失材料

### 5.1 问题表

来源标注：【团队已报告】= 分支文档或论文已写明；【审查新发现】= 本审查发现；【部分披露】= 分支文档有、论文没有或不充分。诊断状态分四档：根因已验证、有证据支持但未确定、存在多种解释、现有证据无法判断。

| I-ID | 现象与证据 | 受影响运行和结论 | 已知事实 | 候选原因及支持 / 反证 | 诊断状态 | 缺失材料 | 最小区分性验证与通过标准 |
|---|---|---|---|---|---|---|---|
| I-01 | 【审查新发现】论文的汇总、制表、作图脚本和合并数据不在任何远端分支。`appendix.tex:76,164` 注释写“generated by scripts/make_tables.py”，6 个分支 `git grep make_tables` 只命中这条注释；`checklist.tex:72` 却写“The repository contains … the scripts that produce every figure and table”；`introduction.tex:35` 写“We release … analysis code”（E-M06） | 全部论文数字的可复现性；NeurIPS checklist 第 5 项的回答 | 脚本和数据在本机 `Final_Project\paper\`，可完整重建论文表格（E-M03、E-M04）。`main` 没有合并任何实验分支 | 忘记推送（支持：`paper/README.md` 有完整的重建说明）；有意不推送（无证据） | 根因已验证（文件确实未推送）；动机无法判断 | 无，需要的只是推送 | 把 `paper/scripts`、`paper/data`、`paper/README.md` 推到 `main`；任何人按 README 从三个钉住的提交重建，`tables/*.tex` 逐字节相同 |
| I-02 | 【部分披露】标题结论用“WebPPL 最多 3 次生成”对“Direct 1 次生成”。按首次尝试算，思考开 16 个单元里 0 个显著有利于 WebPPL、6 个显著有利于 Direct，均值 −9.4pp；思考关为 5 / 4，均值 +1.7pp（4.2 节，E-X01） | 摘要“WebPPL raises pooled accuracy from 51.5% to 71.2%”；引言第 1 条；Figure 3；“思考开时 4 个区间有利于 WebPPL” | 论文在主表给了 First 列，在 results.tex:21 写了“Repair matters”，在局限里写了“up to two repairs”；团队文献笔记自己记了“repair must be compared at an equal sampling/token budget” | 设计选择而非错误。差异可能来自（a）执行反馈确实有用，（b）单纯多两次抽样。两者无法用现有数据区分：Direct 没有重试对照 | 存在多种解释 | Direct 的重试或自一致对照 | 给 Direct 同样最多 3 次机会（无反馈重问），或等 token 预算的自一致投票；先在 T4 和 Dice 组合题族上做。若 Direct 重试后与 WebPPL 最终的差仍显著，则可归因于执行反馈 |
| I-03 | 【部分披露】思考开时 Textbook 的优势几乎全部来自 Direct 在 64,000 token 上限内没有给出数值的 trial（197 个）。只看 Direct 给出了数值的 trial，Δ 为 +0.6 / +1.5 / −2.6 / −3.7（4.3.4 节，E-X02） | results.tex:19 “reliable advantage only on the textbook set”；引言第 2 条“gain tracks computational load”；Figure 4a | Direct 思考开的 236 个失败里只有 39 个是给了错数；Hold'em 没有触顶，对应地没有优势 | （a）题目计算量超过模型在上限内能完成的推理（论文的解释）；（b）上限设得偏低、提高上限差距就消失。Dice 上 GLM 的 15 次触顶输出恰为 64,000 支持“预算是约束”，但不能区分 a 和 b | 有证据支持但未确定 | 更高上限下的 Direct 结果 | 对 197 + 17（Dice）个无数值的 Direct trial 用更高上限（或不设上限、记录用量）补跑。若补跑后这些 trial 的正确率接近其余 trial 的 95%–99%，则优势是上限造成的；若仍然大面积失败或错误，则支持论文的解释 |
| I-04 | 【部分披露】Textbook 16 题的参考答案在看到 E1 结果后改名并重判，223 条主 trial 由错变对；思考开四个单元的 Δ 由 −4.4 / −0.8 / +0.6 / +6.6（区间都含 0）变为 +5.8 到 +14.6（都不含 0）（4.3.3 节，E-T04） | 思考开时 Textbook 的全部正向结论；引言“4 of 16 intervals favor WebPPL” | 分支文档 `EXPERIMENTS.md` 第 9、10 节完整记录；论文只有 appendix.tex:230 一句话 | 判分器缺陷的修复（支持：`return_spec` 要求的就是新名字；题面、答案、概率未变；去掉这 16 题结论同向）。不是为结果而改题（无反证） | 根因已验证 | 更正前备份目录 `e1_before_fix_1205/`（被忽略；可由 `regraded_1205` 字段还原，不妨碍核对） | 在论文中给出更正前、更正后、去掉 16 题三列。通过标准：三列都在文中，读者能看到结论对更正的依赖 |
| I-05 | 【审查新发现】“Tiers and problems were frozen before any tested model saw them”（benchmark.tex:21，appendix.tex:230）字面不成立（E-T05、E-T13） | 题库无偏性的表述 | （a）六个被测模型就是题面写手和检查者，冻结前读过事实表和题面（论文在 appendix.tex:226 另行披露了这一点）；（b）12-04 用全部 12 个设置试跑过 S11 和 S60-2，结果被 `.gitignore` 排除；（c）10 月 pilot 用过 `claude-sonnet-5-5`、`deepseek-flash` 同样的模型 ID，T3/T4 阈值 300 锚定在 pilot 中 Direct 0/6 的题上 | 措辞过强。较弱的说法“在被测模型被评测于这些题之前冻结（2 题试跑除外）”与文件内时间戳相符：最后一次出题调用 12-04 23:05:46，E1 首次调用 12-05 00:10:03 | 根因已验证（措辞问题）；“冻结早于 E1”有证据支持但 Git 只有 12-05 的单次提交，不能独立证明 | `results/trial-1204/`、10 月 pilot 结果、冻结时刻的仓库状态 | 改写为较弱的说法并注明 2 题试跑；若要更强的证据，提供 12-04 当时的文件备份或带时间戳的归档 |
| I-06 | 【审查新发现】“107 of 576 programs run and are wrong … 72 of the 107”（results.tex:72–73）应为 106 | Dice 静默错误计数 | DeepSeek 思考关 Q66 在 τ 容差内算正确，同时 `status=wrong_distribution` 被数进 107（E-X05） | `paper_numbers.py:102` 按 `status` 计数，准确率按 `correct` 计数，两个口径在 1 条记录上分叉 | 根因已验证 | 无 | 改为 106，或改用 `correct==0 且已运行` 的口径 |
| I-07 | 【审查新发现】“exact rational arithmetic”“hand-written”“independent”（benchmark.tex:6，appendix.tex:234）不准确；LLM 参与范围披露不全（checklist.tex:219） | 参考答案可信度的表述；checklist 第 16 项 | 48/154 题的 Python 解是浮点（含 exp、ln）；参考程序由 Claude 或脚本生成；两份解同一作者同一事实表，团队记录过共同失效（S25、S29，`CONSTRUCTION_PLAN.md:484,494`）；事实表、两份程序、选种资格审核都由 Claude 完成，原定的盲解加人工裁决已取消（`CONSTRUCTION_PLAN.md:25`） | 写作时沿用了计划中的说法 | 根因已验证 | 无 | 改措辞；并说明“一致性 165/165、按题面独立抽查 9/9” |
| I-08 | 【部分披露】Dice 的 nested、sensor、dual 三族（36 题）在看过前 24 题结果后设计（`EXPERIMENTS.md`：“The first 24 questions informed the design of the remaining 48”；`ea22a2a:…/extension48/README.md:9`）。论文未说明（E-D08） | results.tex:41–42“10 of 168 against 100”；引言第 2 条 | 具体题目按固定种子抽取、只按 oracle 值筛选，不看模型输出 | 结果驱动的题族选择会放大已观察到的效应；也可能只是合理的迭代设计 | 根因已验证（确为事后设计）；对效应量的影响无法判断 | 无 | 在论文里像对 two-street 那样注明；并分别报告前 24 题与后 48 题（Sonnet 的 `cohort` 列已支持） |
| I-09 | 【审查新发现】“11 of Claude's 13 silently wrong programs weighted the bid by the observer's count”是对源码的陈述，源码不在仓库；11 例是 6 道同模板题 × 2 个设置（4.4.4 节，E-X07） | results.tex:76–77；discussion.tex:14；appendix `app:misattribution` | 11 个预测值等于同局面随机策略题的答案；`failures.csv` 记录“改一处后恢复”；另 2 道措辞不同的 private-hand 题全对；其他三个模型无此模式 | （a）模型把 K 算在了 observer 的骰子上（团队的解释）；（b）题面模板没有明说“opponent 就是 bidder”，模型按另一种读法建模；（c）其他使似然为常数的写法。三者都会给出同一个数值 | 有证据支持但未确定 | Sonnet 5.5 的 144 个程序源码（`runs/textbook/…`） | 取回 13 个错误程序的源码，人工读 `observe` 语句里的计数对象。通过标准：能逐个指出代码行 |
| I-10 | 【审查新发现】results.tex:16 把 DeepSeek river 45→26 归因于“programs never run”，实际 19 个失败里 13 个是运行但错（E-X06） | 一句归因 | `cases.csv` 该单元 `wrong_distribution` 13、`runtime` 6 | 写作时把 Textbook 的模式套到了 river | 根因已验证 | 无 | 改写为“静默错误为主” |
| I-11 | 【部分披露】two-street 的 +14.1pp 脆弱：净 +9 题 = GPT +13、GLM +6、DeepSeek −10；首次口径下 WebPPL 更低；TVD 容差 0.05 时反转；决策正确数 Direct 更高；8 块事后挑选的板（4.5.4 节，E-H06） | results.tex:48 | 论文已标 exploratory | 小样本加选择性设计 | 根因已验证 | 无 | 只作为探索性观察陈述，补上 DeepSeek 的反向和决策结果 |
| I-12 | 【审查新发现】Hold'em 的协议差异未列入 `tab:protocol`：反馈是脱敏诊断、Direct 要求 8 位小数、WebPPL 注入 `hands`；规则文字“trips or better”与标签不一致（E-H09、E-H07） | 跨任务的修复成功率比较；“Both methods receive the same problem text” | 见 4.5.4 | — | 根因已验证 | 反馈诊断文本（在 `runs/`） | 在附录协议表补三行；说明标签歧义可能导致的静默错误 |
| I-13 | 【团队已报告】Dice、Hold'em 的原始回复、生成的程序、调用记录不在仓库（`runs/` 被忽略，文档明确不发布） | 这两个任务“回复 → 预测值”一段；退化程序和语义探针例外的成因；token、stop 原因、时间戳 | Textbook 的原始回复在分支上 | 有意不发布 | 根因已验证 | `liars-dice/runs/`、`poker/runs/full-v3`、`poker/runs/styles-v1` | 取回后用入库的抽取与判分代码重放，预测值与公开表逐条相同 |
| I-14 | 【审查新发现】原始 Proposal 文件缺失（`PLAN.md:5` 引用的三份文件不在任何分支和本机） | 第 3 节的分母 | README 是唯一可得文本 | — | 现有证据无法判断 | `final_proposal.md`、`proposal_draft.md`、方案报告 PDF | 取回后重做 3.3 |
| I-15 | 【审查新发现】`deepseek-flash` 是别名，Textbook（12-05）与两个游戏（约 12-19 至 12-20）可能不是同一修订：`PLAN.md:158`“V4.1 Flash 1017”，`poker/PROVIDERS.md:13`“currently serves V4.1-Flash-1214 … An earlier run with the same alias can be a different revision” | DeepSeek 的跨任务陈述（如“DeepSeek loses accuracy on every set except Liar's Dice”） | 三个任务的记录里模型名都来自配置；`PROVIDERS.md` 自述“No live endpoint was tested for this note” | 修订相同或不同都与现有证据相容 | 现有证据无法判断 | 调用记录中服务端返回的模型名 | 查 `runs/` 里的 `returned_model`。相同则关闭；不同则在论文注明，或在同一修订上重跑一侧 |
| I-16 | 【团队已报告】多数条件每题只采样一次，区间只反映题目间差异 | 全部单次采样单元的显著性 | T3、T4 三次采样里 5%–40% 的题结果不一致（4.3.5 节） | — | 根因已验证 | 重复运行 | Dice、Hold'em 每题至少再采 2 次，报告题内方差 |
| I-17 | 【审查新发现】合并准确率（51.5% → 71.2% 等）是 trial 加权：Textbook 占 73%，T3/T4 三倍加权，且混合了不同判据 | 摘要第 6 句；results.tex:15, 21 | 四个评测集等权时思考关为 57.4 → 71.3（Direct 高 6 个点） | — | 根因已验证 | 无 | 改为分任务报告，或注明“按 trial 合计” |
| I-18 | 【审查新发现】若干小出入：“196”应为 197；“295 of 724 direct trials”分母应为 362；Qwen 有效 143 条；pilot 板是 2 块不是 1 块；G&S 695 不是约 715；52 个难题种子只有 36 对跨线；19 题答案是期望值不是概率；提示词并非逐字（速查表少一处括注）；Runs 列 2 个单元差 1；token 比含输入 token 未说明；JS 回调计数对正则定义敏感；Dice 三个脚本的请求超时与附录不符；Hold'em 花费未报告；“not raw model responses”与 Textbook 分支含原始回复不符 | 各自所在的句子 | 逐条见第 4 节 | 写作疏漏 | 根因已验证 | 无 | 逐条改正 |
| I-19 | 【审查新发现】Enhanced 提示词消融（Sonnet，24 题，持平）做过、已删除、未报告（E-D09） | discussion.tex:11“a primer that warns against JavaScript array methods might prevent many” | 只在没有运行失败的模型上做过 | 觉得无信息量而删除（推断） | 有证据支持但未确定 | 无（可从 `ea22a2a` 取回） | 在附录提一句并说明其局限；或在 DeepSeek、GLM 上做这项消融 |
| I-20 | 【团队已报告的风险】probmods、agentmodels、problang 无许可证声明；论文写“we will ask the authors before any public release of the problem texts”（appendix.tex:352），而含教材摘录的题库已在公开仓库的 `Yibo-task1-textbook` 分支上 | 许可证合规表述 | 仓库 `private=false` | — | 是否已征得同意：现有证据无法判断 | 与作者的往来记录 | 确认授权，或把分支设为私有，或改写该句 |
| I-21 | 【团队已报告】展示稿未完成：`presentation/README.md` 记 5 张内容页为空，结论页为空（截至 `26837bb`，12-20 18:32）；“nothing to memorize”强于论文的“reduce but do not eliminate contamination” | 课堂展示 | — | — | 根因已验证 | 无 | 补齐并统一措辞 |
| I-22 | 【审查新发现】README 与现状不符：仍写麻将、Python control、近似推理对比、六个家族 | 读者对项目范围的理解 | README 自 12-03 未改 | — | 根因已验证 | 无 | 更新 README |
| I-23 | 【审查新发现】`S02`（T4）上 4 个家族的程序聚集在 0.628，参考答案 0.678 只被 GPT 复现（E-T11） | 每个单元 3 条 trial | 同种子的 `S02-2` 上参考答案被三家程序复现 | 题面歧义，或多数模型犯同一个建模错误 | 存在多种解释 | 无（题面和参考程序在仓库） | 人工对照题面与参考程序；若有歧义，报告去掉该题后的结果 |
| I-24 | 【团队已报告】Qwen 思考开走的是条款限制批量调用的 Token Plan（`PLAN.md:186`：“Yibo 知道这一点”）；11-23 至 11-28 部分出题调用走 Gemini 免费层 | 合规与数据处置 | 已记录 | — | 根因已验证 | 无 | 在论文的伦理或致谢部分如实说明，或删去相关结果 |

没有发现的问题也应记下：没有发现伪造或硬编码的分数、mock 结果混入、手工改分、结果文件入库后被改写、漏算失败、重复计数、答案或参考程序泄漏进提示词、提交的凭据（三个实验分支全树与历史扫描 0 命中）。

### 5.2 缺失产物

检索范围：6 个远端分支的文件树与全部历史、本机项目目录、本机 `Final_Project\` 目录、GitHub 的 Issues / PR / Release / Actions（均为 0）。没有检索队友的电脑和云端，这部分一律标为未知。

| 材料 | 分类 | 证据 | 数量与对应运行 | 可恢复性 |
|---|---|---|---|---|
| 论文汇总 / 制表 / 作图脚本（`build_data.py` 等 8 个）与合并数据（8 个 CSV / JSON） | **本地独有，已核对远端范围** | 本机 `Final_Project\paper\`；6 个分支无 | 全部论文表格与图 | 只需推送 |
| `liars-dice/runs/**`（回复缓存、逐题 JSON、程序源码） | 被忽略；队友本地，**未知是否仍在** | `liars-dice/.gitignore` `runs/`；README：“Raw responses … stay outside Git” | Dice 全部 1,152 个 trial、1,281 次调用 | 只需取回文件 |
| `poker/runs/full-v3`、`styles-v1`（请求清单、回复、程序、journal、诊断、花费） | 被忽略；队友本地，未知 | `poker/.gitignore` `runs/`；`INTEGRATION.md:54` | Hold'em 976 个 trial、1,122 次调用 | 只需取回文件 |
| `poker/runs/full-v1`、`full-v2`；P01、S00 的 v3 pilot 结果 | 被忽略；未知 | `PROTOCOL_V3.md:20`；`plan.py:69` | 48 + 64 个 pilot trial，另有 v1 / v2 的 16 + 73 次调用 | 取回文件 |
| 48 题 Dice pilot（Haiku 4.5、Sonnet 4.6、DeepSeek V3.2）、`ablation24`、`glm_pilot`、`glm_on_t14`、`terra_pilot`、`RUN_HISTORY.md` 等 | **仅历史存在** | `44115c7` 删除；`git show ea22a2a:liars-dice/…` 可取回 | 论文 `tab:pilot` 的来源 | 无需取回，写明提交即可 |
| Textbook `results/e1_before_fix_1205/`、`trial-1204/`、10 月 pilot 结果、`*.log`、`check/*/superseded_*` | 被忽略；队友本地，未知 | `task1-textbook/.gitignore:5–16`（注“Not shared”） | 更正前 369 个文件；试跑 48 个作答；运行日志 | 更正前判定可由 `regraded_1205` 还原，不必取回；试跑和日志需取回才能核实“冻结先于评测”和重跑覆盖 |
| `proposal/final_proposal.md`、`proposal_draft.md`、`WebPPL期末项目方案报告.pdf` | **已引用但未找到** | `PLAN.md:5`；`feasibility_report.md:101` | Proposal 原件 | 取回文件 |
| `Datasets/PokerBench/*.csv` | 外部存放，被根 `.gitignore` 忽略 | `poker/README.md:113` 记了文件 SHA-256 | Hold'em 牌面来源 | 公开数据集，可按哈希重新下载核对 |
| Dice `make dataset-check`（WebPPL 1e-9 一致性）的输出；Hold'em 参考程序一致性日志 | 已引用但未找到（可能从未保存） | 只有代码和文字声明 | 两个“WebPPL 独立确认”的声明 | 需重算：装好 WebPPL 后跑一次即可 |
| 调用时间戳、服务端返回的模型名（Dice、Hold'em） | 访问受限（在 `runs/` 内） | 公开表无此列 | 运行日期、DeepSeek 修订 | 取回 `runs/` 后可得 |
| 整局对战（“ongoing work”）的任何代码或结果 | 已引用但未找到 | `discussion.tex:35`；展示讲稿 | — | 未知是否存在 |
| 近似推理对比、Python control | **已证实未生成** | 全分支无实现；论文与协议文件明确说没有 | P-14、P-18 | 需要设计和运行 |
| E2 扫描、E4 污染检查的运行结果 | 已证实未生成（题目已构建） | 结果目录只有 `e1/`；文档写“have not started” | 11 + 44 题 | 需要运行 |

说明：当前 clone 缺文件不能推出队友没跑过或没保存；`runs/` 类材料是否仍在队友电脑上未知。本地分支与远端完全同步，不存在“本地领先未推送”的结果。

### 5.3 向队友索取的材料清单

| 向谁 | 要什么 | 用来回答什么 |
|---|---|---|
| Huazhu（`main` 的提交者，本机） | 把 `Final_Project\paper\{scripts,data,README.md}` 推到 `main` | I-01 |
| Xingyu（Liar's Dice） | `liars-dice/runs/textbook/` 下 Sonnet 5.5 的 144 个程序（至少 13 个错误程序）；全部模型的回复缓存；每次调用的时间和返回模型名；`make dataset-check` 的输出 | I-09、I-13、I-15；GPT、GLM 退化程序的成因 |
| Fengyu（Hold'em） | `poker/runs/full-v3`、`styles-v1` 的 `calls.jsonl`、`responses.jsonl`、`diagnostics-evaluation*.jsonl`、`spending.jsonl`；P01、S00 的 pilot 结果 | I-12、I-13、I-15；4 个 Direct invalid 的原因；5 个语义探针例外的成因；Hold'em 花费 |
| Yibo（Textbook） | `proposal/` 目录三份文件；`results/trial-1204/`；`results/e1*.log`；对 `S02` 题面的人工复查意见 | I-05、I-14、I-23 |
| 全组 | P-14、P-18 是放弃还是补做；unlicensed 题源是否已联系作者；课程评分标准 | 3.7 节未决项、I-20 |

## 6. 跨分支可比性

### 6.1 Proposal 要比较什么

README 的比较对象是**同一模型的两种作答方式**（Direct 对 WebPPL 加报错反馈），刻意改变的自变量是方法、思考开关、模型家族和题目难度；理应保持一致的是题面信息、判分标准和预算。三个分支不是三种方法，而是这同一比较在三个任务族上的实例。所以：

- **合适的分析单位是“任务内的配对差”**（同一题、同一模型、同一思考设置下 WebPPL 减 Direct）。
- 跨任务可以比较配对差的**方向和模式**，不适合比较绝对准确率，更不适合给模型跨任务排名。报告 discussion.tex:22 也是这样写的。
- 比较的是**完整工作流**（WebPPL 一侧带语言速查表、精确推理引擎和最多两次修复），不能把差异归因到“概率编程语言”这一单一组件。报告 discussion.tex:17 已承认。

### 6.2 条件矩阵（实际生效值）

A = Textbook（`T/*`，`Yibo-task1-textbook`），B = Liar's Dice（`D/*`），C = Hold'em（`H-river/*`、`H-2s/*`）。

| 比较维度 | A Textbook | B Liar's Dice | C Hold'em | 预期差异或混杂因素 | 对结论的影响与证据 |
|---|---|---|---|---|---|
| 题目来源 | 6 个公开来源的 77 个种子，换数字和故事 | 固定种子生成，按 oracle 值筛选 | PokerBench 测试集的牌面 + 合成的底池、下注、范围、策略 | 任务本身不同（预期差异） | 不可合并为一个难度量表 |
| 题量与独立单位 | 154 题 / 362 trial / 77 种子 | 72 题 / 34 个 position | 45 题 / 15 板；16 题 / 8 板 | 精度差一个量级 | Hold'em 的区间很宽，8 个板时端点不稳定（E-X01） |
| 每题采样 | T1、T2 各 1 次；T3、T4 各 3 次 | 1 次 | 1 次 | Textbook 的难题被加权 3 倍 | 合并准确率时 Textbook 的 T3/T4 占 1,248/1,980 = 63%（I-17） |
| 题目是否事前冻结 | 评测前冻结（文件内时间戳支持，Git 不能独立证明）；2 题试跑过 | 后 48 题在看过前 24 题结果后设计 | river 集 12-17 入库后未变；two-street 在看到 river 的天花板后设计 | 事后设计的题族会放大已观察到的效应 | Dice 组合题族和 two-street 的效应量应视为探索性（I-08、I-11） |
| 模型 ID | `claude-sonnet-5-5`、`gpt-6.1-terra`、`deepseek-flash`、`glm-5.2` | 同 | 同 | — | ID 相同 |
| 调用日期 | 2026-12-05 00:10–17:41（JSON 内 `called_at`） | **未知**，≤ 12-19 / 12-20（提交时间上界） | **未知**，约 12-19 至 12-20 | API 快照可能更新 | `deepseek-flash` 是别名：`PLAN.md:158` 写“V4.1 Flash 1017”，`poker/PROVIDERS.md:13`（12-19）写“currently serves V4.1-Flash-1214”。Textbook 与两个游戏的 DeepSeek 可能不是同一修订（I-15）。任务内配对不受影响 |
| 接入路由 | Anthropic、OpenAI、DeepSeek、智谱原生接口（`pilot/models.json`） | 脚本默认 Anthropic CLI、`api.openai.com`、DeepSeek、智谱；`models.json` 另列 Bedrock 备选 | `protocol.json` 全部 `native` | — | 配置一致；实际路由只有未入库的记录能证明 |
| 思考开关 | 各家原生开关；Claude off = `between_tools` + medium，on = adaptive | 同 | 同 | 各家“off/on”语义不同 | Claude 的 on 有相当比例调用思考 token 为 0（Dice WebPPL 34/72，two-street WebPPL 16/16） |
| temperature | 不发送 | 不发送 | 不发送 | — | 一致 |
| 输出上限 / 请求超时 | 16,000 / 64,000；600 s / 1,800 s | 16,000 / 64,000；Claude 600/1,800，Terra、GLM 固定 1,800，DeepSeek 封顶 600 | 16,000 / 64,000；600 / 1,800 | Dice 三个脚本的超时与附录所写不同 | 数据中没有超时痕迹，影响很可能为零（I-18） |
| 触顶情况 | Direct 思考开 167 次截断（DeepSeek 58、GLM 89、Claude 20） | GLM Direct 关 8 次、开 15 次 | **0 次** | 上限对三个任务的约束强度不同 | “思考开时 WebPPL 占优”在 Textbook 上主要由触顶驱动（I-03）；Hold'em 无触顶，对应地无优势 |
| Direct 提示词 | 自由推理 + `FINAL ANSWER: <number>`，至少 4 位有效数字 | 同一模板 | 自由推理 + JSON 三元组，**每个概率至少 8 位小数** | Hold'em 的输出要求更严 | 与 TVD ≤ 0.001 的判据配套，不影响任务内配对 |
| WebPPL 提示词 | 题面 + 每题不同的 `return_spec` + 速查表 | 题面 + 固定 `return_spec`（Boolean）+ 同一速查表 | 题面 + 返回字符串 + 同一速查表；**harness 注入 `hands` 数组** | Hold'em 一侧模型不用抄表 | “两种方法拿到相同题面”成立；但 WebPPL 额外得到 `return_spec`、速查表（三者皆然）和预填数据（仅 Hold'em） |
| 修复次数 | 最多 2 次 | 最多 2 次 | 最多 2 次 | — | 一致 |
| 修复触发条件 | 运行失败、超时；**返回类型错误不修**（6/2,896 次） | 运行失败、超时、返回类型错误（数据中 0 次触发） | 运行失败、超时、缺输出、非法输出 | 规则不同 | 影响极小，附录 `tab:protocol` 已列 |
| 反馈内容 | 原始报错文本 | 原始报错文本 | **白名单脱敏诊断**，匹配不到时给通用句 | Hold'em 的反馈信息量更少 | 不能跨任务比较修复成功率；附录未披露（I-12） |
| 程序执行环境 | 本地进程，60 s | 本地进程，60 s | Docker，无网络，60 s | — | 不影响判分 |
| 成功判据 | 关键数值 `|err| ≤ max(0.0005, 0.02·p)`；19 题的关键答案是期望值 | 同一公式 | 三元分布 TVD ≤ 0.001 且和为 1（1e-6） | Hold'em 判据比 2% 相对容差严得多 | 绝对准确率不可跨任务比较。把 Hold'em 换成逐分量 2% 口径：river 不变，two-street Direct 97 → 100（`textbook_pass` 列）。把 Dice 换成 1e-6：Direct 由 90 / 259 降到 7 / 145，WebPPL 基本不变（E-X05） |
| 失败计分 | 无答案、截断、程序始终未运行都计错 | 同 | 同 | — | 一致；分母都是全部 trial |
| first / final 定义 | 第一次生成对最后一次 | 同 | 同 | — | 一致 |
| 决策指标 | 无 | 后验 ≥ 0.5 接受 | 底池赔率下 call / fold | — | 只在游戏任务内使用 |
| 统计方法 | 按种子聚类 bootstrap，`paper/scripts/build_data.py`（未推送），取 `stats[250]`、`stats[9749]` | 按 position，`compare72.py`，比率估计，`diffs[250]`、`diffs[9749]` | 按 board，`summarize.py`，同上 | 三套实现 | 本审查用统一实现重算 32 个单元，区间差异都在蒙特卡洛误差和离散步长之内（E-X01） |
| token 口径 | 输入 + 输出（含思考），含全部修复调用 | 同 | 同 | 各家分词器不同 | 只能在同一模型内比较 WebPPL / Direct 比值 |
| 原始记录可得性 | 回复全文、程序、逐次判分都在分支上 | 只有评分表 | 只有脱敏评分表 | 可验证深度不同 | Textbook 可从回复重判；另两个只能从预测值重判（I-13） |

### 6.3 逐对与三方判定

| 任务与指标 | A–B | A–C | B–C | 三方 | 可以回答什么 | 不能推出什么 |
|---|---|---|---|---|---|---|
| 任务内配对差（WebPPL 最终 − Direct）的**符号与显著性** | 限定条件下可比 | 限定条件下可比 | 限定条件下可比 | 限定条件下可比 | “思考关时多数单元 WebPPL 更准，思考开时差距缩小”这一模式是否在三个任务上都出现 | 差距大小的跨任务比较；Hold'em 的天花板和不同容差使幅度不可比 |
| 首次尝试配对差（WebPPL 首次 − Direct） | 限定条件下可比 | 限定条件下可比 | 限定条件下可比 | 限定条件下可比 | 一次生成对一次生成时谁更准 | 同上 |
| 绝对准确率 | 不可比较 | 不可比较 | 不可比较 | 不可比较 | — | 任务难度排序、模型跨任务排名。判据（2% 相对 vs TVD 0.001）、题目筛选方式、采样权重都不同 |
| 合并准确率（51.5% → 71.2% 等） | 不可比较 | 不可比较 | 不可比较 | 不可比较 | 只是 1,980 个 trial 的记账合计 | 不代表“平均而言”的效应：Textbook 占 73%，T3/T4 三倍加权。按四个评测集等权，思考关为 57.4 → 59.0 → 71.3，思考开为 92.2 → 82.8 → 94.6（E-X01） |
| 程序首次可运行率 | 可直接比较 | 限定条件下可比 | 限定条件下可比 | 限定条件下可比 | 同一速查表下各模型写出可运行程序的比例 | Hold'em 注入了数据且返回类型更简单，可运行率的差异混有任务形式 |
| 修复成功率 | 可直接比较 | 不可比较 | 不可比较 | 不可比较 | A、B 的反馈模板相同 | C 的反馈内容不同 |
| WebPPL / Direct token 比 | 限定条件下可比 | 限定条件下可比 | 限定条件下可比 | 限定条件下可比 | 同一模型内的相对成本 | 跨模型的 token 绝对值；Hold'em 的 Direct 很短，比值的含义不同 |
| 决策正确率 | — | — | 不可比较 | — | 各自任务内 Direct 对 WebPPL | 两个游戏的决策规则与基准率不同 |
| 静默错误占比 | 限定条件下可比 | 限定条件下可比 | 限定条件下可比 | 限定条件下可比 | 失败类型的构成 | Textbook 以整分布状态分类，Dice 的 `status` 与计分口径有 1 例分叉 |
| DeepSeek 的任何跨任务比较 | 证据不足 | 证据不足 | 限定条件下可比 | 证据不足 | — | 别名可能指向不同修订，需要调用记录里的返回模型名 |

样本集合：三个任务的题目集合互不相交，不存在共同样本；任务内 Direct 与 WebPPL 的样本集合完全相同（Textbook 每个设置 362 对，Dice 72 对，Hold'em 45 / 16 对），没有因失败被剔除的样本，所以配对差不存在样本选择偏差。

### 6.4 可以合并展示和必须分开展示的结果

- **可以放在同一张图里**：四个评测集各自的配对差森林图（即现在的 Figure 3），前提是每个面板独立标注题量和判据，并且不画跨面板的合计。
- **必须分开**：绝对准确率表；river 与 two-street（后者是事后设计，Hold'em 分支自己的文档也写了“avoid pooling the scores”）；Dice 的前 24 题与后 48 题（Dice 分支文档写了“Report the old and new groups separately alongside any pooled score”，论文没有这样做）。
- **应降级为记账口径**：摘要和 4.1 节的合并准确率。

### 6.5 补齐可比性的最低代价

| 目标 | 现有数据重聚合 | 统一评测器重评分 | 补跑缺失单元 | 完整重跑 |
|---|---|---|---|---|
| 统一报告首次尝试口径 | **足够**（三个任务都有 `first` 字段，本审查已算出） | — | — | — |
| 统一容差下的敏感性 | Dice、Hold'em **足够**（预测值在表里）；Textbook 需要从 JSON 取数值，本机可做 | — | — | — |
| 等权或分任务汇总 | **足够** | — | — | — |
| 排除触顶因素 | 现有数据只能做条件分析（本审查已做，有选择偏差） | — | 对思考开时 Direct 无数值的 trial 以更高上限补跑（Textbook 196 个、Dice 17 个） | — |
| 公平的重试预算 | — | — | 给 Direct 同样的最多 3 次机会，或在等 token 预算下做自一致投票；可先在 T4 与 Dice 组合题族上做 | — |
| 运行间方差 | Textbook T3/T4 已有 3 次采样可估计 | — | Dice、Hold'em 每题至少再采 2 次 | — |
| DeepSeek 修订一致性 | 取回调用记录中的返回模型名即可判断 | — | 若不一致，在同一修订上重跑其中一侧 | — |

最小补跑矩阵的验收条件：补跑单元与原单元使用同一提示词文件（记录哈希）、同一模型返回名、记录 `called_at`；补跑结果单独成表，不覆盖原结果。

## 7. 研究质量评估

分三个层面：设计能否回答问题、实现是否遵循设计、证据是否足以支持结论。先列做得好的部分，再按影响排序列出缺口。不给主观总分。

### 7.1 已经做好的部分

| 方面 | 事实 |
|---|---|
| 配对设计 | 同一模型、同一题、同一思考设置下比较两种方法；所有失败留在分母里；任务内没有样本被剔除 |
| 参考答案 | 三个任务的参考答案都能被独立重算：Dice 72/72、Hold'em 68/68 精确相等，Textbook 两份解 165/165 一致且抽查 9/9 |
| 不以模型表现筛题 | Textbook 的选种可确定性重放；检查者不解题；没有因模型答错而删题的记录。Dice、Hold'em 的选题只依赖 oracle |
| 负结果如实保留 | DeepSeek 思考关的反向结果、river 上 WebPPL 更差、决策正确率下降，都在正文里 |
| 记录纪律 | Textbook 保留了冻结前后的题库指纹和更正前的逐条判定；Dice 的结果文件入库后未被改写；Hold'em 的请求清单哈希可离线重建 |
| 聚类与不确定性 | 区间按种子 / position / board 聚类，没有把同一题的三次采样当独立样本；论文明确说区间只反映题目间差异 |
| 局限的自述 | 论文和分支文档写明了：比较的是工作流而非语言、没有 Python 对照、单次采样、two-street 是事后的、不跨任务排名 |
| 数字的一致性 | 本审查核对的一百多个论文数字里，计数级的出入只有 2 处各差 1（I-06、“196”） |

### 7.2 实质缺口（按对结论的影响排序）

| 序 | 缺口 | 层面 | 课程要求还是研究改进 | 威胁哪条结论 | 能否靠收窄结论解决 |
|---|---|---|---|---|---|
| 1 | **尝试预算不对称**（I-02）。WebPPL 最多 3 次生成加报错反馈，Direct 1 次且截断不重试 | 设计 | 研究改进；但直接关系到摘要的表述是否准确 | C-01、C-02、C-04 | 能。把结论表述为“带执行反馈的形式化工作流对单次直接作答”，并并列给出首次尝试口径 |
| 2 | **输出上限是未受控的中介变量**（I-03）。思考开时 Direct 的失败 83% 是没给出数值 | 设计 | 研究改进 | C-03、C-05、C-07 | 能。写成“在 64k 上限下”；要去掉这个条件需补跑 |
| 3 | **聚合代码未发布而 checklist 声称已发布**（I-01） | 证据 | 课程交付与研究诚信都涉及 | 全部数字的可复现性 | 不能靠措辞解决；需要推送 |
| 4 | **事后判分更正的披露不足**（I-04） | 证据 | 研究诚信 | C-03 | 能。给出更正前 / 后 / 去掉 16 题三列 |
| 5 | **事后设计的题族与补充集**（I-08、I-11）。Dice 后 48 题、two-street | 设计 | 研究改进 | C-06、C-09 | 能。标为探索性并分开报告 |
| 6 | **没有 Python 对照，也没有“无反馈重试”对照**（P-18）。无法区分三种来源：外部精确计算、概率编程语言本身、多次尝试 | 设计 | Proposal 承诺项 | “低资源语言”相关论断；C-01 的归因 | 部分能。论文已写“compare workflows, not languages”；但引言和讨论里“the language problem”“low-resource language”的因果口吻需要降级 |
| 7 | **单次采样**（I-16）。运行间方差未估计，T3/T4 的三次采样显示 5%–40% 的题结果不稳定 | 证据 | 研究改进 | 所有单次采样单元的显著性，尤其 Dice、Hold'em | 部分能。把这些单元的区间称为“题目间区间”，不称显著性检验 |
| 8 | **两个任务的回复和程序不可核**（I-13） | 证据 | 研究改进 | C-08、C-10 的机制陈述 | 能。把机制陈述降为“输出模式与……一致” |
| 9 | **“frozen before any tested model saw them”及参考答案的三处措辞**（I-05、I-07） | 证据 | 研究诚信 | 题库无偏与答案可信的表述 | 能。改措辞 |
| 10 | **多重比较与边界处理**。32 个单元区间、多个子组分析，没有校正；3 个下界恰为 0 | 证据 | 研究改进 | “8 / 16”“4 / 16”的计数 | 能。称为描述性计数 |
| 11 | **合并准确率的加权**（I-17） | 证据 | 研究改进 | C-01 | 能。分任务报告 |
| 12 | **被测模型同时是出题写手和检查者；全流程由 Claude 生成且无人工验题** | 设计 | 研究改进 | Textbook 的外部效度 | 部分能。已做“去掉自家题”（≤1.9pp）；应补充说明 Claude 写了事实表和两份解 |
| 13 | **污染**。题源公开；污染检查（E4）已构建未运行 | 设计 | Proposal / PLAN 项 | “new numbers and stories reduce contamination”没有本项目证据 | 能。写成设计意图而非结果 |
| 14 | **模型快照与日期**（I-15）。两个游戏无调用时间戳 | 证据 | 研究改进 | DeepSeek 的跨任务陈述 | 能。不做跨任务的 DeepSeek 陈述，或取回记录 |
| 15 | **Hold'em 的区分度**。river 上思考开全部到顶 | 设计 | 研究改进 | — | 论文已把它当作“极限情形”，定位恰当 |

### 7.3 逐项检查

| 检查项 | 判断 | 依据 |
|---|---|---|
| 研究问题能否被证伪 | 能 | “形式化在什么条件下更准”有明确的反例空间，数据里也确实出现了反向单元 |
| 相对已有工作的贡献是否清楚 | 基本清楚 | 相关工作把定位放在“formalizer vs direct”在概率推理上的对应，引用了 PDDL formalizer、BLInD、QUITE、code-vs-text 等。本审查抽查了 48 条被引文献中的 6 条（Huang & Zhang ACL 2025；Chen et al. ICLR 2025；Tong et al. ICML 2026；Nafar et al. AAAI 2025；Xu et al. arXiv 2606.31630；Wong et al. arXiv 2507.12547），都能检索到且题录相符；其中 Wong et al. “build WebPPL models on demand”的 WebPPL 细节未能从检索结果确认。其余 42 条未核实。不对新颖性或录用概率作判断 |
| 基线是否有竞争力且公平 | 部分 | Direct 允许逐步推理并有思考开关，是合理基线；但没有重试、没有自一致、没有 Python 程序基线（PAL 式），而这三者正是相关工作里的标准对照 |
| 消融能否隔离贡献 | 不能 | 没有一项消融把“外部执行”“语言”“反馈”“速查表”分开 |
| 数据泄漏 | 未发现 | 提示词不含答案或参考程序（三个任务都做了全量或代码级检查） |
| 测试集调参 | 有迹象但已部分披露 | Dice 后 48 题、two-street 在看过结果后设计；T3/T4 阈值参考了 pilot；Hold'em 的 v1 / v2 协议在 P01 上迭代后才定 v3（P01 已排除） |
| 事后选最好结果 | 未发现 | GLM 的分批顺序追加、全部纳入；四个主家族的确定（12-05）有成本和超时理由，Qwen 思考关的完整结果放在附录 |
| 独立实验单位 | 恰当 | 77 / 34 / 15 / 8 个聚类 |
| 效应量与不确定性 | 部分 | 有配对差和区间；没有运行间方差；8 个 board 的区间端点不稳定 |
| 鲁棒性 | 不足 | 容差敏感性只对游戏的 1e-6 做了；本审查补算：Textbook 在 1%–5% 容差下方向不变，two-street 对容差敏感 |
| 失败样例 | 部分 | 有自动分类和一个示意清单；没有人工标注；Textbook 的失败程序源码在仓库，可以做 |
| 成本 | 部分 | Textbook、Dice 有 token 与标价估算；Hold'em 花费未报告；延迟未报告 |
| 可复现性 | 部分 | 数据可复算；聚合代码未发布；两个任务的原始回复不发布；闭源 API |
| 外推 | 需收窄 | 四个模型、三类人工构造的题、对手策略已明示；不能外推到“LLM 做概率推理”的一般情形，论文局限里已部分说明 |

### 7.4 课程交付与研究论文的差距

- **作为课程项目**：研究问题清楚，三个任务都有可运行的流程和可复算的结果，负结果保留得好。与 Proposal 的差距在 Python 对照、近似推理、难度扫描和两家模型的思考开；需要在最终报告里如实写出这些缺口，并把 README 更新到现状。交付层面的硬伤是聚合代码没推送、展示稿未完成。
- **作为研究论文**：最需要补的是第 1、2、6 项对应的对照实验（公平的重试预算、更高上限、Python 或无反馈重试），以及至少一轮重复运行。没有这些，摘要的核心句只能写成有条件的版本。第 3、4、9 项属于投稿前必须改正的披露问题。

## 8. 结论使用清单

每条主张给出支持证据、最强反证或替代解释、可以写的准确表述、应避免的说法。分三类：可直接使用、需限定、暂不可用。

### 8.1 可直接使用

| C-ID | 主张 | 支持证据 | 最强反证或替代解释 | 可写的表述 | 应避免 | 可用图表及限制 |
|---|---|---|---|---|---|---|
| C-11 | 思考关时，带修复的 WebPPL 在 Textbook 上对 Claude、GPT、GLM 明显更准，对 DeepSeek 不是 | `T/*/off`：+21.0、+47.5、+22.4，区间下界 ≥12.6；DeepSeek −4.1 [−13.7, 5.5]。去掉 16 题、去掉自家题、按题等权、容差 1%–5% 下方向不变 | 首次尝试口径下 GLM 的区间含 0，DeepSeek 显著为负 | “思考关闭时，带执行反馈的 WebPPL 工作流在 Textbook 上比单次直接作答更准（Claude +21.0、GPT +47.5、GLM +22.4 个百分点）；DeepSeek 例外，其程序近六成首次不能运行。” | “形式化普遍更好” | 主表 Textbook 行；Figure 3 Textbook 面板 |
| C-12 | 两条路线失败方式不同：Direct 思考关时给错数，思考开时拿不出数；程序要么跑不起来，要么跑通但错 | Textbook：684/719；39 对 197；289 / 116 与 69 / 27。Dice：106 个运行但错对 35 个未运行 | 分类是自动的，没有人工标注 | 按上述计数陈述 | 把自动分类说成“错误分析” | Figure 5；把 196 改为 197、107 改为 106 |
| C-13 | Textbook 上两条路线给出相同数值时几乎总是正确 | `tab:agreement` 24 个数全部复现；思考开时一致率 67%–89%，一致时正确率 99.4%–100% | 只在 Textbook 上算过；思考关时 GLM 为 94.6%；一致率本身不高，覆盖面有限 | “在 Textbook 上、思考开启时，两种方法在 67%–89% 的题上给出相同数值，此时 99.4%–100% 正确。” | 推广到游戏任务；说成“廉价的通用自检” | `tab:agreement` |
| C-14 | river 题上直接作答已到天花板，形式化没有收益 | 思考开 Direct 180/180；WebPPL 178/180 | 题目把牌型和胜负都给了，只考一步条件化 | 论文现有表述即可 | 由此推出“形式化对扑克无用” | 主表 river 行 |
| C-15 | 思考开时，WebPPL 在 Textbook 与 Dice 的 8 个设置中有 7 个用 0.21–0.66 倍的 token | 复算比值 0.38、1.04、0.60、0.66、0.27、0.48、0.40、0.21 | 比值含输入 token；各家分词器不同，只能做同模型内比较；Direct 的 token 里有相当部分是触顶的思考 | “同一模型内，含全部修复调用和思考 token，输入加输出合计。” | 跨模型比较 token；说成费用节省而不注明是标价估算 | Figure 6 |
| C-16 | 参考答案精确且经独立验证 | 三个任务独立重算全部吻合 | Textbook 只独立重算了 9 题；两份团队解不完全独立 | “每题有一个 WebPPL 参考程序和一个 Python 解，两者一致；Dice 和 Hold'em 的答案用精确分数计算。” | “exact rational arithmetic”（对 48 题不成立）、“hand-written”、“independent” | — |

### 8.2 需限定

| C-ID | 论文现有主张 | 支持证据 | 最强反证或替代解释 | 可写的表述 | 应避免 |
|---|---|---|---|---|---|
| C-01 | “With thinking off, WebPPL raises pooled accuracy from 51.5% to 71.2%”（摘要） | 数字可复现 | 这是修复后对单次生成；首次口径是 59.3%。合并值按 trial 加权，Textbook 占 73%；等权时 Direct 为 57.4% | “思考关闭时，三个任务合计 1,980 个配对里，直接作答答对 51.5%，WebPPL 首个程序答对 59.3%，经最多两次报错反馈后答对 71.2%。” | 不带“首个程序”“反馈后”就给 51.5 → 71.2；把合并值当作平均效应 |
| C-02 | “favors WebPPL in 8 of 16 cells … With thinking on, 4 of 16 … none favors direct”（引言） | 计数可复现 | 首次口径下思考开为 0 / 6；这 4 个单元全是 Textbook，且依赖 16 题更正 | 同时给两种口径：最终 8 / 2（关）、4 / 0（开）；首次 5 / 4（关）、0 / 6（开） | 只给最终口径 |
| C-03 | “Formalization keeps a reliable advantage only on the textbook set, where all four models gain 5.8–14.6pp” | 更正后或去掉 16 题后成立 | 更正前 −4.4 到 +6.6，区间全含 0；Direct 给出数值的 trial 上 Δ 为 −3.7 到 +1.5；首次口径全为负 | “在 64,000 token 输出上限和最多两次修复的条件下，四个模型在 Textbook 上高出 5.8–14.6 个百分点；这一差距来自直接作答在上限内未能给出答案的题（每个模型 22–89 个 trial）。判分在看到结果后更正过 16 题的返回值命名，更正前的差为 −4.4 到 +6.6。” | “reliable advantage”不带条件 |
| C-04 | “Thinking and formalization thus act as partial substitutes” | 思考关到开，最终 Δ 均值 +13.9 → +2.4 | 同上；“替代”是解释不是观测 | “思考开启后，两种方法的差距从平均 +13.9 缩小到 +2.4 个百分点（最终口径）。” | 因果口吻的“substitute” |
| C-05 | “The gain tracks computational load … Direct accuracy falls by 16–32pp from T3 to T4 even with thinking on, while WebPPL falls by 1–11pp” | 数字可复现 | T4 的 Direct 有 17%–46% 没给出数值；给出数值的 T4 trial 上两种方法准确率相同。T3/T4 的阈值锚定在 pilot 中 Direct 失败的题上 | “在 T4，直接作答有 17%–46% 的 trial 在 64,000 token 内没有给出答案；给出答案时两种方法同样准确。” | 把下降归因于“推理质量” |
| C-06 | “On Liar's Dice questions that combine several pieces of evidence, direct answers without thinking are correct in 10 of 168 trials and WebPPL in 100” | 数字可复现 | 42 题中的 36 题属于看过前 24 题结果后设计的题族；单次采样；GLM 思考关有 8 次截断 | 保留数字，加一句“这些题族是在前 24 题的结果之后设计的，用来放大差异” | 当作预注册的检验 |
| C-07 | “GLM … hits the 64,000-token limit on 15. WebPPL answers 9 of those 15 correctly” | 可复现 | 说明上限是约束；不说明更高上限下会怎样 | 现有表述可用，补“未测试更高上限” | — |
| C-08 | “Of Claude's 13 silently wrong programs, 11 weighted the bid by the observer's count … the error enters in translation” | 11 个预测值等于随机策略题的答案；记录显示改一处后恢复 | 源码不可核；6 道同模板题 × 2；模板没有明说 opponent 即 bidder；别的写法也会得到同一数值 | “Claude 的 13 个静默错误里，11 个的输出恰好等于‘出价不含信息’时的后验；它们集中在 6 道共用同一模板的题上。团队对这些程序的自动编辑审计显示，把出价概率改为依赖出价者手牌后答案恢复。” | “weighted by the observer's count”作为已观察事实；“in all 11 cases”不注明是 6 道题 |
| C-09 | two-street “formalization recovers 14.1pp (CI [6.3, 21.9]), driven by GPT and GLM” | 可复现 | DeepSeek 在同一组 −10 题；首次口径 WebPPL 更低；容差 0.05 时反转；决策 Direct 更高；8 块事后挑的板 | “在 8 块事后挑选的板上（探索性），思考关闭时 WebPPL 多答对 9 题：GPT +13、GLM +6、DeepSeek −10。” | 把它作为“计算量增大时形式化有益”的证据 |
| C-10 | “Most are degenerate: 72 of the 107 return exactly 0 or 1” | 72 可复现；分母应为 106 | 成因未知 | 改为 106；保留“成因未查明” | 暗示成因是数组回调 |
| C-17 | “Tiers and problems were frozen before any tested model saw them” | 文件内时间戳支持“冻结早于 E1” | 被测模型是写手和检查者；2 题试跑；Git 不能独立证明 | “题目和分档在正式评测开始前冻结（有 2 题用于此前的试跑）；六个被测模型家族参与了题面写作和核对，但没有被要求解题。” | 原句 |
| C-18 | “DeepSeek … loses accuracy on every set except Liar's Dice because many of its programs never run” | Textbook 和 two-street 成立 | river 上 13 / 19 是运行但错；DeepSeek 的修订可能跨任务不同 | 分任务陈述 | 原句的统一归因 |
| C-19 | “We evaluate … through their native APIs” | 配置与脚本默认值是原生接口 | 实际路由的记录不在仓库；Dice 的 `models.json` 同时列了 Bedrock | 可保留，取回记录后确认 | — |
| C-20 | “new numbers and stories reduce … contamination” | 设计如此 | 污染检查未运行 | “设计上换了数字和故事；污染检查已构建但未运行。” | 作为结果陈述 |

### 8.3 暂不可用

| C-ID | 主张 | 原因 | 放行条件 |
|---|---|---|---|
| C-21 | checklist：“The repository contains … the scripts that produce every figure and table” | 与仓库状态不符（I-01） | 推送脚本和数据 |
| C-22 | 引言：“We release the questions, exact answers, reference programs, scored responses and analysis code” | 分析代码未发布；`main` 没有合并实验分支 | 同上，并合并或在 README 指明各分支 |
| C-23 | “Every reference answer is computed twice, in Python with exact rational arithmetic and by a hand-written WebPPL program” | 三处不实（I-07） | 改措辞 |
| C-24 | “An independent WebPPL enumeration confirms every answer to within 1e-9”（Dice）及 Hold'em 的同类声明 | 有代码无运行记录 | 跑一次并保存输出 |
| C-25 | 讨论：“a primer that warns against JavaScript array methods might prevent many” | 唯一做过的相关消融持平且未报告（I-19） | 报告该消融，或在 DeepSeek、GLM 上补做 |
| C-26 | 结论：“in ongoing work, the two routes play full games of Liar's Dice” | 仓库中没有任何产物 | 有可展示的材料，或删去 |
| C-27 | 任何“WebPPL 作为低资源语言所以……”的因果说法 | 没有 Python 对照 | P-18 |
| C-28 | 展示稿：“nothing to memorize” | 污染检查未运行；与论文自己的表述矛盾 | 改措辞 |

### 8.4 最可能被追问的问题与诚实的回答

| 问题 | 基于现有证据的回答 |
|---|---|
| WebPPL 可以改两次，Direct 只有一次，这公平吗？ | 不完全公平，我们比的是工作流。只看第一次生成：思考关时 WebPPL 在 16 个单元里 5 个显著更好、4 个显著更差；思考开时没有一个更好，6 个显著更差。反馈带来的提升和“多试两次”的提升，我们没有对照可以分开。 |
| 思考开的时候 Textbook 上到底是谁更准？ | 在 64k 上限下，带修复的 WebPPL 高 6–15 个点。但直接作答只要写出了数字，正确率是 95%–99%，和 WebPPL 持平或略高。差距来自直接作答在上限内没写完的那 22–89 个 trial。我们没有测更高的上限。 |
| 你们改过判分？ | 改过一次。E1 跑完后发现 16 道题的参考程序返回的名字和提示词要求的不一样，按要求写对的程序被判错。我们改了参考程序的返回名，题面和答案没动，用保存的程序本地重判。更正前思考开的差是 −4.4 到 +6.6，更正后是 +5.8 到 +14.6；把这 16 题从两种方法里都去掉，是 +6.3 到 +15.5。 |
| 题目是不是挑过的？ | Textbook 的种子按固定随机种子抽取，可以重放，没有按模型表现筛。Liar's Dice 的后 48 题和 Hold'em 的 two-street 是看过前面结果后设计的，目的是放大差异，应当看作探索性的。 |
| 怎么知道参考答案是对的？ | Dice 和 Hold'em 的答案可以用几十行精确分数代码重算，全部吻合。Textbook 每题有 WebPPL 和 Python 两份解且一致，但两份都由 Claude 按同一份事实表写成，有三分之一是浮点；按题面独立重算的只有 9 题。 |
| 结果能复现吗？ | 从已发布的评分记录到论文里的每个数字可以复现，汇总脚本目前只在一位组员的电脑上，需要推送。Textbook 的原始回复在仓库；Dice 和 Hold'em 的没有发布。每个条件大多只跑了一次。 |
| 每个条件只跑一次，区间有意义吗？ | 区间描述的是题目之间的差异。Textbook 难题跑了三次，同一题三次结果不一致的占 5%–40%，说明单次结果有相当的噪声，我们没有把它量化进区间。 |
| 为什么没有 Python 对照？ | 计划里有，12 月 3 日决定推迟，后来没做。所以我们不能说收益来自概率编程语言，只能说来自“写程序交给精确引擎算”的工作流。 |
| Proposal 里的麻将、近似推理呢？ | 麻将在可行性阶段就降为次要，后来取消。近似推理对比没有做。 |
| 六个模型怎么只剩四个？ | Gemini 思考开在预算线停了，Qwen 思考开三成请求超时，都没跑完；它们思考关的 Textbook 结果在附录。游戏任务只跑了四家。 |

## 9. 写作与汇报决策

| 交付阶段 | 判定 | 现在能做的内容 | 暂时不能声称的内容 | 阻塞项 ID | 放行条件 |
|---|---|---|---|---|---|
| 引言、相关工作与方法初稿 | **可开始**（已有草稿，需修改） | 研究问题、三个任务的构造、协议、判分、统计方法 | “frozen before any tested model saw them”；“exact rational / hand-written / independent”；“analysis code released”；Hold'em 协议与正文一致 | I-05、I-07、I-01、I-12 | 按 8.2、8.3 的表述改写；附录协议表补 Hold'em 的三处差异 |
| 结果、讨论及结论初稿 | **有条件可开始** | 主表全部数字；思考关的 Textbook 结论；失败类型构成；一致性分析；river 的天花板 | 不带条件的“思考开时形式化更好”；不带口径说明的合并准确率；misattribution 的源码级机制；DeepSeek 的统一归因；JS 速查表的推测；整局对战 | I-02、I-03、I-04、I-06、I-08、I-09、I-10、I-11、I-17 | 并列给出首次与最终口径；给出 16 题更正的三列表；Textbook 思考开的结论带上限和修复条件；Dice 后 48 题与 two-street 标为探索性；改正 106、197 等计数 |
| 课堂汇报与答辩准备 | **有条件可开始** | 用主表和 Figure 3–6 讲清比较设计与主要模式；准备 8.4 的问答 | “nothing to memorize”；任何未注明修复和上限条件的“WebPPL 更好” | I-21、I-02、I-03、I-04 | 补齐 5 张空白页和结论页；每张结果页标注“最终口径（≤2 次修复）”；准备首次口径的备用页 |
| 课程最终报告提交与正式展示 | **暂缓**，直到下列事项完成 | — | checklist 第 5 项的“Yes”；README 现有的范围描述 | I-01、I-04、I-05、I-07、I-18、I-22；P-14、P-18 的处置 | 推送汇总脚本和数据并验证可重建；完成上两行的改写；README 更新到现状；在报告里明确写出未做的 Proposal 项。以上都不需要新的模型调用 |
| 进一步发展为研究论文 | **证据不足** | 现有数据可作为 pilot 级证据 | 摘要的核心因果表述；任何显著性意义上的跨任务结论 | I-02、I-03、I-13、I-15、I-16；P-18 | 公平重试预算或自一致对照；更高上限的补跑；Python 或无反馈重试对照；至少一轮重复运行；取回并发布（或可审计地保存）原始回复；Textbook 失败程序的人工标注 |

“可以起草”不等于“可以定稿”：前三行说的是现在就能动笔，第四行说的是交之前必须做完的事。

## 10. 按优先级排列的行动清单

顺序遵循“先取回证据，再复算，最后必要时重跑”。P0 的事项都不需要新的模型调用。没有实测依据的耗时和费用不估。

### P0：直接威胁核心结论或交付

| ID | 受影响结论 | 具体动作 | 所需文件 | 依赖 | 预期产物 | 通过标准 | 未解决时的保守表述 |
|---|---|---|---|---|---|---|---|
| A-01 | 全部（I-01；C-21、C-22） | 把本机 `Final_Project\paper\{scripts,data,README.md}` 推到 `main`（或单独分支），并在 README 写明三个钉住的提交 | 本机已有 | 无 | 仓库内可运行的汇总链 | 另一位组员按 README 从干净 clone 重建，`tables/full_results.tex` 与提交版逐字节相同 | checklist 第 5 项改为 No，并说明汇总脚本未随仓库发布 |
| A-02 | C-01、C-02、C-03、C-04（I-02） | 在主表和 Figure 3 增加首次尝试的 Δ 与区间；摘要和引言的核心句同时给两种口径 | `data/*.csv`（已有 `first` 字段） | A-01 | 更新后的表、图、文字 | 文中出现“首次 5 / 4（关）、0 / 6（开）”或等价信息 | 在每处“WebPPL 更准”后加“经最多两次执行反馈” |
| A-03 | C-03（I-04） | 在附录加“16 题更正前 / 后 / 去掉 16 题”三列表，并在正文思考开结论处引用 | Textbook JSON 的 `regraded_1205` 字段 | 无 | 一张 8 行的表 | 三列数字与 4.3.3 节一致 | 把 Textbook 思考开的主结论改用“去掉 16 题”的数字 |
| A-04 | C-03、C-05（I-03） | 在 4.2 节和 Figure 4 的说明里加入“Direct 未给出数值”的 trial 数，以及“给出数值时”的条件准确率 | 已有 | 无 | 两句话加一张小表 | 数字与本报告 4.3.4 节一致 | 所有思考开的 Textbook 结论加“在 64,000 token 上限下” |
| A-05 | C-17、C-23（I-05、I-07） | 改写冻结声明和参考答案的三处措辞；checklist 第 16 项补全 LLM 的参与范围 | 无 | 无 | 改后的 benchmark.tex、appendix.tex、checklist.tex | 8.2、8.3 的表述被采用 | — |
| A-06 | C-06、C-09、C-18、C-10（I-06、I-08、I-10、I-11、I-18） | 逐条改正：106；197；DeepSeek river 的归因；Dice 后 48 题和 two-street 的探索性标注；two-street 补 DeepSeek −10 和决策结果；“295 of 362”；pilot 板 2 块；695；36 对跨线；期望值题；Hold'em 协议三行 | 无 | 无 | 改后的 results.tex、appendix.tex | 第 4 节列出的出入全部消除 | — |
| A-07 | Proposal 验收（P-14、P-18；I-22） | 决定近似推理和 Python 对照是放弃还是补做；更新 README；在报告“局限”里写明未做的承诺 | 无 | 团队决定 | 更新后的 README 和局限段 | README 与实际范围一致 | 报告中列出“计划但未做”的完整清单 |
| A-08 | 课堂展示（I-21） | 补齐展示稿空白页；统一“contamination”措辞；结果页注明口径 | 主表、图 | A-02 | 完整的 pptx | 无空白内容页 | — |

### P1：显著影响可信度

| ID | 受影响结论 | 具体动作 | 所需文件 | 依赖 | 预期产物 | 通过标准 | 未解决时的保守表述 |
|---|---|---|---|---|---|---|---|
| B-01 | C-08（I-09） | 取回 Sonnet 5.5 的 13 个错误 Dice 程序，人工读出价似然依赖的变量 | `liars-dice/runs/…` | Xingyu | 13 段代码摘录和逐条判定 | 每条能指出代码行 | 用 8.2 的 C-08 表述 |
| B-02 | C-10；GPT、GLM 的退化程序 | 取回 69 个输出 0 或 1 的程序，抽样人工归因 | 同上 | Xingyu | 成因分类表 | 至少覆盖 GPT 思考关的 39 个 | “成因未查明”（现状） |
| B-03 | I-13、I-15、C-19 | 取回 Dice、Hold'em 的调用记录，核对返回模型名、调用时间、路由 | 两个 `runs/` | Xingyu、Fengyu | 每个单元的日期和模型名 | DeepSeek 在三个任务上的修订可确认 | 不做 DeepSeek 的跨任务陈述；写明两个游戏的调用日期未记录 |
| B-04 | I-13 | 用取回的回复和入库的抽取、判分代码重放 Dice、Hold'em | 同上 | B-03 | 重放得到的预测值表 | 与公开 CSV 逐条相同 | 写明“这两个任务的评分记录从预测值起可复核” |
| B-05 | C-24 | 安装 WebPPL 0.9.15，运行 Dice `make dataset-check` 和 Hold'em 参考程序校验，保存输出；顺带重跑 Textbook 若干已保存程序核对 `key.value` | 仓库已有代码 | 无 | 三份日志 | 全部在声明的误差内 | 删去“WebPPL 独立确认”的句子，只说 Python 精确计算 |
| B-06 | I-23 | 人工复查 `S02` 的题面与参考程序 | 仓库已有 | Yibo | 复查结论 | 有明确裁决 | 报告去掉 `S02` 后的数字（每单元 3 条 trial） |
| B-07 | P-24；C-12 | 对 Textbook 的失败程序做抽样人工标注（源码在仓库）：语言错误、建模错误、格式 | Textbook JSON | 无 | 标注表和各类占比 | 抽样规则与样本量写明 | 称为“自动分类”而非“错误分析” |
| B-08 | I-14 | 取回原始 Proposal，重做第 3 节的对照 | `proposal/` | Yibo | 更新后的验收矩阵 | — | 说明验收以 README 为准 |
| B-09 | I-19、C-25 | 把 Enhanced 提示词消融写进附录（数据在 `ea22a2a`） | 历史提交 | 无 | 一段文字或一张小表 | — | 删去讨论里关于速查表的推测 |
| B-10 | I-20 | 确认无许可证题源的授权状态 | — | 全组 | 记录 | — | 把含教材摘录的目录移出公开分支，或改写 appendix.tex:352 |

### P2：进一步提高研究质量（需要新的模型调用）

| ID | 解决的威胁 | 最小补跑矩阵 | 验收条件 | 会改变哪条结论 |
|---|---|---|---|---|
| R-01 | I-03：上限的作用 | 思考开、Direct、原先未给出数值的 trial（Textbook 197 个，Dice 17 个），提高输出上限 | 同一提示词（记录哈希）、记录 `called_at` 与返回模型名；结果单独成表 | 若补跑后多数答对，C-03、C-05 要改写为“上限效应” |
| R-02 | I-02：尝试预算 | Direct 无反馈重试最多 3 次（或等 token 预算自一致），四个模型，先做 T4（132 trial）和 Dice 组合题族（42 题） | 同上 | 决定 C-01、C-02 能否去掉“经反馈”的限定 |
| R-03 | I-16：运行间方差 | Dice 72 题、Hold'em 61 题，每个条件再采 2 次 | 同上 | 决定游戏任务各单元区间的可信度 |
| R-04 | P-18：归因 | Python 形式化对照（精确计算、同样的反馈规则），至少两个模型、Textbook 的 T3/T4 | 事先写定是否允许模拟 | 决定能否谈“概率编程语言”或“低资源语言” |
| R-05 | P-05、PL-02 | 运行已冻结的 E2 扫描 11 题 | — | 支持或否定“随规模变化”的连续图景 |
| R-06 | PL-04、C-20 | 运行已冻结的 E4 污染检查 44 题 | — | 给污染一个本项目的估计 |

最短可行路线：A-01 → A-02 / A-03 / A-04（同一轮改表改文）→ A-05 / A-06 / A-07 → A-08。这条路线完成后，课程报告可以在如实限定的前提下提交。P1 中 B-05、B-06、B-07、B-09 不依赖别人，可以并行做。

## 11. 附录

### 11.1 引用的提交（完整 SHA）

| 简写 | 完整 SHA | 分支 / 含义 |
|---|---|---|
| `7367420` | `7367420fec617dba715726f5970e5b0a887d855f` | `main` 尖端（论文草稿） |
| `ac14e23` | `ac14e230d4237f6954c72cd5aa2dccabcf3bccf1` | `main`：首次加入论文草稿 |
| `0b162a2` | `0b162a2a9a983ffad9640c9b14545cb78fc0787c` | 所有分支的共同祖先；README 最终版 |
| `26837bb` | `26837bb9f2a5c37ffcd6a9c22046a304c2adbfe6` | `Yibo-task1-textbook` 尖端 |
| `ad6db0c` | `ad6db0cad20890794772633adef00b3856d765f1` | Textbook 题库、代码、E1 结果的唯一提交 |
| `44115c7` | `44115c784963abe564ce44556a786b5b0292860c` | `liars-dice/initial-baseline` 尖端；原工作区 HEAD |
| `ea22a2a` | `ea22a2a131e02d8489c13e5ce91ad5c1bc126586` | Dice：论文钉住的提交；含已被删除的历史结果 |
| `977d174` | `977d174ed4dd57e2c131f2960a0c4456698e71e9` | Dice：Hold'em 的 `team_comparison.csv` 钉住的提交 |
| `07f722c`、`5caafc7` | `07f722ccec4d7451b797afead8fb53ae37428397`、`5caafc73eb0aef5315dbb773fb506e0fb0ea8626` | Dice：72 题首次入库；48 题 pilot 首次入库 |
| `6b1315c` | `6b1315c585f3f4be6c4affa6a25d47afc1f6cb1b` | `fengyu/poker-baseline` 尖端 |
| `8042d49`、`d1fad65` | `8042d495284a8c3e78a57ea2015f82738d69d464`、`d1fad6541836999a4f30825792117bfeae321b3a` | Hold'em：v3 代码与 two-street 数据；river 数据首次入库 |
| `1789aa4` | `1789aa4aedd652ea7cb560179a97b029c730068e` | `fengyu/dataset-feasibility` 尖端 |
| `c3d59f6` | `c3d59f6263be0076eab5f1f10ffb49ec4e65b9d1` | `Huazhu---Dataset-Search` 尖端 |

### 11.2 证据索引

类型：观 = 直接观察；算 = 独立复算；推 = 合理推断。“子审计”指本审查派出的四个并行只读审计，各自的完整证据文件在 11.6 所列的临时目录；凡用于摘要或放行结论的子审计结论，本审查都另行复核过（标“已复核”）。

| 证据 ID | 类型 | 内容 | 原件定位 |
|---|---|---|---|
| E-G01 | 观 | Git 根目录、HEAD、工作区状态 | 原工作区：`git rev-parse --show-toplevel`、`rev-parse HEAD`、`status --porcelain=v1 -b --ignored` |
| E-G02 | 观 | 远端 6 个分支的 SHA（开始与结束各查一次，相同） | `git ls-remote origin`，2026-12-20 22:0x 与 22:36 |
| E-G03 | 观 | mirror clone 的 ref 与远端公告相同 | `…\scratchpad\audit\mirror.git`：`git for-each-ref` |
| E-G04 | 观 | 提交图、各分支的 merge-base 与提交数 | `git log --all --graph`；`git merge-base origin/main origin/<b>` |
| E-G05 | 观 | GitHub：公开仓库，Issues / PR / Release / Actions 均为 0 | `api.github.com/repos/JamesSu3217/Machine-Programming-Final-Project` 及 `/issues`、`/pulls`、`/releases`、`/actions/runs` |
| E-G06 | 观 | 当天的分支切换记录；`.gitignore` 未提交的 1 行 | `git reflog`；`git diff -- .gitignore`；审查前后 `.gitignore` 的 SHA-256 均为 `7C3C78EE…B94E` |
| E-M01 | 观 | 本机论文目录清单与 SHA-256；README 钉住的三个提交 | `F:\Courses\EN.601.727 Machine Programming\Final_Project\paper\`（非 Git） |
| E-M02 | 算 | `main:Report/` 与本机论文目录 21 个文件比对 | 19 个 SHA-256 相同；`tables/*.tex` 换行符归一后相同 |
| E-M03 | 算 | 用 `build_data.py` 副本从分支快照重建 `data/*.csv` | Dice 取 `ea22a2a` 或 `44115c7` 输出相同；与本机数据逐字节或换行符归一后相同 |
| E-M04 | 算 | 用 `make_tables.py` 副本重建两张表与 `appendix.tex` | 与 `main` 版本换行符归一后相同 |
| E-M05 | 算 | `paper_numbers.py` 副本的输出 | 保存在 `scripts_main\paper_numbers_output.txt` |
| E-M06 | 观 | “generated by scripts/make_tables.py”；checklist 第 5 项；全分支检索 | `main:Report/sections/appendix.tex:76,164`；`checklist.tex:72`；`git grep make_tables <6 个分支>` |
| E-M07 | 观 / 算 | 被引 48 条文献都在 `references.bib`；6 条联网核对 | `main:Report/references.bib`；检索结果见 11.5 |
| E-M08 | 观 | Figure 1 的示例与原始记录相符 | `26837bb:task1-textbook/schemeB-pilot/results/e1/{direct,repair}/gpt/S24-2__0.json`：`response`、`attempts[0].grade.detail`、`attempts[1].code` |
| E-X01 | 算 | 主表 34 个单元的独立复算，含首次尝试口径与自写 bootstrap | `scripts_main\recompute_table.py` 及输出；公式见 11.4 |
| E-X02 | 算 | Textbook 稳健性：分档、分类、按题等权、三次采样一致性、Direct 状态、条件准确率、成本 | `scripts_main\robustness.py` 及输出 |
| E-X03 | 算 | 分类 × 模型、分档 × 模型的区间；T4 条件分析；不一致配对计数 | `scripts_main\category_ci.py` 及输出 |
| E-X04 | 算 | 一致性表 24 个数；Direct 3,573 条与 WebPPL 3,136 条按恢复的真值重判；E1 调用时间范围 | `scripts_main\agreement.py` 及输出 |
| E-X05 | 算 | Dice：状态与计分的分叉（1 条）、τ 重判 0 处不一致、1e-6 口径、GLM 触顶、目标范围、费用 | `scripts_main\dice_check.py` 及输出；输入 `ea22a2a:liars-dice/results/four_models_72/matched.csv` |
| E-X06 | 算 | Hold'em：TVD 重判 0 处不一致、分数据集计数、two-street 合并区间、探针计数、DeepSeek river 失败构成、Claude 思考 token | `scripts_main\poker_check.py`、`poker_verify2.py` 及输出；输入 `6b1315c:poker/results/{cases,attempts}.csv` |
| E-X07 | 算 | Claude 的 13 个 Dice 错误程序：11 个预测值等于随机策略孪生题的目标，集中在 6 道题 | `scripts_main\misattr.py` 输出 |
| E-T01 | 算（子审计） | Textbook 22 个目录的台账、字段结构、时间范围、截断与超时 | `26837bb:task1-textbook/schemeB-pilot/results/e1/**`；`evidence_textbook_results.md` 第 1 节 |
| E-T02 | 算（子审计，已复核） | 主表 Textbook 8 行 64 个单元格、附加两行 | 同上第 3.1、3.3 节；与 E-X01 一致 |
| E-T03 | 算（子审计，已复核） | Direct 4,058 条三种抽取实现重判 0 不一致；WebPPL 3,620 条 0 不一致；随机 44 条加专项 89 条人工核对未见误判 | 同上第 3、4 节；与 E-X04 一致 |
| E-T04 | 观 / 算（已复核） | 16 题更正的经过与影响 | `26837bb:task1-textbook/docs/EXPERIMENTS.md:292–364`；JSON 的 `regraded_1205` 字段（369 个文件）；`scripts_main\fix16.py` 输出 |
| E-T05 | 算（子审计） | 题库规模与分档；冻结前后全量 diff；SHA-256 与 `FROZEN.txt` 吻合 | `…/build_problems/problem_set/`、`problem_set_frozen_1204/`；`evidence_textbook_construction.md` 第 2.1、2.2 节 |
| E-T06 | 算（子审计） | 选种重放：1,090 个候选状态与日志逐行相同 | `…/bench/logs/selection.csv`、`selection_meta.json`、`bench/selection/*` |
| E-T07 | 算（子审计） | 两份解一致（165/165）；48 道主题的 Python 解为浮点；团队记录的共同失效 | `…/build_problems/{answers,verify,reference}/`；`docs/CONSTRUCTION_PLAN.md:484,494` |
| E-T08 | 算（子审计） | 写手轮换、检查者家族与调用日志吻合 | `…/build_problems/assignments.csv`、`logs/calls.jsonl`（1,093 条）、`logs/check.csv` |
| E-T09 | 算（子审计） | 7,679 个提示词逐字包含冻结题面；提示词不含参考程序、`query` 或答案 | 同 E-T01 |
| E-T11 | 算（子审计） | `S02` 上的答案聚集 | `evidence_textbook_results.md` 第 4.4 节 |
| E-T12 | 算（子审计） | Textbook 容差敏感性（0.06%–5%） | 同上第 3.8 节 |
| E-T13 | 观 / 算 | 出题最后一次调用 12-04 23:05:46；E1 首次调用 12-05 00:10:03；12-04 试跑 | `logs/calls.jsonl`；JSON 的 `called_at`；`docs/EXPERIMENTS.md:27–31` |
| E-T14 | 观 | 计划、范围变更、Proposal 文件引用 | `26837bb:task1-textbook/docs/PLAN.md:5,54–64,145,158,186,200–216,282–292,382–396` |
| E-T15 | 算（子审计） | 按题面独立重算 9 题，全部吻合 | `evidence_textbook_construction.md` 第 2.5 节（S11、S07-2、S65、S18-2、S52、S58、S61、S24、S16-2） |
| E-D01 | 观 | Dice 逐题权威文件 | `44115c7:liars-dice/results/four_models_72/matched.csv`（与 `ea22a2a` 相同） |
| E-D02 | 算（子审计，已复核） | 主表 Dice 8 行；区间用仓库算法逐位复现 | `44115c7:liars-dice/ldice/textbook/compare72.py:126–146`；与 E-X01 一致 |
| E-D03 | 算（子审计） | 72 题 oracle 独立穷举 72/72；数据集可由生成器重建；设计检查 | `44115c7:liars-dice/dataset/{cases,answers}.jsonl`；`evidence_dice.md` 第 3.5、4 节 |
| E-D04 | 观（子审计） | 题面、答案、模板、判分代码自 `07f722c` 起未变 | `git diff --stat 07f722c ea22a2a -- liars-dice/data …` 为空；改名见 `git diff --name-status ea22a2a 44115c7` |
| E-D05 | 观（已复核） | Claude 默认走 Anthropic、GPT 直连 OpenAI；`models.json` 另列 Bedrock | `44115c7:liars-dice/ldice/textbook/sonnet_pilot.py:96,116`；`scripts/report_sonnet55_72.py:50`；`ldice/textbook/terra_pilot.py:62`；`models.json` |
| E-D06 | 算（子审计） | GLM 批次覆盖；已删除的 pilot 结果与最终表对应行相同 | `44115c7:liars-dice/ldice/textbook/glm_batches.csv`；`ea22a2a:liars-dice/results/{glm_pilot,glm_on_t14,terra_pilot}/` |
| E-D07 | 算（子审计） | 48 题 pilot 表 12 个数 | `ea22a2a:liars-dice/results/cross_model/scores.jsonl` |
| E-D08 | 观（已复核） | 后 48 题的设计参考了前 24 题的结果 | `44115c7:liars-dice/EXPERIMENTS.md`（“Evidence and controls”一节末段）；`ea22a2a:liars-dice/data/extension48/README.md:9,50` |
| E-D09 | 观（子审计） | Enhanced 提示词消融 | `ea22a2a:liars-dice/results/sonnet55_72/ablation24/comparison.md` |
| E-H01 | 观 | Hold'em 逐 trial 与逐回复文件 | `6b1315c:poker/results/cases.csv`（976 行）、`attempts.csv`（1,122 行） |
| E-H02 | 算（子审计，已复核） | 主表 Hold'em 16 行；区间按仓库算法逐位复现 | `6b1315c:poker/results/summarize.py:119–132`；与 E-X01 一致 |
| E-H03 | 算（子审计） | 离线重建两个请求清单，SHA-256 与文档一致 | `6b1315c:poker/results/INTEGRATION.md:54` 所记哈希 |
| E-H04 | 算（子审计，已复核判分部分） | 252 手牌型与 68 题参考答案独立重算；944 个有效预测重判 0 不一致 | `6b1315c:poker/data/**`；`evidence_poker.md` 第 2.4、4 节；与 E-X06 一致 |
| E-H05 | 算（子审计） | 17 项一致性规则全量扫描 0 异常 | `evidence_poker.md` 第 5.1 节 |
| E-H06 | 算（子审计） | TVD 阈值敏感性；two-street 的构成与决策 | 同上第 5.3、7.3 节；two-street 构成已由 E-X06 复核 |
| E-H07 | 算（子审计） | “未识别标签落空”假设与 5 个 supplement 静默错误数值吻合 | 同上第 3.5 节 |
| E-H08 | 观（已复核） | pilot 板为 P01 与 S00 | `6b1315c:poker/plan.py:69`；`STYLES.md:3,9` |
| E-H09 | 观（已复核） | Hold'em 提示词与反馈 | `6b1315c:poker/v3.py:20–47,88–110` |

### 11.3 实际执行的关键命令

均在 PowerShell 5.1 下执行。`$g` 为 GitHub Desktop 自带的 `git.exe`（系统 PATH 中没有 git），`$p` 为项目根目录，`$s` 为项目外的临时目录 `…\scratchpad\audit`。

| # | 命令（节选） | 作用 | 结果 |
|---|---|---|---|
| 1 | `& $g -C $p rev-parse --show-toplevel`；`rev-parse HEAD`；`status --porcelain=v1 -b --ignored`；`worktree list`；`remote -v`；`branch -a -vv --no-abbrev`；`rev-parse --is-shallow-repository`；`stash list` | 固定快照 | 成功 |
| 2 | `& $g -C $p ls-remote origin`（开始、结束各一次） | 远端公告 | 成功，两次相同 |
| 3 | `& $g clone --mirror https://github.com/JamesSu3217/Machine-Programming-Final-Project.git "$s\mirror.git"`（`GIT_LFS_SKIP_SMUDGE=1`） | 在项目外取得远端对象 | 成功 |
| 4 | `& $g -C "$s\mirror.git" worktree add --detach "$s\wt_<x>" <ref>`（6 个分支加 `ea22a2a`） | 只读检出 | 成功 |
| 5 | `& $g -C "$s\mirror.git" log --all --graph …`；`ls-tree -r -l <ref>`；`diff --name-status ea22a2a 44115c7`；`grep -n make_tables <ref>` | 历史与文件树 | 成功 |
| 6 | `Invoke-RestMethod https://api.github.com/repos/…`（未认证，5 个端点） | Issues / PR / Release / Actions | 成功 |
| 7 | `python -I "$s\paper_repro_ea22\scripts\build_data.py" "$s\wt_yibo" "$s\wt_dice_ea22a2a" "$s\wt_poker"`（另以 `wt_dice` 重复一次） | 重建论文数据（脚本为本机论文脚本的副本，输出写到项目外） | 成功 |
| 8 | `python -I …\make_tables.py`；`…\paper_numbers.py`（副本） | 重建表格与正文数字 | 成功 |
| 9 | `python -I "$s\scripts_main\{recompute_table,robustness,category_ci,agreement,fix16,dice_check,poker_check,poker_verify2,misattr,fig1_check,cited,cmp_norm}.py"` | 本审查的独立复算 | 成功 |
| 10 | `WebSearch`（6 次，仅用公开论文标题） | 文献存在性抽查 | 成功 |
| 11 | 子审计各自的只读命令与脚本（`scripts_textbook`、`scripts_construction`、`scripts_dice`、`scripts_poker`） | 分支深度取证 | 成功；其中 Hold'em 子审计对临时检出执行过 `git status --porcelain`，可能刷新了**临时检出**的 index 缓存，不涉及原工作区 |

没有执行的操作：任何模型 API 调用；训练或评测；`npm` / `pnpm` / `pip` 安装；Docker；WebPPL 程序执行；对原工作区的 `fetch`、`pull`、`checkout`、`commit`、`push`、`reset`、`clean`、`stash`。

审查前后原工作区的状态：HEAD、分支、`.gitignore` 的未提交修改都没有变化；唯一的新增是未跟踪文件 `RESEARCH_AUDIT.md`。

### 11.4 可复核的计算步骤

- **准确率**：`correct / n`，`n` 为该单元全部 trial（Textbook 362，Dice 72，river 45，two-street 16），无答案、截断、程序始终未运行都计为不正确。
- **Textbook 的正确**：Direct 取最后一个 `FINAL ANSWER:` 之后的第一个数（支持分数与百分号）；WebPPL 取程序输出分布上 `query` 的期望；`|值 − 真值| ≤ max(0.0005, 0.02·|真值|)`。首次 = `attempts[0].key.status == "pass"`；最终 = 记录级 `key.status == "pass"`。
- **Dice 的正确**：同一公式，`prediction` 与 `target` 取自 `matched.csv`；首次、最终取 `first`、`correct` 列。
- **Hold'em 的正确**：`0.5·(|Δwin| + |Δtie| + |Δlose|) ≤ 0.001` 且三者之和与 1 相差 ≤ 1e-6；取自 `cases.csv` 的 `prediction_*`、`target_*`。
- **配对差**：`100·(Σ WebPPL 正确 − Σ Direct 正确) / n`。首次口径把 WebPPL 换成首次。
- **聚类 bootstrap**：聚类单位为 Textbook 的 `seed`（77）、Dice 的 `position`（34）、Hold'em 的 `position`（15 / 8）。每次有放回抽与聚类数相同个数的聚类，统计量为 `100·Σ(差的和) / Σ(聚类大小)`；10,000 次；取 2.5% 与 97.5% 分位数（`numpy.percentile`，种子 20261220）。团队实现用 `random.Random(72)` 并取排序后第 250、9749 个值，两者差异在蒙特卡洛误差与离散步长之内。
- **token 比**：WebPPL 全部调用的（输入 + 输出）token 之和除以 Direct 的同一和；输出含思考 token。
- **等权汇总**：四个评测集各自的合并准确率取算术平均。
- **16 题更正前的判定**：记录中有 `regraded_1205` 时取其中的 `key.status`，否则取现值。
- **条件准确率**：Direct 的 `final_status ∈ {pass, wrong_answer}` 视为“给出了数值”。

最小复现代码（Textbook 一个单元的最终 Δ，输入为重建的 `textbook_trials.csv`）：

```python
import pandas as pd
t = pd.read_csv("textbook_trials.csv", keep_default_na=False)
x = t[t.model == "claude-think"].pivot_table(index=["problem", "sample"], columns="method",
                                             values="correct", aggfunc="first")
print(len(x), int(x.Direct.sum()), int(x.WebPPL.sum()), 100 * (x.WebPPL - x.Direct).mean())
# 期望输出：362 328 349 5.80...
```

### 11.5 联网核对的文献

只用论文标题检索，没有发送项目内容。六条都能检索到，题录与 `references.bib` 相符：

- Huang & Zhang, “On the Limit of Language Models as Planning Formalizers”, ACL 2025 — https://aclanthology.org/2025.acl-long.242
- Chen et al., “Steering Large Language Models between Code Execution and Textual Reasoning”, ICLR 2025 — https://arxiv.org/abs/2410.03524
- Tong et al., “Is Code Better Than Language for Algorithmic Reasoning?”, ICML 2026 — https://arxiv.org/pdf/2606.15589
- Nafar, Venable & Kordjamshidi, “Reasoning over Uncertain Text by Generative Large Language Models”, AAAI 2025 — https://ojs.aaai.org/index.php/AAAI/article/view/34674
- Xu et al., “Detection Is Not Localization …”, arXiv 2606.31630 — https://arxiv.org/pdf/2606.31630
- Wong et al., “Modeling Open-World Cognition as On-Demand Synthesis of Probabilistic Models”, arXiv 2507.12547 — https://arxiv.org/abs/2507.12547 （论文说它“build WebPPL models on demand”，检索结果没有确认 WebPPL 这一细节）

其余 42 条被引文献未核实。

### 11.6 审查用的临时材料

全部在项目外的会话临时目录，系统重启或清理后可能消失；需要长期保留请另行复制。

- `C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\mirror.git`：远端镜像
- `C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\scripts_main`：本审查的脚本与输出
- `C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\evidence_textbook_results.md`
- `C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\evidence_textbook_construction.md`
- `C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\evidence_dice.md`
- `C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\evidence_poker.md`
- 同目录下的 `scripts_textbook`、`scripts_construction`、`scripts_dice`、`scripts_poker`：子审计脚本与逐 trial 的机器可读表

### 11.7 未检查项与原因

| 未检查 | 原因 |
|---|---|
| 任何 WebPPL 程序的实际执行（参考程序与模型程序） | 本机未安装 WebPPL；指令不允许安装依赖 |
| Dice、Hold'em 的原始回复、程序、调用记录 | 不在仓库 |
| 队友电脑与云端上的任何文件 | 无访问权限 |
| 原始 Proposal、课程评分标准 | 未找到 |
| Figure 2、4、5、6、A1 的逐点数值 | 只核对了生成它们的数据和正文数字；Figure 1、3 看过预览图 |
| `references.bib` 中未抽查的 42 条被引文献和 65 条未引文献 | 时间范围 |
| Textbook 145 道题的参考答案 | 只验证了两份团队解彼此一致；独立重算抽了 9 题 |
| Textbook 出题阶段 1,093 条 LLM 调用的内容 | 只做了统计 |
| 16 题更正中未被 `query` 用到的名字映射 | 只影响整分布判分，不影响关键值判分 |
| `S02` 题面是否有歧义 | 需要人工判断 |
| 外部事实：Artificial Analysis 指数、各家价格、PokerBench 原始行 | 未联网核对 |
| 展示稿 PDF | 本机无 PDF 解析库；假定与 pptx 相同 |
| `F:\Courses\…\Final_Project\api_check\` | 与实验结果无关，且含密钥管理脚本，未读取 |

### 11.8 待团队确认的问题

1. `final_proposal.md` 与 README 的 “Expected Outcomes” 是否一致？RQ4 和 E1–E4 是否属于对课程的承诺？
2. 近似推理对比（P-14）和 Python 对照（P-18）是放弃还是补做？
3. Dice 和 Hold'em 的实际调用日期、路由和 `deepseek-flash` 返回的修订名是什么？
4. 12-04 的试跑是在 23:05 的最后一次题库修改之前还是之后？
5. Sonnet 5.5 的 Dice 错误程序里，出价概率到底依赖哪个变量？
6. `S02` 的题面是否允许 0.628 这种读法？
7. 无许可证的三个题源是否已联系作者？
8. “整局对战”有没有可以展示的代码或结果？
9. 汇总脚本是有意不推送，还是遗漏？
