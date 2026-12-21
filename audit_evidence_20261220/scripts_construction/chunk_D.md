
---

## 1. Proposal 与计划的承诺清单(Task 1 与全项目共用部分)

### 1.0 可得文档与时间顺序【直接观察】

| 文档 | 引入/日期证据 | 说明 |
|---|---|---|
| 原始 Proposal:`proposal/final_proposal.md`、`proposal/proposal_draft.md`、`WebPPL期末项目方案报告.pdf`(均位于 task1-textbook 的上一级目录) | 仅被 `PLAN.md:5` 引用 | **不在仓库任何分支**(`git log --all --name-only` 中无 proposal/方案 文件;唯一含 "proposal" 的是 `liars-dice/scripts/proposal_metrics.py` 等代码)。因此原始 Proposal 的原文**无法核对**;以下以根 README 为最接近文本。 |
| 根 `README.md` §2 "Expected Outcomes"(:14-34) | 提交 `7a02451`/`0b162a2`,2026-12-03 17:55–17:56;此后未改 | 目前最接近 Proposal 的全项目承诺。注意其提交日(12-03)晚于 Task 1 的多数构建决定(11/15–12/01)。 |
| `docs/PLAN.md` | 文内 "2026-11-15 起草,随进展更新";git 中 12-05 一次性提交 | 含 RQ1–RQ4、E1–E4 定义、指标、时间表、§11 已定/未定事项(最后更新到 12/05)。**文档逐次修订的历史 git 中不可见**,只能靠文内日期标注。 |
| `docs/CONSTRUCTION_PLAN.md` | 同上(11-15 起草,记录到 12/05) | 出题决定与进度日志 |
| `docs/SEED_CONSTRUCTION.md`、`docs/PROBLEM_CONSTRUCTION.md` | 12-05 提交 | "只写最终做法" 的整理稿 |
| `docs/EXPERIMENTS.md` | "12/05 起" | 实验流水 |
| `docs/E1_REPORT.md` | 12/05 | 结果与 "后续实验计划"(§12) |
| `task1-textbook/README.md` | 12-05 提交(.gitignore 注 "Yibo, 2026-12-06") | 英文概述 + "Possible next experiments" |
| 报告草稿 `wt_main/Report/sections/*.tex` | main `ac14e23`–`7367420`,12-20 | 最终声明 |

**实验编号**(`PLAN.md:207-212`):E1 主比较;E2 难度扫描;E3 错误分析(全部失败案例人工标注);E4 污染检查(原题/改写版/改数字版)。另:Python 对照、WebPPL+坑点速查表消融(`PLAN.md:200-203`),采样档 S(选做,`PLAN.md:84,109`),题面自然程度(口语版,`PLAN.md:60`)。

### 1.1 承诺逐项表

判定只针对 Task 1 与共用部分。"实现证据"=代码/数据是否存在;"执行证据"=是否有运行结果。

| # | 项 | 原文短摘与出处 | 性质 | 实现证据 | 执行与结果证据 | 初步判定及依据 |
|---|---|---|---|---|---|---|
| A1 | 自动化 benchmark + 评测管线 | "We will deliver an automated benchmark and evaluation pipeline with two task families"(根 README:16) | 必做 | `bench/`、`build_problems/`、`schemeB-pilot/run_b.py`、`summarize_b.py` | `results/e1/` 7,679 个结果文件 | **完成**(Task 1 部分) |
| A2 | Task 1 题源:easy tier 来自 PMC;hard tier 来自 agentmodels、problang、MacKay、Koller & Friedman、Grinstead & Snell、Blitzstein & Hwang | 根 README:18-20 | 必做 | 实际来源:probmods 21、G&S 17、forestdb 12、problang 11、agentmodels 9、bnlearn 7(`seeds.csv`) | — | **部分**:MacKay、K&F、Blitzstein & Hwang **未使用**("proposal 里引用了,但还没下载" `PLAN.md:145`;"计划中但还没下载" `:408`);forestdb、bnlearn 是 README 未列的**新增**来源。报告 benchmark.tex:18 如实只列实际 6 个来源。 |
| A3 | 覆盖 nested agents / large computations / random processes | 根 README:20 | 必做 | 类别 nested 70 / compute 58 / process 26 | E1 按类别结果(E1_REPORT §5) | **完成** |
| A4 | Difficulty knobs 显示两种做法如何随规模变化 | "Difficulty knobs (number of variables, recursion depth) show how each approach scales"(根 README:20-21);RQ2 "有没有交叉点"(`PLAN.md:16`) | 必做 | E2 sweep 11 题已构建并冻结(§2.8);36 个 seed 有 T3/T4 两个大小 | E2 **未运行**;仅有 T3 vs T4 的两点比较 | **部分/主体未完成**:难度扫描曲线与 "交叉点" 没有数据;报告 appendix.tex:236 如实写 "not run"。 |
| A5 | 每个参考答案由独立 Python 解核对 | 根 README:21;`PLAN.md:262,289` | 必做 | `verify/` 165 个;`answers/` 165 个 status ok | 我全量复算 TV<1.6e-12(§2.5) | **完成(有保留)**:main+sweep 165 题成立;约 31% 的 main 题 Python 解是浮点而非精确分数;两份程序同一作者同一事实表;E4 的 44 题没有 Python 解(用教材代码/公式/参考程序)。 |
| A6 | 模型:Claude、GPT、Gemini、DeepSeek、Qwen、GLM "among others",thinking off/on | 根 README:29-30;`PLAN.md:149-160` | 必做 | `pilot/models.json` 12 个设置 | 完整:Claude/GPT/DeepSeek/GLM × off/on(各 724 个文件);Gemini、Qwen 仅 off 完整;gemini-think 295/724(仅 direct)、qwen-think 144/724(仅 direct) | **部分**:6 家中 4 家完整;"among others" 无。决定见 `PLAN.md:384-387`(12/05,预算线与超时)。 |
| A7 | 两种做法:direct;WebPPL + run-error feedback | 根 README:30;`PLAN.md:200-201` | 必做 | `run_b.py` | E1 | **完成** |
| A8 | Python control | "plus a Python control"(根 README:30-31);RQ4(`PLAN.md:18`);`PLAN.md:202` | 必做(Proposal)→ **推迟** | 无代码("Python 对照组还没有" `PLAN.md:298`) | 无 | **未完成(明确推迟)**:"Python 对照和坑点速查表的消融等 E1 全部做完再考虑(12/03)"(`PLAN.md:382`);E1_REPORT:508 列为待定;报告 discussion.tex:17 承认 "without a Python control"。注意推迟决定(12/03)与 README 承诺(12/03 提交)同日。 |
| A9 | WebPPL + 坑点速查表消融 | `PLAN.md:18,203` "消融,可以只在部分题上跑" | 可选/消融 → 推迟 | 无 | 无 | **未完成(推迟)**,同 A8 |
| A10 | RQ4:低资源语言 vs 形式化能力 | `PLAN.md:18`;§9 "报告里明确用 Python 对照和速查表消融来支撑 '低资源语言' 这个说法"(`:345`) | 必做 | — | 只有报错反馈一项 | **未完成**:无 Python 对照/速查表;但报告 introduction.tex:13 仍称 WebPPL 为 "a low-resource language"(引文支撑,非本项目实验),演示稿称 "there is very little WebPPL code online, so models have not seen much of it"(无项目内证据)。 |
| A11 | 指标:execution success rate | 根 README:31;`PLAN.md:283` | 必做 | `summarize_b.py` | summary.md "Calls until success";报告 "Runs" 列 | **完成** |
| A12 | 指标:probabilistic accuracy (TVD) | 根 README:31;`PLAN.md:281` "整个分布的总变差距离 < 0.001 算对,同时按关键概率判分" | 必做 | `pilot/grader.py`;结果 JSON `grade.tv` | summary.md "whole-distribution pass";EXPERIMENTS §10 括号内给出分布正确率 | **部分**:TVD 判分已实现并在内部文档报告;最终报告对 textbook 只用关键概率(appendix.tex:50),未报告 TVD 结果。 |
| A13 | 指标:semantic correctness / 静默错误 | 根 README:31-32;`PLAN.md:283` "能运行但答错的比例(静默错误,作为主要指标之一)" | 必做 | 结果 JSON 状态 | E1_REPORT §7.2 "跑起来但分布错" 各设置计数 | **完成(自动分类层面)** |
| A14 | 指标:decision quality (accuracy, regret) | 根 README:32 | 游戏任务 | — | — | 不适用于 Task 1(不判定) |
| A15 | 指标:cost (tokens, latency) | 根 README:32;`PLAN.md:286,294-333` | 必做 | `pilot/costs.py`、`prices.json`、`costs.csv` | summary.md Cost 节;E1_REPORT §9(费用、token、用时) | **完成**(用时在 E1_REPORT;报告正文主要给 token 比) |
| A16 | 失败分析:区分 modeling 与 WebPPL 错误 | 根 README:32-33;RQ3(`PLAN.md:17`);E3 "全部失败案例人工标注"(`:211`) | 必做 | 自动分类(never ran / wrong distribution / format / truncated / no number) | E1_REPORT §7 | **部分**:只有自动分类;"全部失败案例人工标注" **未做**(E1_REPORT:501-506 列为后续;原定 12/07–12/13)。 |
| A17 | 种子规模 100–200 | `PLAN.md:55` "原定 100–200 个";`CONSTRUCTION_PLAN.md:9` | 必做 → **改范围** | 77 | — | **已改范围(有记录)**:11/16、11/21 定为 87→77,理由 `PLAN.md:54-57`。 |
| A18 | 实例数 | `PLAN.md:63-64`:约 170–190 → 11/30 改为 77×2=154 + E4 44 + E2 20–30 + 口语版 20 ≈ 240 | 必做 | 154 + 11 + 44 = 209 | — | **部分**:主实验 154 完成;E2 11(计划 20–30);口语版 0。 |
| A19 | E1 主比较 | `PLAN.md:209` | 必做 | ✓ | ✓ | **完成**(4 家完整) |
| A20 | E2 难度扫描 | `PLAN.md:61,210`;"每类挑 1 个种子…共 6 个大小"(`CONSTRUCTION_PLAN.md:348`) | 必做 → 推迟 | 11 题 | 无结果 | **未完成(已构建未运行)**:"先不做,等 Yibo 说开始(12/05)"(`PLAN.md:389`) |
| A21 | E3 错误分析 | `PLAN.md:211` | 必做 | — | 仅自动分类 | **部分/未完成**(见 A16) |
| A22 | E4 污染检查 | `PLAN.md:36-42,59,212` | 必做 → 推迟 | 44 题 | 无结果 | **未完成(已构建未运行)** |
| A23 | 题面自然程度(口语版约 20 题) | `PLAN.md:60` "之后再做(11/22)";§9 `:343` | 可选/后做 | 无(题库无此 variant) | 无 | **未完成** |
| A24 | 采样档 S | `PLAN.md:84,109` "选做…E1–E4 全部完成之前不做" | 可选 | 无 | 无 | **未做(按规则不触发)** |
| A25 | 采样次数:T3/T4 每题 3 次,T1/T2 1 次 | `PLAN.md:216` | 必做 | `--samples-by-tier` | 362 = 26+24+180+132 | **完成** |
| A26 | 判分:direct 相对 2%(下限 0.0005) | `PLAN.md:282` | 必做 | `run_b.py` | ✓ | **完成** |
| A27 | 容差敏感性分析(相对 1%、5%、绝对 0.01) | `PLAN.md:282`;§9 `:342` | 必做 | 未见(summary.md 各节标题、E1_REPORT 全文无此分析) | 无 | **未完成(证据:未找到)**。报告 appendix "Scoring sensitivity" 只讨论游戏任务的 1e-6 容差。 |
| A28 | 统计:按种子 bootstrap CI | `PLAN.md:287` | 必做 | **仓库中找不到实现代码**(Yibo 分支 `git grep -i bootstrap` 只命中 docs;main 无 `scripts/`) | 数值见 EXPERIMENTS §9-10、E1_REPORT、报告表 | **结果已报告,但代码证据缺失**(另见 §4-K) |
| A29 | 统计:配对检验 McNemar | `PLAN.md:287` | 必做 | 无 | 无 | **未完成**(E1_REPORT:506 "统计上补配对检验(McNemar)" 列为后续) |
| A30 | 题库有效性:变异程序检验判分器(删观测、漏 mem、干预当观测) | `PLAN.md:290` | 必做 | 在 `pilot/`、`schemeB-pilot/` 的 .py/.md 中搜 mutant/mutation/intervention 无命中 | 无 | **证据不足/未见** |
| A31 | 对照检查一次通过比例 | `PLAN.md:263,291`;§9 `:337` | 必做 | check 记录 | 157/165 story、156/165 factcheck(§2.6 复算) | **完成** |
| A32 | 强模型一致给出另一答案的题复查歧义 | `PLAN.md:292` | 必做 | — | — | **未完成**(E1_REPORT:505 列为后续) |
| A33 | 循环评测:去掉自家题后的准确率 | `PLAN.md:338-339`;`CONSTRUCTION_PLAN.md:384` | 必做 | writer 数据齐全 | E1_REPORT §10 表(≤1.9pp) | **完成(数值由另一审计人复核;代码缺失同 A28)** |
| A34 | "写手家族 × 作答家族" 交互效应 | `CONSTRUCTION_PLAN.md:385`;`PROBLEM_CONSTRUCTION.md:280` | 必做 | — | 未见报告 | **未完成/证据不足** |
| A35 | 报告出题流程里用到 Claude 的环节 | `CONSTRUCTION_PLAN.md:386` "报告里如实说明" | 必做 | — | appendix.tex:226 只写 "Claude wrote a structured fact list";checklist.tex:219 写 LLM "write the textbook problem texts … and to cross-check them; every answer is computed by exact programs, not by an LLM" | **部分**:未披露参考程序/Python 解/选种资格审核/去重判断/放大决定均由 Claude 完成;benchmark.tex:6 甚至称参考程序 "hand-written"。 |
| A36 | 分档阈值在跑模型前定死 | `PLAN.md:103`;§9 `:347` | 必做 | `config.json` t4_line=300(11/24) | 154 题 0 例违反 | **完成(有保留)**:阈值锚定 pilot T4(§2.4);pilot 用过两家被测模型的同一 model ID(§2.9)。 |
| A37 | 不因模型做错而删题 | `CONSTRUCTION_PLAN.md:26` | 规则 | — | 未见违反 | **遵守(在可见证据范围内)** |
| A38 | 盲解 + 组员人工裁决(`adjudication.csv`) | `CONSTRUCTION_PLAN.md:390-402` | 原计划 → **取消** | — | — | **已取消**:"原定的盲解和组员裁决取消"(`CONSTRUCTION_PLAN.md:25`,11/22);"Task 1 由 Yibo Yu 一人负责,全部处理由 AI 自动完成"(`PLAN.md:364`)。后果:**出题流程内没有任何人工或模型的独立解题验证环节**。 |
| A39 | 正式跑前用约 10% 的题试跑估费 | `PLAN.md:331` | 必做 | — | 试跑只用 2 题(S11、S60-2,1.3%;`EXPERIMENTS.md:31`),结果未入库 | **部分/偏离** |
| A40 | 预算 80% 停下再决定 | `PLAN.md:332` | 规则 | `budget_monitor.py`($50/家) | Gemini think 被停(`EXPERIMENTS.md:171`) | **完成(以另一形式)** |
| A41 | 报告种子数同时报告模型族数 | `PLAN.md:254,348` | 必做 | `problems.json` `family`:main 77 个不同值 | 报告只写 77 seeds | **基本满足**(每 seed 一个 family,77=77) |
| A42 | (可选)续写探针;(可选)题面加干扰 | `PLAN.md:349-350` | 可选 | 无 | 无 | 未做 |
| A43 | 时间表:12/07–12/13 做 E2–E4 与错误标注 | `PLAN.md:359`;E1_REPORT:512 | 计划 | — | 12/05 之后 Yibo 分支无 Task 1 提交(仅 12-20 的 presentation) | **未执行** |
| N1 | 【新增】每 seed 两个实例(77×2) | `PLAN.md:64`(11/30) | 新增 | ✓ | ✓ | 完成 |
| N2 | 【新增】收敛规则(12/01)、不能靠猜(12/04)、bnlearn 无效观察(12/04) | `CONSTRUCTION_PLAN.md:491,509,511` | 新增(冻结前) | `guesses.py` 等 | 12/01 改 6 个第一实例 + 8 个第二实例;12/04 改 14 题 | 完成;均在 E1 前 |
| N3 | 【新增】两种做法一致性分析("agree → correct") | E1_REPORT §8;appendix.tex:130-150 | 新增分析 | 代码未见 | 表 `tab:agreement` | 结果已报告(代码缺失) |
| N4 | 【新增】12/05 的 16 题返回值更正与本地重判分 | `EXPERIMENTS.md:292-364` | 事后更正 | `fix_names_1205.py`、`regrade_1205.py` | 369 个结果文件带 `regraded_1205` | 完成并披露 |

**游戏部分(只摘录,不判定)**:根 README:23-27 "Liar's Dice, Texas Hold'em and Japanese Mahjong … Small pilots will assess difficulty, data availability and whether exact reference answers are feasible; we then build several dozen tasks on the most promising game(s). Each task is a decision from a game position, with an exact answer under a stated opponent model, against non-adversarial and adversarial (bluffing) opponents. For large positions we also compare approximate inference methods." 以及 :29-33 的共用指标(decision quality: accuracy, regret)。

---

## 3. 展示材料(`presentation/`)

来源:`WebPPL_final_presentation.pptx`(12 张,zipfile 解析 `ppt/slides/slide*.xml` 与 `notesSlide*.xml`;脚本 `pptx_text.py`,输出 `scripts_construction/pptx_text_out.txt`)、`template_dataset_and_results.pptx`(2 张,内容同 slide 4、7)、`speech_script.md`、`README.md`。PDF 未解析(本机无 pdf 库)。【直接观察】

### 3.1 完成状态
- `presentation/README.md:14-27`:slide 5、6(Liar's Dice / Hold'em 数据集)、8、9(对应结果)、10(Conclusion)为 **empty**;slide 11 "table waits for new runs"。pptx 中这些页确实只有标题(slide 11 有空表头 "Model / Direct / WebPPL")。`speech_script.md:44,58,66` "Not written yet"、"[Results: to be written after the new runs.]"。**即截至 `26837bb`(12-20 18:32)该分支上的展示稿未完成;结论页为空。**

### 3.2 数字与主张清单(供与数据对照)

| 位置 | 主张/数字 | 与报告草稿/文档/实测对照 |
|---|---|---|
| slide 3 | Liar's Dice 例:5 个隐藏骰子,bid 概率 10%/40%/80%/100%(对应 0/1/2/3+ 个 6),"Exact answer: 0.4495" | 我手算:Σ_k C(5,k)(1/6)^k(5/6)^(5−k)·L(k) 归一后 P(k≥2)=0.16409/0.36503=**0.4495** ✓;与 appendix.tex:331 的 0.4495 一致 |
| slide 3 代码 | `condition(flip(pBid))` 的 5 行程序 | 示意程序,非模型输出(讲稿称 "the model writes this program") |
| notes 3 / script:24 | "there is very little WebPPL code online, so models have not seen much of it" | **无项目内证据**(Python 对照未做,A10) |
| notes 3 / script:32 | "the model can try again, up to three times" | 实际是最多 3 个程序 = 首次 + 2 次重试(`PLAN.md:285`;protocol.tex:17 "at most twice");措辞易被理解为 3 次重试 |
| slide 4 | "77 seed problems from 6 public sources";"Each seed becomes 2 new problems: 154 in total" | ✓(§2.1) |
| slide 4 | "New story and new numbers, **nothing to memorize**" | 过强:E4 未运行;报告 discussion.tex:20 自己写 "reduce but do not eliminate contamination" |
| slide 4 | "A short story that asks for one number" | ✓(其中 19 题的数是期望值而非概率) |
| slide 4 / notes | "Exact reference answer, checked by two programs";"checked by two independent programs" | 见 §2.5:两份程序同一作者、同一事实表;约 31% 的 Python 解为浮点 |
| slide 4 例题 | Maya 考试题(0.55、0.95、0.85/0.3、0.75/0.25) | = S11 题面;slide 把 "If the exam is unfair, her probability of passing is 0.75 if she did the homework and 0.25 if she did not" 缩写为 "it is 0.75 and 0.25"(非逐字) |
| notes 4 | "We picked 77 problems";"The problems come in four sizes";"an answer is correct if it is within two percent" | "picked":实为规则抽取 155 + Claude 资格审核留 77(§2.4);"four sizes":T1/T2 按结构而非大小分;2% 另有 0.0005 绝对下限 |
| slide 7 表 | Claude 70.2/91.2(off)、90.6/96.4(on);GPT 37.0/84.5、89.5/98.3;DeepSeek 60.8/56.6、82.9/92.3;GLM 33.4/55.8、71.8/86.5 | 与 appendix.tex:78-85、E1_REPORT §3、task1 README:30-37 逐格一致;数值复算属另一审计人 |
| slide 7 | "WebPPL is more accurate in 7 of 8 settings" | 按点估计 ✓(DeepSeek off 为例外);报告中 DeepSeek off 区间含 0 |
| slide 7 | "Thinking off: up to +48 points";"Thinking on: +6 to +15 points" | 对应 +47.5(GPT off)与 +5.8…+14.6 ✓(四舍五入) |
| notes 7 | "Claude Sonnet and GPT score in the fifties. DeepSeek and GLM score in the thirties. GLM-5.2 itself is not on the leaderboard, so we use the score of GLM-5.3" | 与 `PLAN.md:155-159`、protocol.tex:6 一致(AA 指数为外部数据,我未联网核实) |
| notes 7 | DeepSeek off:"more than half of its answers had a program that failed to run at least once" | E1_REPORT:273 记 206/362=57% ✓(未复算) |
| notes 11 | "The same model plays both sides… After 200 hands, we still cannot tell who is better."(Hold'em 六人桌) | 游戏部分,未核对;结果表为空 |

### 3.3 与报告草稿/文档不一致或值得注意之处
1. 展示稿 "nothing to memorize" vs 报告 "do not eliminate contamination"(强度不一致)。
2. 展示稿 "up to three times" vs 报告 "at most twice"(重试次数表述)。
3. 置信区间数值在不同文档间有小差异(不同 bootstrap 运行):如 Claude off `+21.0 [+13.0, +29.5]`(E1_REPORT:88、task1 README:30)vs 报告 `[13.2, 29.4]`(appendix.tex:78);Claude on `[+1.3, +11.1]` vs `[1.2, 11.2]`;GPT off `[+37.4,+57.3]` vs `[37.2, 57.3]`;DeepSeek off `[−13.6,+5.9]` vs `[−13.7, 5.5]`;GLM off `[+13.0,+32.1]` vs `[12.6, 31.9]`。点估计一致。说明 bootstrap 未固定随机种子或实现不同;生成代码不在仓库(A28)。
4. 展示稿未提 16 题事后更正、Gemini/Qwen 未完成、E2/E4 未运行(README 规定细节留给报告)。
