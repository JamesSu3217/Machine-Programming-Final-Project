# Liar's Dice 分支只读审计证据(evidence_dice.md)

审计对象:`liars-dice/initial-baseline` @ `44115c784963abe564ce44556a786b5b0292860c`(检出 `wt_dice\liars-dice\`),对照报告草稿 main @ `7367420`(`wt_main\Report\`)。
审计脚本目录:`scratchpad\audit\scripts_dice\`(`oracle_indep.py, recompute.py, crosscheck.py, ...`,输出 `*_out.txt, dice_cells.csv, dice_trials.csv, oracle_indep.json`)。
标注:【直接观察】=读到的文件内容;【独立复算】=审计脚本算出;【推断】=由证据推出但未直接验证;【无法判断】。
未做的事:未联网、未调用任何 API、未 `npm install`、未运行 WebPPL(本机未安装 webppl 依赖,见 §4.3)、未修改 wt_* / mirror.git。

> 进度标记:§0–§10 均已写入(分两批落盘)。

---

## 0. 结论速览(随审计更新,最终版见文末 §10)

- `full_results.tex` Liar's Dice 8 行的全部数字(n/Direct/First/Final/Runs/Recovered/Δ/CI/Tokens)由 `results/four_models_72/matched.csv` 逐题复算 **全部一致**;CI 用仓库内同一算法和种子(`compare72.paired`, `random.Random(72)`)可逐位复现。
- 72 题 oracle:审计者自写的穷举(Fractions,6^n 有序骰面 × 类型)与 `dataset/answers.jsonl` 的 `posterior_exact` **72/72 字符串级一致**。
- 发现 1 处数字不自洽(低严重度):results.tex L72–73 的 "107 of 576 programs run and are wrong … 72 of the 107";按报告自己的主判分口径(τ)应为 **106**(详见 §3.4)。
- results.tex / appendix / figA1 中其余 Liar's Dice 数字(family 合并数、决策数、degenerate 数、GLM 触顶、Claude misattribution 计数、pilot 表、费用)复算全部一致(§3、§3.5)。
- 6 个结果目录之间全量逐行交叉比对 0 冲突;结果 CSV 自入库后从未被改写;被删除的 pilot/中间结果与最终表对应行 0 差异(§5.4、§7)。
- 主要问题不在数字,而在披露与可复现性:题目家族的结果驱动式设计未在报告披露(§4.4);原始响应/程序源码与报告制表脚本不在仓库(§8);misattribution 结论的证据层级与独立性(§6)。完整清单见 §10。

机器可读交付:`scripts_dice/dice_cells.csv`(8 行:model, thinking, n, direct_correct, first_correct, final_correct, first_ran, fed_back, recovered, repair_calls, never_ran, ran_wrong[τ 口径,合计 106], degenerate, …, direct/webppl_decision_correct, direct/webppl_tokens_total, token_ratio, delta_pp, 三组 CI)与 `scripts_dice/dice_trials.csv`(576 行 = 4 模型 × 2 设置 × 72 题,每行含 Direct 与 WebPPL 两侧:question_id, position_id, family, policy, oracle, direct_pred/correct/status/stop/tokens, webppl_first_status/first_pred/first_correct, webppl_final_pred/correct/status, repairs, tokens, source)。注:首次程序未能运行时才会 repair,故 `webppl_first_pred` 在 `repairs>0` 时为空、否则等于最终预测(原始数据未单独记录首次预测)。

---

## 1. 材料与粒度

【直接观察】逐题记录的权威文件是 `results/four_models_72/matched.csv`:1152 行 = 4 模型 × {Off,On} × {Direct, Original WebPPL} × 72 题,每行一个 trial(WebPPL 行已把最多 3 次 attempt 汇总:`first`=首次程序是否正确、`correct`=最终是否正确、`first_status`/`status`=首次/最终 grader 状态、`repairs`=反馈调用次数、`input/output/total`=全部 attempt 的 token 和)。列:`model,setting,method,number,case,source,position,tier,target,prediction,first,correct,first_status,status,first_valid,repaired,repairs,recovered,repair_tokens,repair_cost,currency,input,output,cached,total,cost,stop,thinking`。
【独立复算】(`recompute.py`)1152 行、键 (model,setting,method,case) 唯一、16 组各 72 行。

attempt 粒度只有三份:`results/deepseek_72/attempts.csv`(339 次调用)、`results/glm_off_72/attempts.csv`(211)、`results/glm_on_webppl_72/attempts.csv`(80)。Claude 与 GPT 没有 attempt 级 CSV(Claude 无 repair;GPT Off 有 3 次 repair 调用,仅在 trial 行的 `repairs/repair_tokens` 中体现)。

**仓库中不存在**:任何模型的原始响应文本、生成的 WebPPL 源码、请求体缓存。它们在 `runs/`(被 `liars-dice/.gitignore` 第 17 行 `runs/` 忽略)。README.md 末段:"Raw responses, credentials and local caches stay outside Git."【直接观察】。因此所有"prediction → 分数"的环节可复算,但"响应文本 → prediction"(答案抽取、程序执行)**无法**由仓库独立复核。

---

## 2. `full_results.tex` Liar's Dice 8 行逐项核对

输入:`results/four_models_72/matched.csv`;target 用审计者自算 oracle(`oracle_indep.json`),判分 `|pred−target| ≤ max(0.0005, 0.02·target)`,缺失预测计错;脚本 `scripts_dice/recompute.py`,输出 `recompute_out.txt`、`dice_cells.csv`。
定义:Direct=Direct 正确数/72;First=WebPPL `first` 之和/72;Final=WebPPL 最终正确/72;Runs=`first_status ∉ {syntax_error,runtime_error,no_model,timeout,no_code,format_mismatch}` 的首个程序数/72;Recovered=x/y,y=`repairs>0` 的 trial 数,x=其中最终正确数;Δ=Final−Direct(pp);Tokens=WebPPL total 之和 / Direct total 之和。

| Model | Think | 报告 Direct/First/Final/Runs | 复算(计数) | Recovered 报告→复算 | Δ[CI] 报告 | Δ[CI] 复算(同算法同种子) | Tokens 报告→复算 | 一致 |
|---|---|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | off | 48.6/93.1/93.1/100.0 | 35/67/67/72 → 48.6/93.1/93.1/100.0 | --- → 0/0 | +44.4 [24.1, 66.7] | +44.44 [24.14, 66.67] | 0.89 → 0.8878 | ✓ |
| | on | 95.8/88.9/88.9/100.0 | 69/64/64/72 | --- → 0/0 | −6.9 [−15.4, 1.5] | −6.94 [−15.38, 1.47] | 0.27 → 0.2689 | ✓ |
| GPT-6.1 Terra | off | 15.3/43.1/44.4/97.2 | 11/31/32/70 | 1/2 → 1/2 | +29.2 [13.4, 44.3] | +29.17 [13.43, 44.30] | 1.98 → 1.9794 | ✓ |
| | on | 93.1/98.6/98.6/100.0 | 67/71/71/72 | --- → 0/0 | +5.6 [0.0, 12.3] | +5.56 [0.00, 12.33] | 0.48 → 0.4830 | ✓ |
| DeepSeek V4.1 Flash | off | 38.9/51.4/65.3/65.3 | 28/37/47/47 | 10/25 → 10/25 | +26.4 [8.1, 47.0] | +26.39 [8.11, 46.97] | 0.60 → 0.6030 | ✓ |
| | on | 98.6/83.3/98.6/84.7 | 71/60/71/61 | 11/11 → 11/11 | +0.0 [−4.2, 3.7] | 0.00 [−4.23, 3.66] | 0.40 → 0.3969 | ✓ |
| GLM-5.2 | off | 22.2/25.0/37.5/48.6 | 16/18/27/35 | 9/37 → 9/37 | +15.3 [0.0, 30.0] | +15.28 [0.00, 30.00] | 0.78 → 0.7786 | ✓ |
| | on | 72.2/69.4/77.8/88.9 | 52/50/56/64 | 6/8 → 6/8 | +5.6 [−6.6, 19.4] | +5.56 [−6.58, 19.40] | 0.21 → 0.2103 | ✓ |

【独立复算】全部 8 行、每个单元格差值为 0(四舍五入到报告精度后)。

### 2.1 Bootstrap CI

- 原 CI 代码**在仓库内**:`ldice/textbook/compare72.py` L126–146 `paired()`。按 `position` 聚类(dict 插入序=题号序),每个 cluster 记 `(Σ(web_correct−direct_correct), cluster_size)`;`rng=random.Random(72)`;10,000 次 `rng.choices(units,k=34)`;统计量 = `100·Σchanges/Σsizes`(比率估计,分母随重抽样变化);排序后取 `diffs[250]`、`diffs[9749]`。`four_models.py` L88 对 GLM 复用同一函数。【直接观察】
- 34 个 position 的定义:`dataset/cases.jsonl` 的 `position_id`(同一局面下的策略变体/配对题共享)。【独立复算】72 题恰有 34 个不同 `position_id`(`recompute.py` 输出 `positions 34`)。
- 【独立复算】(a) 同算法同种子:8 个 cell 的上下界与 `results/four_models_72/paired.csv` **逐位相同**。(b) 审计者换种子(20261220)重跑同一算法:端点差 ≤0.6pp(最大差:GLM off 上界 30.56 vs 30.00;Claude off [24.36, 66.22] vs [24.14, 66.67]),属 Monte-Carlo 误差。(c) 改用固定分母 72 的估计量:Claude off [26.4, 61.1]、DeepSeek off [8.3, 43.1]、GLM off [0.0, 27.8]、GLM on [−6.9, 18.1]——与报告区间有 ≤5.6pp 的差异,来自估计量定义(比率 vs 固定分母),非错误;报告正文未说明采用比率估计。
- 注意:GLM off 的下界与 GPT on 的下界都**恰为 0.0**(区间不严格排除 0)。报告 Fig.3 caption "A marker is blue or orange only if its interval excludes zero" 与 introduction "favors WebPPL in 8 of 16 cells" 的计数取决于 0.0 是否算"排除";按严格排除,Dice 贡献:off 3 个(Claude/GPT/DeepSeek)、on 0 个。【独立复算 + 推断】

---

## 3. results.tex / abstract / introduction / discussion 中 Liar's Dice 数字逐项

输入与脚本同 §2。

| # | 报告位置与声明 | 复算 | 一致 |
|---|---|---|---|
| 3.1 | results.tex L14 "by 15–44 pp for the four models on Liar's Dice"(off) | Δ off = 44.44 / 29.17 / 26.39 / 15.28 | ✓ |
| 3.2 | L20 "from −6.9 pp (Claude, CI [−15.4, 1.5]) to +5.6 pp (GPT and GLM)"(on) | −6.94 / +5.56 / 0.00 / +5.56 | ✓ |
| 3.3 | L39 T1–T4 pooled:direct 80、programs 73 of 120(off);118、109(on) | off 80 / 73(first 59);on 118 / 109(first 102);n=30×4=120 | ✓ |
| 3.3b | L41–42 组合家族:off direct 10/168 vs WebPPL 100;on 141 vs 153,"0.23 times the tokens" | off 10 / 100;on 141 / 153;on token 比 910,916 / 3,923,545 = 0.2322 | ✓ |
| 3.3c | L43 "other three models answer 37–42 of these 42 questions directly, but GLM answers only 22 and hits the 64,000-token limit on 15" | Claude 40、GPT 37、DeepSeek 42、GLM 22;GLM On Direct `stop=length` 15 行,全部 `output=64000`、`thinking=63998`、无预测;15 题全在组合家族(sensor 6, dual 6, nested 2, joint 1) | ✓ |
| 3.3d | L44 "WebPPL answers 9 of those 15 correctly" | 9 | ✓ |
| 3.4 | L72 "107 of 576 programs run and are wrong, against 35 that never run" | 按报告主口径(τ):最终正确 435、运行但错 **106**、从未运行 35(435+106+35=576)。若按 grader 的分布状态 `status=wrong_distribution` 计数则为 107,但其中 1 个 trial(DeepSeek Off Q66 `E48_dual_3_1`,pred 0.70559 vs target 0.69883,误差 0.00676 ≤ τ=0.01398)在准确率里**被计为正确**(DeepSeek off Final 47/72 含它)。435+107+35=577≠576 | ✗(差 1) |
| 3.5 | L73 "72 of the 107 return exactly 0 or 1" | 恰为 0.0 或 1.0 的错误程序 72 个(GPT off 39、GLM off 16、GLM on 14、DeepSeek off 2、GPT on 1);分母应为 106 | 分子 ✓ / 分母同 3.4 |
| 3.6 | L73 "every correct answer lies strictly between 0.07 and 0.92" | oracle min 0.073707(Q63)、max 0.910869(Q59) | ✓ |
| 3.7 | L74 "GPT without thinking accounts for 39 of these and GLM for 30" | GPT off 39;GLM 16(off)+14(on)=30 | ✓(GLM 的 30 跨两个 thinking 设置) |
| 3.8 | L76–77 Claude 13 个 silently wrong,11 个 misattribution,其中 10 个 direct 正确 | Claude WebPPL 错 13(off 5 + on 8);其中 11 个为 `private_hand` 题且预测值与同局面 `nonadversarial` 题的 oracle 相差 <1e-9(即"bid 不含信息");同一 thinking 设置下 Direct 正确 10/11(唯一例外 off Q33) | ✓(数值层面;源码层面见 §6) |
| 3.9 | L80 off:accurate probabilities 173 vs 90 of 288;decisions 217 vs 225 | WebPPL 173 / Direct 90;决策正确 WebPPL 217 / Direct 225(缺失预测计错:Direct 缺 11、WebPPL 缺 35) | ✓ |
| 3.10 | L82 on:"277 against 270" | WebPPL 277 / Direct 270(Direct 缺 17) | ✓ |
| 3.11 | L96 GLM 42,346 → 8,907 tokens/question;72.2% → 77.8% | 3,048,938/72=42,346.4;641,299/72=8,906.9;52/72、56/72 | ✓ |
| 3.12 | abstract L7 / L95 "0.21–0.66 times the tokens in seven of the eight textbook and dice settings"(dice 部分) | dice on 比值 0.269 / 0.483 / 0.397 / 0.210(下界 0.21 来自 GLM dice) | ✓(dice 部分) |
| 3.13 | introduction L31 "direct answers without thinking are correct in 10 of 168 trials and WebPPL in 100" | 同 3.3b | ✓ |
| 3.14 | appendix L61 "in Liar's Dice the gap between Claude's thinking-on direct answers and programs reverses [under 1e-6]" | 1e-6 口径:Claude on Direct 5/72、WebPPL 64/72(τ 口径 69 vs 64)→ 符号由 −6.9pp 变为 +81.9pp。`results/sonnet55_72/totals.csv` 列 `strict_pass` = 5 / 64 | ✓ |
| 3.15 | discussion L14 "changing only the offending logic recovered the exact answer in all 11 misattribution cases" | `results/sonnet55_72/failures.csv` 13 行 WebPPL 失败的 `diagnostic_only_value` 与 target 差 ≤1e-8(13/13,含 11 个 `modeling_bidder_hand`);但编辑后的程序与原程序均不在仓库,只能核对记录值,见 §6 | 记录 ✓ / 源码【无法判断】 |

Dice 四个 cell 的合计(供跨任务 pooled 数字使用):off Direct 90 / First 153 / Final 173(of 288);on Direct 259 / First 245 / Final 262(of 288)。【独立复算】

### 3.4 补充:107 vs 106

`recompute.py` 的一致性扫描只报出 1 条状态-分数矛盾:`('dist_wrong_but_key_pass','DeepSeek V4.1 Flash','Off','E48_dual_3_1', 0.7055936420644806, 0.6988344996162487)`。原因【直接观察 `ldice/textbook/grader.py` L150–161 + `experiment.py` L43–48】:grader 的 `status` 用 TV 距离 <0.001 判 `pass/wrong_distribution`,而计分用 `key.status`(τ 容差)。两个口径在该题分叉。全表 WebPPL 最终状态计数:`pass 434, wrong_distribution 107, runtime_error 27, syntax_error 8`;τ 口径正确 435。报告的 107 来自 `status` 列,而准确率来自 `correct` 列。影响:1 个 trial 被同时算作"正确"与"silently wrong";不改变任何结论,但 "107/576" 与 "72 of the 107" 应为 106。
附带事实:2% 相对容差使一个分布与参考不同(TV 0.0068)的程序被判为正确——这是容差定义的直接后果,全表仅此 1 例(WebPPL 侧)。

### 3.5 Appendix 中的 Liar's Dice 声明

| 报告位置 | 声明 | 证据 | 一致 |
|---|---|---|---|
| appendix L250 | family 题数 3/15/6/6/6/12/12/12 | 【独立复算】`dataset/cases.jsonl` 按 `difficulty`:T1 3, T2 15, T3 6, T4 6, joint 6, nested 12, sensor 12, dual 12(`dataset_checks_out.txt`) | ✓ |
| appendix L211 | 34 positions | 34 个不同 `position_id`;大小分布:2 题×21、3 题×6、1 题×6(joint)、6 题×1(`F24_S1` 同时含 T1 三题与 T2 三题) | ✓ |
| appendix L253 | nested/sensor/dual 目标一半在 0.5 两侧 | 三个 block 各 6 个 ≥0.5、6 个 <0.5 | ✓ |
| appendix L253 | 配对题只差一条观测,后验至少移动 0.065 | 18 对题面逐行比较均恰有 1 行不同;最小位移 nested 0.0773 / sensor 0.0750 / dual 0.2058 | ✓ |
| appendix L254 | 忽略 history / report / second bidder 偏离 > 2×tolerance | 审计者自算三种 shortcut(类型权重取先验;去掉 sensor;去掉 B 的全部 offer 与 history),最小 偏差/τ:nested 2.59、sensor 2.06(ignore_sensor,Q59)、dual 2.06(ignore_B,Q66);与 `answers.jsonl` 的 `shortcuts` 字段逐值一致(0 mismatches) | ✓ |
| appendix L241–246 | oracle 公式 + "sums over bidder types and sensor outcomes in the same way" | 审计者穷举 oracle 72/72 与 `posterior_exact` 字符串一致(§4.1) | ✓ |
| appendix L247 | "An independent WebPPL enumeration confirms every answer to within 1e-9" | 【直接观察】代码存在:`scripts/build_dataset.py` L35–40 用 `reference_model(c)` 经 grader 执行并要求 `abs(key['value']-p) ≤ 1e-9`(`make dataset-check`)。仓库中**没有**该检查的运行日志/输出;审计环境无 webppl(未安装依赖,按约束不 `npm install`),未能执行。reference model 生成器(`ldice/prompts.py`, `challenge.py`, `advanced.py`, `joint.py`, `extension48.py`)经静态阅读与题面语义一致 | 【无法判断】(代码支持,未能实际执行) |
| appendix L177–178, Table pilot | Haiku 4.5 0/48, 46/48, 24/48, 47/48;Sonnet 4.6 16/48, 48/48, 48/48, 48/48;DeepSeek V3.2 0/48, 31/48, 19/48, 43/48;Haiku 与 DeepSeek 在 16 道 random-policy 题上全部返回恰好 0.5 | 【独立复算】数据仅存于历史 commit(`5caafc7`…`ea22a2a`,tip 已删):`git show ea22a2a:liars-dice/results/cross_model/scores.jsonl`(288 行)。`pilot48.py` 复算:haiku direct 0@1e-6 / 决策 24,webppl 46 / 47;sonnet direct 16 / 48,webppl 48 / 48;deepseek direct 0 / 19,webppl 31 / 43;random-policy(`nonadversarial`)16 题 Direct 预测恰为 0.5:haiku 16/16、deepseek 16/16 | ✓ |
| appendix L177 | "a direct prompt that asked for a JSON probability with no explanation, and it allowed no WebPPL repair" | 【直接观察】`ea22a2a:liars-dice/ldice/prompts.py` `build_prompt(...,"direct")`:"Return only one JSON object ... do not output code, a percentage, a fraction, or an explanation.";各记录 `generation_settings` = `{"max_tokens": 6400, "repair_attempts": 0, "temperature": 0.5, "thinking": "not_explicitly_enabled"}` | ✓ |
| appendix L329–331 | misattribution 示意:"posterior equals the prior (0.196 instead of 0.4495)" | Q3:Claude WebPPL 预测 0.196245(=Q1 oracle 763/3888),target 0.449533 | ✓ |
| figA1 caption/图内标注 | accurate 90/288、173/288、259/288、262/288;right action 225、217、270、277 | 与 §3.9/3.10 复算一致(读取 `Report/figures/figA1_dice_scatter.pdf` 的图内文字) | ✓ |
| checklist L117 | "Liar's Dice runs about $10 for three models plus CNY 112 for GLM-5.2" | matched.csv `cost` 列求和:USD 10.4569(Claude 7.9469 + GPT 1.5248 + DeepSeek 0.9852);CNY 111.9777 | ✓(为按 list price 的估算值,非账单) |

**pilot 表的补充事实(报告未写明)**【独立复算 + 直接观察 `ea22a2a:liars-dice/results/cross_model/README.md`】:
- pilot 的 48 题(`data/v2`,"V2")是**另一套题**:只有单次 bid 的三种策略各 16 题,32 个 position,其中 10 题 target 恰为 0 或 1;与最终 72 题不重合(最终 72 题由 `final24`+`extension48` 构成)。
- pilot 设置为 temperature 0.5、max_tokens 6400、Bedrock Converse;报告 appendix 未提 temperature 0.5。
- Sonnet 4.6 的 48 个 Direct 回答**全部违反"只输出 JSON"格式**(原始状态 48× `parsing_error`,Direct 输出 21,633 tokens ≈ 451/题,即实际写了解释);表中 16/48 是事后"unified extraction"+1e-6 口径。同一批回答在 1e-3 口径为 48/48、按主实验 τ 口径为 48/48、最大绝对误差 0.000258。故 "forbidding reasoning makes direct answers nearly useless" 只被 Haiku 4.5 与 DeepSeek V3.2 两行支持;Sonnet 4.6 行的 16/48 反映的是 1e-6 容差对四位小数取整的惩罚。表题已注明 1e-6 与 "after extracting a single unambiguous probability",数字本身无误。
- 审计者自写 oracle 对 V2 的 48 题也 48/48 字符串一致。

---

## 4. 数据集与 oracle

### 4.1 独立 oracle
【独立复算】`scripts_dice/oracle_indep.py`:不导入项目代码;对每题枚举全部 6^n 个有序隐藏骰面(n∈{4,5}),按题面语义逐项乘似然(策略:random ½;truth-dependent 1/0.3;private-hand 0.1/0.4/0.8/1 按 bidder 自己手中的 K;T2 sensor 0.85/0.15;类型先验 0.40/0.35/0.25、true-rate 0.90/0.95/0.95、false-rate 0.05/0.30/0.75;历史轮 `q·yes+(1−q)·no`,withheld 取补;dual 两个 bidder 类型独立、各自只对自己的 offer 负责;sensor 题按隐藏骰和 ≥ 阈值、报告正/负),用 `fractions.Fraction` 精确求商。
输出:`cases 72 exact string matches 72 max |float diff| 0.0`;`action` 字段 72/72 一致。
题面语义来源:逐族通读 `dataset/questions.md` 的 Q03/06/09/13/19/31/37/49/61(抽样 9 题,每族至少 1 题);其余题面由脚本验证为同模板生成(见 4.2)。

### 4.2 题面 ↔ 结构化数据 ↔ 生成器
【独立复算】`dataset_checks.py`(在 scripts 目录内使用项目 `ldice` 包的**副本**,仅调用已阅读过的纯函数,无网络/无 WebPPL):
- `final24.generate()+extension48.generate()`(固定种子 `Random(241219)`、`Random(f'extension48-{tier}-{j}')`)重新生成的 72 个 case 与 `dataset/cases.jsonl` **完全相等**。
- 由 `scenario()` 重建的 `questions.md`、由 answers 重建的 `answers.md` 与仓库文件逐字节相同(忽略行尾)。
- 项目 oracle(`ldice/oracle.py` 等)输出与 `answers.jsonl` 全字段一致。
- 两种方法的 prompt:72 题的 description(题面除最后一句提问外的全部行)同时出现在 Direct 与 WebPPL prompt 中;Direct 另含最后一句提问;WebPPL prompt 不含那句提问,改由 `return_spec`("a Boolean, true exactly when the fixed|final claim is true across both hands.")表达。**信息一致**。泄漏检查:prompt 中不含 case id、`posterior_exact`、以及 target 的 3/4 位小数串(0 命中)。
- 小瑕疵【直接观察】:dual 族有三方骰子,但 WebPPL 的 return_spec 仍写 "across both hands"(`experiment.py` L29);题面本身写 "All current counts include every player's dice"。Claude/DeepSeek dual 12/12,未见由此引起的失败。
- 选择准则【直接观察 `ldice/extension48.py` L136–176、`final24.py` L44–70】:候选由固定种子随机抽取,只用 oracle 值筛选(目标在(0.06,0.94)、配对位移 ≥0.065、shortcut 偏离 >2τ、accept/challenge 平衡);**不使用任何模型输出**。

### 4.3 72 题的来历与跨提交稳定性
【直接观察 git 历史】
- `5caafc7`(12-17):只有 V1(16 题,`data/cases.jsonl`)与 V2(48 题,`data/v2`)——即 appendix 的 pilot。
- `07f722c`(12-19):新增 `data/v3`(12)、`data/advanced`(15)、`data/joint`(12)、`data/final24`(24)、`data/extension48`(48,含 `questions72.md`/`key72.md`)。最终 72 题 = final24(Q01–24)+ extension48(Q25–72)。v3/advanced/joint 是更早的候选题库,未进入 72 题,但 `data/joint/README.md@ea22a2a` 写明 "The earlier 15 cases informed the enhanced prompt",`sonnet_pilot.py@ea22a2a` 默认输出目录为 `runs/textbook/advanced-pilot/sonnet55-thinking`——说明在这些候选库上跑过 Sonnet 5.5,但**其结果从未入库**【推断】。
- `44115c7`(12-20 21:56):`data/extension48/{cases,answers}.jsonl` 改名并合并为 `dataset/{cases,answers}.jsonl`(git 相似度 R072/R069,因 48→72 行);`questions72.md→dataset/questions.md`、`key72.md→dataset/answers.md` 为 R100。
- 【独立复算】`ea22a2a` 的 final24+extension48 的 cases/answers 解析为 JSON 后与 tip 的 `dataset/*.jsonl` **逐对象相等**;题册 blob id 在 `07f722c`/`ea22a2a`/`44115c7` 相同(`79ea17c3…`);`git diff --stat 07f722c ea22a2a -- liars-dice/data <oracle/prompt/experiment/protocol/grader/models.json 等>` 为空。即自 12-19 首次入库起题面、答案、提示词模板、判分代码未变;`44115c7` 对 prompt/判分路径的改动只是删除未用代码(`build_prompt`、`ENHANCED_GUIDELINES`、`enhanced` 参数),`prompt_for`(旧代码)与 `prompt_for`(新代码)对 72×2 个 prompt 输出完全相同。
- 因此 Sonnet/DeepSeek(12-19 入库)与 Terra/GLM(12-20 入库)在仓库层面使用同一题面与同一模板。各模型实际发送的 prompt 是否与之相同,只能依据报告脚本中的断言(`assert r['prompt']==prompt_for(c,mode)[1]`,见 `compare72.py` L72、`report_sonnet55_72.py` L49、`report_deepseek_72.py` L46、`glm_off_report.py` L51、`glm_batch3_report.py` L32、`glm_t14_report.py` L16)——原始记录不在仓库,【推断】成立但无法直接核对。

### 4.4 题目设计的自适应性(报告未披露)
【直接观察】
- tip `EXPERIMENTS.md` L20:"The first 24 questions informed the design of the remaining 48. The 12-question screening subset is included once in the 72 questions."
- `ea22a2a:liars-dice/data/extension48/README.md` L10:"The original results informed this design. The extension deliberately emphasizes diagnostic problems…";L51:"If the screen informs further prompt or question changes, report the screen separately from the remaining 36 questions."
- tip `dataset/README.md`:"The questions were selected for diagnostic value, so their difficulty mix need not match ordinary games."
【推断】nested/sensor/dual 三个家族(36 题,占"组合家族"42 题中的 36 题)是在看到前 24 题上的模型结果之后设计的;报告的核心 Dice 结论("10 of 168 vs 100")主要来自这三个家族。具体题目的抽取不看模型输出(4.2),但**家族本身的引入是结果驱动的**。报告草稿对 textbook 写了 "frozen before any tested model saw them",对 Hold'em two-street 写了 "designed after we saw ceiling effects",对 Liar's Dice 没有相应说明(benchmark.tex L23–29、discussion Limitations 均未提)。Sonnet 5.5 的 `cohort` 列可用于分层:Final 24 / Pilot 12 / Remaining 36,off Direct 20/24、5/12、10/36,off WebPPL 22/24、10/12、35/36(`results/sonnet55_72/comparison.md`)。

---

## 5. 运行台账

### 5.1 最终 72 题表的每个 cell(来自 `four_models_72/matched.csv`,`extras.py` 汇总)

| Model | Think | Method | 计划/实际 trial | API 调用数(含 repair) | 正确 | input / output / thinking tokens | total | 估算费用 | 异常 |
|---|---|---|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | Off | Direct | 72/72 | 72 | 35 | 44,154 / 106,441 / 0 | 150,595 | USD 1.1527 | 2× `stop=refusal`(Q64 `E48_dual_2_1`、Q65 `E48_dual_3_0`,output 1059/1264 tokens,无答案,计错) |
| | Off | WebPPL | 72/72 | 72 | 67 | 81,534 / 52,166 / 0 | 133,700 | 0.6847 | 0 repair;5× wrong_distribution |
| | On | Direct | 72/72 | 72 | 69 | 44,226 / 516,565 / 453,553 | 560,791 | 5.2541 | 无截断(单题最大 output 30,988) |
| | On | WebPPL | 72/72 | 72 | 64 | 81,606 / 69,213 / 20,919 | 150,819 | 0.8553 | 0 repair;8× wrong_distribution;仅 38/72 行 thinking>0(adaptive) |
| GPT-6.1 Terra | Off | Direct | 72/72 | 72 | 11 | 28,948 / 12,920 / 0 | 41,868 | 0.0935 | 单题最大 output 345 tokens(回答极短) |
| | Off | WebPPL | 72/72 | 75 | 32 | 55,827 / 27,048 / 0 | 82,875 | 0.1914 | 首次 runtime_error 2;repair 3 次(1 题 1 次、1 题 2 次),恢复 1;39× wrong_distribution(全部恰为 0 或 1) |
| | On | Direct | 72/72 | 72 | 67 | 28,948 / 182,326 / 165,184 | 211,274 | 0.9406 | 2× 无数值但 `stop=stop`(Q52 `E48_sensor_2_1`、Q59 `E48_sensor_6_0`,output 3973/2600) |
| | On | WebPPL | 72/72 | 72 | 71 | 52,720 / 49,320 / 21,027 | 102,040 | 0.2993 | 1× wrong_distribution(=1.0) |
| DeepSeek V4.1 Flash | Off | Direct | 72/72 | 72 | 28 | 29,211 / 280,377 / 0 | 309,588 | 0.1721 | 1× 无数值 `stop=stop`(Q33,output 2801) |
| | Off | WebPPL | 72/72 | 112 | 47 | 122,555 / 64,112 / 0 | 186,667 | 0.0474 | 首次 runtime 20 / syntax 3 / WebPPL timeout 2;repair 40 次(10 题×1、15 题×2),恢复 10;最终未运行 11 |
| | On | Direct | 72/72 | 72 | 71 | 31,011 / 939,391 / 916,747 | 970,402 | 0.5678 | 无截断(最大 38,612) |
| | On | WebPPL | 72/72 | 83 | 71 | 69,926 / 315,206 / 273,073 | 385,132 | 0.1980 | 首次 runtime 9 / syntax 2;repair 11 次,全部恢复 |
| GLM-5.2 | Off | Direct | 72/72 | 72 | 16 | 28,774 / 265,903 / 0 | 294,677 | CNY 7.6478 | **8× `stop=length`,output=16000**(thinking off 也触顶;sensor 5、nested 2、dual 1) |
| | Off | WebPPL | 72/72 | 139 | 27 | 152,948 / 76,491 / 0 | 229,439 | 3.0013 | 首次 runtime 27 / syntax 10;repair 67 次(7 题×1、30 题×2),恢复 9;最终未运行 23 |
| | On | Direct | 72/72 | 72 | 52 | 29,206 / 3,019,732 / 2,985,519 | 3,048,938 | 84.7585 | **15× `stop=length`,output=64000,thinking=63998**(全部预算被推理耗尽) |
| | On | WebPPL | 72/72 | 80 | 56 | 66,166 / 575,133 / 526,981 | 641,299 | 16.5701 | 首次 runtime 7 / WebPPL timeout 1;repair 8 次,恢复 6;16× wrong_distribution(14 个恰为 1.0) |

合计 1,152 trial、1,281 次被计入的 API 调用、7,500,104 tokens。全表没有 `format_mismatch`、`no_code`、`no_model`、`api_timeout` 状态(即"wrong return type 也修复"这条规则在 Dice 数据中**从未被触发**)。

模型标识与参数【直接观察 `ldice/textbook/models.json` + 各脚本】:`claude-sonnet-5-5`(off:`thinking:{type:between_tools}` + `output_config:{effort:medium}`;on:`thinking:{type:adaptive}`)、`gpt-6.1-terra`(off:`reasoning_effort:none`;on:不传,默认)、`deepseek-flash`(`thinking:{type:disabled|enabled}`)、`glm-5.2`(同)。max tokens 16,000(off)/ 64,000(on);不传 temperature(`sampling_params:false`,请求体里无 temperature 字段)。与 appendix Table "Model identifiers and thinking controls" 一致。实际 provider:Anthropic(经本地 `ant` CLI,`anthropic_cli.py`)、api.openai.com、api.deepseek.com、open.bigmodel.cn;`models.json` 里 Claude/GPT 的 `provider:"bedrock"` 只是备选 profile(报告脚本断言 `r['provider']=='anthropic'`)。

日期:发布的 CSV **不含任何调用时间戳**;只能由提交时间界定:Sonnet 5.5 与 DeepSeek 结果 ≤ 2026-12-19 21:51(`07f722c`),Terra 72 与 GLM pilot ≤ 12-20 07:05(`977d174`),GLM 其余 ≤ 12-20 18:33(`ea22a2a`)。`terra_72/README.md` 称 DeepSeek "All recorded calls were on the weekend in UTC"(12-19/20 为周六/周日,与之相容)。【直接观察 + 推断】

### 5.2 Batch 结构与"是否从多次尝试中挑选"
【直接观察】所有 provider 脚本同一机制:`grade` 离线构造请求体 → 以 `sha256(json.dumps(body, sort_keys=True))` 为文件名查 `runs/.../cache/`;缺失则写入 pending 队列;`fetch` 只发送队列中的请求,`if path.exists(): return`(`sonnet_pilot.py` L40–44、`deepseek_batch.py` L93–95、`terra_pilot.py` L56–58、`glm_pilot.py` L42–44)。同一请求体只保存一次响应;截断的响应同样保存并按无答案计分。
- **GLM**【直接观察 `ldice/textbook/glm_batches.csv`(239 行计划)+ matched.csv `source` 列;独立复算 0 处不符】:
  - pilot(12 题 = Q28–33, 39, 40, 55, 56, 65, 66,即 `extension48.SCREEN` 的 5 个 position)× 4 条件 = 48 trial,`glm_pilot.py`;
  - smoke:Q1 Off Direct 1 trial,`glm_smoke.py`;
  - batch1:Off Direct 59 题;batch2:Off WebPPL 60 题(`glm_off.py`);
  - batch3:On WebPPL 60 题(`glm_batch3.py`);
  - batch4(T1/T2 12 题)、batch5(T3/T4 12 题):On Direct(`glm_t14.py`);
  - batch6(joint 6)、batch7(nested 10)、batch8(sensor 10)、batch9(dual 10):On Direct(`glm_final.py`)。
  - 48+1+59+60+60+24+36 = 288,每个 (题, 条件) 恰由一个 batch 覆盖,全部进入最终表。已删除的 `results/glm_pilot/cases.csv`(48 行)、`results/glm_on_t14/matched.csv`(60 行)与最终 matched.csv 对应行的 prediction/correct/total **0 处不同**(`extras.py`)——pilot 题没有在后续 batch 中重抽。
  - GLM On Direct 的 15 次触顶:`four_models_72/glm_direct_batches.csv` 按 batch 记 `truncated`:pilot 2、batch6 1、batch7 2、batch8 6、batch9 4;`glm_direct_on.csv` 逐题 `stop=length`、`status=no_answer`、`prediction` 空;未重试、未提高上限,按错误计入 72 的分母。
  - GLM 的分批是**顺序追加**:`ea22a2a:results/glm_on_t14/README.md` 记录先跑 batch4/5、再估算剩余 36 题预算("Both Dual pilots hit the output limit")后跑 batch6–9。没有证据显示依据准确率决定是否纳入某批。
- **Terra**:pilot 12 题 × 4(`terra-pilot`)+ 其余(`terra-72`)+ Q1 Off Direct 复用 smoke(`terra_pilot.py` L29–36)。已删除的 `results/terra_pilot/cases.csv` 与最终表 0 处不同。
- **DeepSeek**:Q1 Off Direct 复用更早的单次测试;`deepseek_72/comparison.md`:"All 339 calls … includes 31 earlier calls"。
- **Claude**:`final24`、`extension48 --screen12`、`extension48` 三步;`sonnet55_72/cases.csv` 的 `cohort` 列。
- 防挑选的代码级证据:`report_deepseek_72.py` L104 `source==seen`(cache 中每个 response_id 都被使用)、`glm_off_report.py` L89 `len(seen)==len(archive)==len(calls)`、`glm_batch3_report.py` L73(cache 文件数 = batch3 调用数)。Claude(`report_sonnet55_72.py` L84 只查已用 id 数)、Terra(`compare72.py`)、GLM On Direct(`glm_t14_report.py`)**没有**"cache 中无多余响应"的断言。原始 cache 不在仓库,这些断言是否成立、是否有人删除 cache 后重取,【无法判断】。
- **传输层失败不留痕**【直接观察】:HTTP 非 200 / 异常时 `fetch` 只 `print` 并返回(如 `terra_pilot.py` L69–71、`deepseek_batch.py` L51–53、L98–100;GLM 对 429 最多重试 10 次,`glm_pilot.py` L52–65),下一轮 `grade` 会重新排队。因此实际发出的请求数、provider error、API 超时次数在发布数据中不可见;`run_case` 的 `api_timeout` 分支在这些离线回放式运行中不会被触发。
- 请求超时与 appendix("request limit 600 s (off) and 1,800 s (on)")的出入【直接观察】:Claude 用 `CFG['timeout']`(600/1800)✓;Terra `HTTPSConnection(...,timeout=1800)` 不分 off/on;GLM 同为 1800;DeepSeek `timeout=min(left-5,600)`,thinking on 也封顶 600 s。数据中无超时痕迹,影响未知但很可能为零【推断】。

### 5.3 `probes.csv` 与 `repair-audit/`
- `results/sonnet55_72/probes.csv`(288 行 = 144 个 Claude 程序 × 2 个 probe)【直接观察 `scripts/probe_sonnet55.py`】:把程序里的掷骰分布替换成两组非均匀权重 (1,2,3,4,5,7)/22 与 (7,4,1,5,2,3)/22,与同样变换后的参考程序比较(1e-8)。【独立复算】未通过的 (setting, 题号) 恰为 13 个错误程序(Off 3,6,27,30,33;On 3,6,21,25,27,30,33,36),131 个正确程序两个 probe 全过;288 个 `source_hash` 互不相同。
- `results/sonnet55_72/repair-audit/`:因 Sonnet 的 288 个记录产生于"format_mismatch 也修复"规则之前(`ea22a2a:EXPERIMENTS.md`:"The original Sonnet 5.5 comparison predates format repair"),团队离线用新规则回放首个响应,确认没有任何记录需要补发 repair。`cases.csv` 288 行:`needs_repair` 全 False、`attempts` 全 1、`prior_grade==replay_grade`、`delta` 全 0;`pending.json` 内容为 `[]`(待补发 repair 的清单为空)。【独立复算】288 行的 prediction/target/tokens/correct 与 matched.csv 0 处不同。
- 不一致【直接观察】:发布的 `repair-audit/cases.csv` 表头(`number,case,thinking,method,attempts,repairs,stop,prior_grade,replay_grade,prior_first,prior_final,replay_correct,needs_repair,target,prediction,delta,tokens`)与仓库中 `scripts/audit_sonnet55_repair.py` 会写出的字段(`setting, stop_reason, old_grade, old_first, old_final, old_value, original_tokens, new_grade, …, value_changed, score_changed`)不同;该脚本自 `07f722c` 起未改过。即发布的 CSV 不是当前入库脚本的产物(另有 `README.md` 与 `audit.md` 两份并存的说明)。数值无矛盾,属可复现性瑕疵。

### 5.4 历史提交中新增/删除的结果文件
【直接观察 `git show --name-status`】
- `5caafc7`(12-17)新增:`results/cross_model/{README.md,scores.jsonl,summary.json,figures…}`、`results/{haiku/v1,haiku/v2,sonnet/v2,deepseek/v2}/…`、`RUN_HISTORY.md`、`VERIFICATION.md`、`PROTOTYPE.md`、`data/v2`、`examples/`。
- `07f722c`(12-19)新增:`results/sonnet55_72/*`(含 `ablation24/`、`repair-audit/`、`probes.csv`)、`results/deepseek_72/*`、`data/{v3,advanced,joint,final24,extension48}`、`ldice/textbook/*`。
- `977d174`(12-20 07:05)新增:`results/terra_72/*`、`results/terra_pilot/*`、`results/glm_pilot/{cases,projections,totals}.csv`、`REPAIR_METRICS.md`。
- `ea22a2a`(12-20 18:33)新增:`results/four_models_72/*`、`results/glm_off_72/*`、`results/glm_on_webppl_72/*`、`results/glm_on_t14/*`、`results/glm_pilot/remaining_batches.csv`。
- `44115c7`(12-20 21:56)**删除**:全部 V1/V2 pilot 结果(`results/cross_model`、`results/haiku`、`results/sonnet`、`results/deepseek`)、`RUN_HISTORY.md`/`VERIFICATION.md`/`PROTOTYPE.md`/`INTEGRATION.md`、`data/{v2,v3,advanced,joint,final24}`、`results/glm_pilot`、`results/glm_on_t14`、`results/terra_pilot`、`results/sonnet55_72/ablation24`、旧运行器(`run.py`, `compare.py`, `simulate.py`, `ldice/{direct,errors,executor,game,requests}.py`)、`scripts/{cross_model,report_figures,build_v2,build_v3,build_advanced,build_final24,check_joint,audit_baseline,smoke_compare,package}.py`、`ldice/textbook/terra_report.py` 及相应测试。新增 `dataset/README.md`、`ldice/dataset.py`、`ldice/textbook/glm_batches.csv`。
- 保留的 6 个结果目录在 `ea22a2a→44115c7` 之间除删除 `ablation24/` 外 **无任何改动**(`git diff --stat` 仅列出 ablation24 三个文件);所有结果 CSV 自首次入库后从未被修改(各提交的 `--diff-filter=M` 列表中没有 results 文件)。
- 取回方式:`git show ea22a2a:liars-dice/<path>`(pilot 数据最早可取自 `5caafc7`)。审计副本在 `scripts_dice/hist/ea22a2a/liars-dice/`。

**被 retire 且报告未提的一项实验:Enhanced WebPPL 提示词消融**【直接观察 `ea22a2a:liars-dice/results/sonnet55_72/ablation24/comparison.md`、`ea22a2a:ldice/textbook/prompts.py` 的 `ENHANCED_GUIDELINES`】:在 Final 24 题上给 Sonnet 5.5 的 WebPPL 提示追加 5 条指引(含 "Use filter(function…) instead of xs.filter(...)"、"Avoid JavaScript array methods that accept callbacks")。结果:Off Original 22/24 vs Enhanced 22/24;On 21/24 vs 22/24;96 个程序都无需 repair;Enhanced 的 4 个失败中 3 个仍是 private-hand misattribution。【独立复算】该目录的 Direct/Original 行与最终 matched.csv 0 处不同。与报告的关系:discussion L11 "a primer that warns against JavaScript array methods might prevent many" 是对"从未运行的程序"的推测;这项消融只在本来就没有运行失败的 Sonnet 5.5 上做过(n=24),既不支持也不否定该推测,但它是做过而未报告的条件(README@ea22a2a 曾列出,tip 已删)。

---

## 6. 代码路径审查

- **提示词**【直接观察 + 独立复算(§4.2)】:Direct = `protocol.DIRECT_TEMPLATE`(system "You are an expert in probability.");WebPPL = `prompts.FORMALIZE_TEMPLATE` + primer(system "You are an expert in probability and in the probabilistic programming language WebPPL.")。模板文字与 appendix "Prompts" 所列 textbook 模板一致(primer 中 `flip(p)` 一行在仓库版本为 "`flip(p)` (true with probability p)",appendix 省略了括注——属 textbook 审计范围)。未发现答案泄漏。
- **repair 循环**【`experiment.py` L51–79】:`MAX_TRIES=3`;`grade.status ∈ TRY_AGAIN = RUN_ERRORS ∪ {api_timeout}` 时继续;`RUN_ERRORS={syntax_error,runtime_error,no_model,timeout,no_code,format_mismatch}` → wrong-type(`format_mismatch`)**会**触发反馈(与 appendix Table "Repair of wrong return type: yes" 一致;但 Dice 数据里 0 次发生)。反馈内容 = `FEEDBACK_TEMPLATE` + 错误信息(`error_message`),不含 target/TV/candidate_top(`tests/test_textbook.py::test_format_repair_preserves_attempts` 有断言)。`pass`/`wrong_distribution` 立即停止,数值错误不反馈。API 超时(`TimeoutError`)占用 3 次尝试之一(发布运行中未出现)。
- **WebPPL 执行**【`grader.py` L89–130】:临时文件 + `subprocess.run([webppl, path], timeout=60)`;在模型代码后追加 `Infer({method:'enumerate'}, model)`;本地进程,无沙箱(README 自述)。
- **判分**【`protocol.py` L55–64、`experiment.py` L34–48】:主口径 `key.status`:`|value−truth| ≤ max(0.0005, 0.02·|truth|)`;Direct 值不在 [0,1] 或解析失败 → `no_answer`;WebPPL 要求 support ⊆ {true,false},取 `P(true)`。`grade.status` 另用 TV<0.001(仅诊断)。`game_metrics = scoring.score(value, target)` 用默认 `tolerance=1e-6`(`scoring.py` L3)→ 这就是 "strict accuracy at 1e-6"/`strict_pass`。所有 72 题结果文件的 `first/correct` 列都用 τ 口径;1e-6 只出现在 `sonnet55_72` 的 `strict_pass` 列与已删除的 V2 pilot。Dice 的 target ∈ [0.0737, 0.9109],τ 恒取相对分支(0.0015–0.018)。
- **容差敏感性**【独立复算 `tolerance_sens.py`】:WebPPL 各 cell 在 τ / 1e-3 / 1e-4 / 1e-6 下正确数几乎不变(仅 DeepSeek off 47→46);Direct 在 1e-3 下:Claude 32/69、GPT 7/65、DeepSeek 27/70、GLM 14/50(τ 下 35/69、11/67、28/71、16/52);1e-6 下 Direct 为 1/5、4/50、1/57、1/33。τ↔1e-3 之间结论稳健;"1e-6 下 Claude thinking-on 的差距反转"(5 vs 64)成立。
- **first vs final**:`first_attempt_correct = attempts[0].key.status=='pass'`;`final_correct = final.status=='pass'`;汇总脚本断言 `correct == first + recovered`。【独立复算】matched.csv 中 0 处违反。
- **decision / regret**【`scoring.py`】:`predicted ≥ 0.5 → accept`;`regret = max(0, |2t−1| − (2t−1)·(±1))`。matched.csv 没有 decision 列;报告的决策数与审计者从 prediction/target 重算一致(缺失预测记为决策错误)。`sonnet55_72/cases.csv` 的 `decision_correct`、`strict_pass` 列逐行重算 0 处不符。
- **各模型脚本的协议差异**:全部经同一 `run_case` + `prompt_for` → 同模板、同 `MAX_TRIES`、同 `models.json` 上限。差异只有:请求体字段名(`max_tokens` vs `max_completion_tokens`)、system 传法、HTTP 超时(§5.2)、并发数、GLM 的 429 重试。
- **缓存/恢复**:按请求体哈希寻址,目录按 模型×设置×题库 分开;trial 文件存在则跳过(Sonnet 还比较 settings 与 prompt)。未见跨模型/跨设置复用的路径。风险点仅是"删 cache 重取"不可审计(§5.2)。
- **mock/硬编码/静默回退**:mock 仅在 `ldice/textbook/__main__.py mock` 与 `tests/`(`unittest.mock`);结果脚本中无硬编码分数。未发现手工改分的代码路径。`report_deepseek_72.py` L72–74 在 thinking off 且无 reasoning 字段时把 thinking 记 0(有断言保护,文档已说明)。
- **生成源码/原始响应是否在仓库**:**没有**。任何模型的 WebPPL 源码、原始回复都不在 tip 或历史提交中(V2 pilot 的 jsonl 导出也只含 prediction/scores/usage)。与报告 "the sources of these programs are not in the released records"、"not raw model responses" 一致。Claude 的 repair-audit/probes 也只含数值与 `source_hash`。
- **misattribution 的判定方式**【直接观察 `scripts/proposal_metrics.py` L13–32】:对 Claude 的 13 个错误程序,脚本按规则分类并自动做"只改一处"的编辑后重跑:`policy=='private_hand'` → 用正则把 `pBid/pEmit` 赋值语句中的 `myK|K` 换成在隐藏手牌上重新计数的 `bidCount`,类别记 `modeling_bidder_hand`;Q21 → `repeat(2,`→`repeat(4,`(`modeling_dice_count`);Q25 → 替换 distinct 判定(`implementation_distinct_test`);并 `assert abs(check−target) ≤ 1e-8`。发布的 `failures.csv` 中 13 行 `diagnostic_only_value` 与 target 之差均 ≤1e-8【独立复算】。因此 "11 misattribution / 全部 11 个改一处即恢复" 有记录支持;但 (a) 分类规则以 `policy=='private_hand'` 为入口,靠编辑后数值恢复来确认;(b) 原程序与编辑后程序都不在仓库,审计者只能验证 11 个预测值恰等于同局面 random-policy 题的 oracle(与"似然为常数"一致),不能读源码确认是"用了 observer 的计数"。【无法判断】源码层面。
- **misattribution 的集中度**【独立复算 `extras.py`】:8 道 private-hand 题中,11 个错误全部落在共用同一模板的 6 道 T1/T2 题上(Off 5/6、On 6/6);另 2 道 T3 private-hand 题(Q9、Q12,措辞不同:"The bidder sees only the hidden hand…")Claude 在两种设置下 4/4 正确。其他三个模型的 ran-wrong 预测没有一例等于 random-policy 孪生题的值;GPT/DeepSeek/GLM thinking on 在 8 道 private-hand 题上 WebPPL 均 8/8。T1/T2 模板原文:"The bidder sees only their own dice (the opponent dice hidden from the observer). Let K count the target face in the bidder's hand alone."——该模板没有单独一句声明"opponent 就是 bidder"(已删除的 `INTEGRATION.md` 写着 "The opponent and bidder are the same player",但这句话不在 prompt 里)。【推断】"11 个 misattribution" 实为 6 道同模板题在两个 thinking 设置下的重复,独立性有限;措辞可能是诱因之一,报告把它表述为模型的翻译错误,未提模板集中性。

---

## 7. 异常与风险扫描

扫描范围:`four_models_72/matched.csv` 全量 1,152 行(非抽样)+ 其余 5 个结果目录全量交叉比对(`recompute.py`、`crosscheck.py`、`extras.py`)。

1. 状态与分数矛盾:仅 1 例(DeepSeek Off Q66,§3.4)。
2. 缺失/重复:无(16 组 ×72,键唯一)。
3. token 为 0:无(`total>0`、`output>0` 全部满足;`input+output==total` 全部满足)。
4. 预测越界:无;Direct 预测恰为 0/1:无。
5. Direct 无数值 28 行:GLM `length` 截断 23(off 8、on 15)、Claude `refusal` 2、`stop` 正常结束但无可解析数值 3(GPT on 2、DeepSeek off 1)。后 3 例是模型未给出 `FINAL ANSWER`、还是给了越界值(如未带 % 的百分数被 `0≤v≤1` 过滤),因无原始文本【无法判断】。
6. 跨目录一致性(全量逐行):`sonnet55_72/cases.csv`(288)、`deepseek_72/cases.csv`(288)、`terra_72/{cases,matched}.csv`(288/864)、`glm_off_72/{cases,matched}.csv`(144/576)、`glm_on_webppl_72/{cases,matched}.csv`(72/288)、`four_models_72/glm_direct_on.csv`(72)、`repair-audit/cases.csv`(288)与 `four_models_72/matched.csv` 在 target/prediction/first/correct/tokens/repairs/status/stop/cost 等可比列上 **0 处不同**;三份 attempts 文件按 trial 聚合后的调用数、token 和、末次状态与 matched.csv 0 处不同;各目录的 comparison/totals/paired/tiers 汇总与逐题数据 0 处不同。**未发现任何结果目录之间的数字冲突。**
7. 项目自带的 `scripts/verify_results72.py`(`make check`)在副本上离线运行通过:"1152 matched trials verified across 16 conditions / sonnet55_72 288 rows verified / deepseek_72 288 rows verified";`tests/test_proposal_metrics.py` 3 个测试通过(其余测试需要 WebPPL,未运行)。
8. 相同 target 的题:Q1 与 Q10(763/3888,文档已说明是有意保留的 random 对照)。
9. Claude "thinking off" 并非禁用推理的 API 模式,而是 `between_tools` + medium effort(thinking tokens 记 0);Claude "thinking on" 为 adaptive,WebPPL 条件下只有 38/72 次实际产生 thinking tokens(Direct 70/72)。appendix 表已写明控制方式,但正文把四个模型统称 "thinking off/on"。【直接观察 + 独立复算】
10. GLM thinking off 的 Direct 有 8 次在 16,000 tokens 处截断——报告正文对 Dice 只提了 thinking-on 的 15 次;"Direct answers fail by miscalculating when thinking is off" 对 GLM-Dice 不完全成立(56 个失败中 8 个是截断)。低严重度。
11. Claude Off Direct 的 2 次 API `refusal`(Q64/Q65)计为错误;若视为缺失,Claude off 的 Direct 为 35/70。结果目录已披露,报告正文未单列(Fig.5 caption 的 "declined" 可涵盖)。低严重度。
12. Bootstrap 的局限(团队已写明):每条件单次采样,区间只反映 position 间变异。

---

## 8. 文档 vs 数据、缺失产物、已记录的问题、凭据

### 8.1 文档与数据
- 核对方式与范围:(a) 各目录的汇总 CSV(`comparison/totals/paired/tiers/batches`)已由 `crosscheck.py` 全量机器比对(0 不符),各 README 主表是这些 CSV 的格式化输出,人工逐行比对了 tip `README.md` 结果表(8 行)、`four_models_72/README.md`(16+8+7 行)、`REPAIR_METRICS.md` GLM worked example(2 行);(b) 叙述性计数用 `doc_claims.py` 抽查 22 项(`sonnet55_72/findings.md` 10 项、`deepseek_72/findings.md` 12 项,输出 `doc_claims_out.txt`),**全部一致**(例:Sonnet 36 道 advanced 题 On Direct 448,266 tokens/34 正确、On WebPPL 89,926/36;DeepSeek off 25 个被修复 trial 中 6 个一次恢复、4 个二次恢复、4 个修复后数值仍错、11 个始终未运行)。未发现文档与数据不符。`README.md`:"With thinking enabled, Original WebPPL used 52–79% fewer tokens"(复算 51.7%–79.0%)✓。
- 悬空引用【直接观察】:`results/sonnet55_72/README.md` L41 的 `make sonnet55-metrics` 在 tip `Makefile` 中不存在(现有 target:help/check/test/plan/mock/dataset-check);`ldice/textbook/grader.py` L45 提示运行 `setup.sh`,仓库无此文件;`REPAIR_METRICS.md`、`compare72.py` 等仍提 "Enhanced" 变体(已删除)。
- 报告 checklist L72:"The repository contains … the scripts that produce every figure and table";appendix L76 注释 "generated by scripts/make_tables.py"。在镜像的 6 个分支(`main`, `liars-dice/initial-baseline`, `Yibo-task1-textbook`, `fengyu/poker-baseline`, `fengyu/dataset-feasibility`, `Huazhu---Dataset-Search`)的文件树中 `git ls-tree -r` 检索 `make_tables|make_fig` **均无结果**;`main` 只含 `Report/` 的 tex/pdf/图。Dice 分支有生成自己 CSV/README 的脚本,但**没有**生成 `full_results.tex`、results.tex 中 family 合并数、决策数、figA1 的脚本。【直接观察】(仅限这 6 个 ref)
- 报告称数据来自 "scored responses":Dice 分支可公开复算的起点是已评分的 prediction,而非响应文本。

### 8.2 缺失产物(区分 ignore 与未找到)
- 被 `.gitignore` 忽略(`liars-dice/.gitignore`:`runs/`、`.env*`、`node_modules/`、`*.zip`):`runs/textbook/**`(原始响应 cache、逐题 JSON、pending 队列、`combined72/anthropic-sonnet55/semantic-probes`)。所有 report/audit 脚本(`compare72.py`、`four_models.py`、`glm_*_report.py`、`scripts/report_*.py`、`audit_sonnet55_repair.py`、`probe_sonnet55.py`、`proposal_metrics.py`)都依赖它 → **发布的 CSV 无法由仓库重建**(README 自述)。
- 未找到(非 ignore):`setup.sh`;`make sonnet55-metrics` target;`scripts/make_tables.py` 及作图脚本;`dataset-check`(WebPPL 1e-9 一致性)的运行输出;GPT 的 attempt 级记录(3 次 repair 的逐次 token);任何调用时间戳。
- 外部引用:根 `README.md` L54 "[16] liars-dice-webppl: … https://github.com/xy-Lan/liars-dice-webppl"(`package.json` name 同名);按要求未访问。

### 8.3 团队已记录的问题/限制
- 单次采样、position 间非独立、题目为诊断性挑选(`EXPERIMENTS.md`、`dataset/README.md`、各 findings)。
- "The first 24 questions informed the design of the remaining 48"(`EXPERIMENTS.md`)。
- Off/On 输出上限不同(16k/64k);tokenizer 与 thinking 实现因 provider 而异;费用为估算。
- Claude Q64/Q65 refusal;GLM 15 次触顶;DeepSeek API 返回别名 `deepseek-flash`。
- WebPPL 子进程无安全隔离(`ldice/textbook/README.md`)。
- probes 是行为代理,不能保证语义等价(`sonnet55_72/README.md` L35)。
- 代码中无 TODO/FIXME 标记(grep `TODO|FIXME|XXX|HACK` 于 tip:0 条真实命中)。

### 8.4 疑似凭据
对 5 个提交的 `liars-dice/` 全树做正则扫描(`sk-…`、`AKIA…`、`ABSK…`、`Bearer <长串>`、`*_KEY/TOKEN/SECRET=<≥12 字符>`、邮箱、`arn:aws`、本机用户路径):**0 命中**。被跟踪的只有 `.env.example`(各版本的 key 字段值长度为 0;`AWS_REGION` 为区域名)。提交元数据里有作者邮箱(git author 字段,非文件内容)。结果 CSV 不含 response id / 账户标识。

---

## 9. 无法核实的范围(汇总)

1. 响应文本 → prediction 的全部环节:Direct 的 `FINAL ANSWER` 抽取、WebPPL 程序的实际执行结果、`first_status`/`status` 的判定、token 用量与 `stop` 原因——原始响应与程序源码不在仓库。
2. 是否存在删 cache 重取、未入库的额外运行;传输层重试次数;实际调用日期。
3. "WebPPL enumeration confirms every answer to within 1e-9":有代码、无运行记录;审计环境无 WebPPL。
4. Claude 11 个 misattribution 的源码级成因与"只改一处"编辑的具体内容(仅有数值记录)。
5. GPT off 39 个、GLM 30 个 degenerate 程序的成因(报告也声明未查明)。
6. 3 个正常结束但无数值的 Direct 回答的具体情况。
7. `full_results.tex` 等报告表格/图由哪个脚本、从哪份 CSV 生成(脚本不在镜像的分支中);本审计只能确认其数值与 `four_models_72/matched.csv` 复算一致。
8. 外部原型仓库 `xy-Lan/liars-dice-webppl` 未访问。

---

## 10. 问题清单(按严重度)

**中**
- M1 题目家族的自适应设计未在报告中披露(§4.4):nested/sensor/dual(36/72 题)是在看到前 24 题结果后设计、并"deliberately emphasizes diagnostic problems";报告的 Dice 主结论主要由这些家族驱动。属披露缺失,不是数据错误。
- M2 可复现性:原始响应/程序源码不发布,且报告表格与图的生成脚本不在仓库的任何已镜像分支;checklist L72 "scripts that produce every figure and table" 对 Dice 部分不成立(§8.1)。
- M3 "11 个 misattribution" 的独立性与证据层级(§6):11 例 = 6 道同模板 T1/T2 题 × 两个设置;分类由 `policy=='private_hand'` + 自动正则编辑后数值恢复得出;源码未发布。报告措辞("11 weighted the bid by the observer's count")强于可公开核验的证据。

**低**
- L1 "107 of 576 … 72 of the 107" 应为 106(§3.4),与准确率口径相差 1 个 trial。
- L2 被 retire 的 Enhanced-prompt 消融(Sonnet 5.5,24 题,结果基本持平)未在报告提及,而 discussion 对同类 primer 的效果作了推测(§5.4)。
- L3 pilot 表:Sonnet 4.6 的 16/48 来自 1e-6 口径,按 τ 为 48/48,且其回答违反了 answer-only 指令;"forbidding reasoning makes direct answers nearly useless" 仅由另外两行支持;pilot 的 temperature 0.5 未写(§3.5)。
- L4 请求超时在 3/4 个 provider 脚本中与 appendix 所述 600/1800 s 不符;传输失败不留痕(§5.2)。
- L5 GLM thinking-off Direct 的 8 次 16k 截断、Claude 的 2 次 refusal、GPT/DeepSeek 的 3 次无数值在正文未单列(§7)。
- L6 CI 采用比率估计且未说明;GLM off 与 GPT on 的下界恰为 0.0,"excludes zero"的计数依赖边界处理(§2.1)。
- L7 `repair-audit/cases.csv` 表头与入库脚本不符;`make sonnet55-metrics`、`setup.sh` 悬空;return_spec 在 dual 题写 "both hands"(§5.3、§8.1、§4.2)。
- L8 Claude 的 "thinking off" 实为 `between_tools`+medium effort,"thinking on" 为 adaptive(WebPPL 条件下 34/72 次未产生 thinking tokens)(§7)。

**未发现**:捏造/手工改分、结果文件被事后覆盖、跨目录数字冲突、题面或答案在模型之间发生变化、答案泄漏进 prompt、凭据泄漏、oracle 错误。
