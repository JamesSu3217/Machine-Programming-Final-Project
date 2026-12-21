### 4.4 Texas Hold'em（`fengyu/poker-baseline`）

#### 4.4.1 运行台账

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

#### 4.4.2 关键数字复算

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

#### 4.4.3 证据断点

报告结论 → 本机脚本 → `cases.csv` / `attempts.csv`（已推送，脱敏后的评分表）→ **断点** → `poker/runs/full-v3`、`poker/runs/styles-v1`（原始回复、提取的程序、journal、反馈诊断、语义探针诊断、花费账本、时间戳；被 `poker/.gitignore` 的 `runs/` 忽略，团队文档明确不发布）。另有：

- P01（48 trial）和 S00（64 trial）两块 pilot 板的结果未导出；v1、v2 协议在 P01 上的试跑只在文档里描述。
- `Datasets/PokerBench/*.csv` 被根 `.gitignore` 忽略，“牌面取自 PokerBench 测试集”只有 `source_row` 行号和文档里的文件 SHA-256 作证，无法核对。
- 参考程序 `reference.wppl` 与 Python oracle 的一致性只有文字声明，没有日志。

#### 4.4.4 需要修正或补充披露的表述

1. **DeepSeek river 的归因（results.tex:16）**。原文说 DeepSeek 掉分是“because many of its programs never run”，并举 river 45→26。该单元 19 个失败里 **13 个是跑通但分布错，只有 6 个始终没跑起来**（`cases.csv`：`pass` 26、`wrong_distribution` 13、`runtime` 6；E-X06）。two-street 上才是以跑不起来为主（8 对 2）。
2. **two-street +14.1pp**。数字正确且已标注 exploratory，但还应说明：净 +9 题 = GPT +13、GLM +6、**DeepSeek −10**；首次尝试口径下 WebPPL 34 < Direct 36，优势来自修复；TVD 容差放到 0.02 时差距缩到 +4 题，0.05 时反转为 −3（E-H06）；同一组的 call/fold 决策 Direct 更高（52/64 对 47/64）；独立单位只有 8 块按参考答案差异挑出的板。
3. **Hold'em 协议与正文描述的差异未列入 `tab:protocol`**：（a）修复反馈是白名单脱敏后的诊断（`plan.py:104–134`、`v3.py:100–110`），不是 protocol.tex:17 所写的原始报错；（b）Direct 要求三个概率各写至少 8 位小数（`v3.py:27–29`）；（c）WebPPL 一侧由 harness 直接注入 `hands` 数组，模型不用抄表（`v3.py:38–40, 88–97`）。它们不影响 Hold'em 内部的配对比较，但影响跨任务比较修复成功率，也使“Both methods receive the same problem text”在 Hold'em 上只对题面成立。
4. **规则文字与标签不一致**。规则写“trips or better”，表格和 `hands` 里的 category 是 `trips`、`straight`、`flush`、`full house` 等。按字面查表的程序会静默算错：supplement 的 7 个静默错误中有 5 个与“未识别标签落空”的假设数值吻合到 1e-7（E-H07）。报告把其中 Claude 的 2 个归为“omitted a case”，但没有提示题面自身的歧义。
5. **pilot 板数量**。appendix.tex:260 写“One further board”，实际是 P01 和 S00 两块（`plan.py:69`）。
6. **成本**。checklist.tex:117 只给了 Textbook 和 Dice 的花费，没有 Hold'em；公开数据只有 token 数（评测部分合计 2,884,916）。
