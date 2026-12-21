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

论文钉住的 Dice 提交 `ea22a2a` 与当前尖端 `44115c7` 之间删除、改名了 150 余个文件，但论文读取的 `results/four_models_72/matched.csv`、`paired.csv`、`comparison.csv` 没有变化：用两个提交分别重建论文数据，输出逐字节相同（E-M03）。

### 2.2 分支清单

本地与远端 6 个分支一一对应，SHA 相同，均无领先、落后或分叉；没有只在本地或只在远端出现的分支。

| 分支 | SHA（远端 = 本地） | 相对 `main` 的 merge-base | 独有提交 / 文件数 | 最近相关提交 | 用途（按内容识别） | 实验产物 | 检查深度 |
|---|---|---|---|---|---|---|---|
| `main` | `7367420f…` | — | 7 / 24 | 12-20 21:58 `Update .gitignore`；12-20 20:58 `Updated many`（报告草稿第 2 版） | README（Proposal 文本）与 `Report/` 论文草稿 | 无逐样本数据；只有 7 张图 PDF 和 2 个表格片段 | 全部文本逐文件阅读；表格与正文数字全部回溯 |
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

