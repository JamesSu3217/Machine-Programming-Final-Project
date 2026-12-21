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
