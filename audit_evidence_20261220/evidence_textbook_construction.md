# Textbook 题库构建 / 计划文档 / 承诺 —— 只读审计证据

审计对象:分支 `Yibo-task1-textbook` @ `26837bb`(检出 `wt_yibo`),报告草稿 main @ `7367420`(检出 `wt_main`)。
审计方式:只读;脚本放 `audit/scripts_construction/`;未调用 API、未联网、未安装依赖。
标注:【直接观察】=亲自读到文件原文;【独立复算】=自己写脚本算出;【推断】=由证据推出但非原文;【无法判断】。
路径均相对 `wt_yibo/`(除非注明 `wt_main/`)。

> 本文件分阶段落盘,章节按落盘先后排列:§0 线索 → §2 题库事实核查(2.1–2.9)→ §1 承诺清单 → §3 展示材料 → §4 已知问题/TODO → §5 敏感信息 → **§6 声明 vs 实测汇总(按严重度,建议先读)** → §7 无法核实的范围 → 进度。

---

## 0. 阶段 0 工作笔记(阅读文档时记下的线索,后文逐条核实)

### 0.1 git 历史【直接观察】
- 根 `README.md`(含 "Expected Outcomes")只有 3 个提交:`b6ad16f`、`7a02451`、`0b162a2`,全部在 2026-12-03 17:55–17:56(作者 Jamesu);此后在 main 与 Yibo 分支上都未再修改(`git log --all -- README.md` 只有这 3 条)。
- `task1-textbook/` 整个目录由**单个提交** `ad6db0c`(2026-12-05 21:49:20 -0500,Yibo Yu,"Add Task 1 (textbook problems): problem set, E1 runner and results",10280 files)一次性引入;之后 Yibo 分支只有 4 个 presentation 提交(12-20 18:19–18:32)。因此 git 历史**不能**证明题库冻结、E1 运行、16 题更正之间的先后,只能靠文件内时间戳和文档自述。
- `PLAN.md:5` 引用 `../WebPPL期末项目方案报告.pdf`、`../proposal/final_proposal.md`、`../proposal/proposal_draft.md`(RQ、实验设计、pilot 结果);这些文件不在仓库任何分支中(待 §1 用 ls-tree 确认)。

### 0.2 文档自述的关键时间线(出处:`task1-textbook/docs/`)【直接观察】
- 11/15 起草 PLAN / CONSTRUCTION_PLAN;固定抽种随机种子 20261115(`CONSTRUCTION_PLAN.md:203`)。
- 11/15–11/21 名额多次调整:150 → 158 → 155(`CONSTRUCTION_PLAN.md:206-211`);抽中 157,资格审核删 79 不补,留 78;去掉 "自己设计" 题源后 77(`:210-211`)。
- 11/24 T3/T4 阈值定为 300(`CONSTRUCTION_PLAN.md:143`;`PLAN.md:103`);理由之一是 "300 和 pilot 的 T4 同级(H01 是 320,H04 是 300)"(`CONSTRUCTION_PLAN.md:145`)。
- 11/28–11/29 77 个种子第一实例完成;11/30–12/01 第二实例;12/01 收敛复查改了 6 个第一实例和 8 个第二实例的大小(`CONSTRUCTION_PLAN.md:491-495`);12/03 E4 44 道;12/04 "靠猜得分/S58/bnlearn" 三项修订改 14 道题,然后冻结(`:507-516`)。
- 12/04 试跑:12 种设置 × 2 种做法 × 2 题(S11、S60-2),`EXPERIMENTS.md:27-31`。
- 12/05 00:09 起 E1 思考关;01:10 起思考开;12/05 晚发现 16 题返回值名字问题并改参考答案、重判分(`EXPERIMENTS.md:292-364`)。


---

## 2. 题库事实核查(阶段性落盘 A:规模、分类、冻结 diff、时间线)

脚本:`audit/scripts_construction/stats.py`、`freeze_diff.py`、`timeline.py`(只读 `build_problems/problem_set/{problems.json,truth.json}`、`problem_set_frozen_1204/`、`assignments.csv`、`bench/seeds/seeds.csv`、`logs/calls.jsonl`、`schemeB-pilot/results/e1/**`)。

### 2.1 规模与分类(声明值 / 实测值)【独立复算】

| 声明(出处) | 声明值 | 实测值 | 结论 |
|---|---|---|---|
| seeds(benchmark.tex:18;appendix.tex:224) | 77 | `seeds.csv` 77 行;main 题的 `seed` 去重 77 | 一致 |
| main problems(benchmark.tex:19) | 154 | `variant=="main"` 154;每个 seed 恰 2 个实例 | 一致 |
| 类别 compute/nested/process(benchmark.tex:19) | 58/70/26 | 58/70/26 | 一致 |
| tier T1/T2/T3/T4(benchmark.tex:20) | 26/24/60/44 | 26/24/60/44 | 一致 |
| tier×类别(PROBLEM_CONSTRUCTION.md:14-20) | T1 26/0/0;T2 10/14/0;T3 11/30/19;T4 11/26/7 | 完全相同 | 一致 |
| trials 362(appendix.tex:210;"1 (T1,T2) or 3 (T3,T4)" :49) | 362 | 26×1+24×1+60×3+44×3 = 362;按类别 102/182/78 | 一致 |
| "52 hard-tier seeds / 25 basic-tier seeds"(appendix.tex:232) | 52/25 | `track`:hard_scaled 27 + hard_original 25 = 52;basic 25 | 一致 |
| 题库总数 209 = 154 + 11 sweep + 44 E4(FROZEN.txt) | 209 | main 154、sweep 11、e4_original 22、e4_numbers 22 | 一致 |
| 种子来源(SEED_CONSTRUCTION.md:13-21) | probmods 21、G&S 17、forestdb 12、problang 11、agentmodels 9、bnlearn 7 | 相同;source×category 也逐格相同 | 一致 |
| tier 规则(appendix.tex:228) | basic 按结构特征;hard 按 hand_computation ≥300 → T4 | 154 题全部满足(0 例违反);`config.json` `t4_line` 三类均 300 | 一致 |

补充实测【独立复算】:
- **难题档 52 个 seed 的两实例档位组合:(T3,T4) 36 个;(T3,T3) 12 个;(T4,T4) 4 个。** 报告 appendix.tex:232 写 "For the 52 hard-tier seeds, the second instance changes the problem size so that the pair straddles the T3/T4 boundary" —— 只对 36/52 成立;其余 16 个 seed 的两个实例同档(文档 `PROBLEM_CONSTRUCTION.md:22` 自己写的是 36/12/4,并说明 12 个 "大小不能动、同大小数字重抽")。**报告表述过度概括。**
- `PROBLEM_CONSTRUCTION.md:205` 仍写 "37 个种子有跨线的一对,11 个…都在 T3"(与同文件 :22 的 36/12/4 和实测矛盾,是 12/04 修订前的旧数字);附录 B(:403)写 S56-2 "抽球次数 16",而题库中 `S56-2` 的 `knobs.steps`=15、答案 0.2214(与 :217 "改成 15 次" 一致)。文档内部两处陈旧,不影响题库本身。
- T4 题大量贴线:难题档 hand_computation 落在 [300,312] 的有 13 题(T4 共 44 题),落在 [280,299] 的有 8 题(T3)。这是 "第二实例取刚好跨线的最近大小" 规则的直接结果(`CONSTRUCTION_PLAN.md:337`)。
- basic 档中 hand_computation ≥300 的有 22 题(如 S08 29,360,128、S04 59,049),按规则仍为 T1/T2;文档已说明(`CONSTRUCTION_PLAN.md:148`)。报告 benchmark.tex:20 "T3 and T4 … are scaled up and split by a measure of hand-computation load" 没写这一点,appendix.tex:228 写了 "T1 and T2 keep the textbook scale and differ in structure"。
- **关键答案并非都是概率**:154 道 main 题中 19 道的 `truth.answer` 不在 [0,1](期望值:S13 6.39、S13-2、S14、S14-2、S17 11.41、S17-2、S49 28.16、S49-2、S53、S53-2、S54、S54-2、S62 12.20、S62-2、S67、S67-2、S73、S73-2、S77-2 1.52);另有若干答案在 [0,1] 但问的是期望/均值(未逐题判定)。报告 Table `tab:benchmark`(appendix.tex:214)写 Textbook 的 Answer 为 "one probability",`:201` 写 "Tolerance τ(p)=max(0.0005, 0.02p) on the queried probability p" —— 与题库不完全相符(文档 `CONSTRUCTION_PLAN.md:306` 明确 "关键答案可以是期望")。E1_REPORT.md:29 写的是 "概率或期望值"。
- 关键答案 < 0.025(此时绝对下限 0.0005 起作用)的 main 题有 3 道:S09-2 (0.003735)、S21-2 (0.005102)、S59 (0.008657)。

### 2.2 冻结声明与 16 题更正【独立复算】

- `problem_set_frozen_1204/` 的三个 SHA-256(我用 Python hashlib 重算)= `FROZEN.txt` 记录的冻结指纹(problems.json `3a054fc8…`、truth.json `277cfb90…`、reference 拼接 `05384098…`);`problem_set/` 的三个 SHA-256 = `FROZEN.txt` 记录的更正后指纹(`1f4fd2d2…`、`21ccef49…`、`dfda703f…`)。指纹与文件自洽。**但指纹文件与题库是同一次提交 `ad6db0c`(12-05 21:49)一起进入 git 的,不能独立证明 12/04 当时的内容。**
- 全量字段级 diff(209 题 × 全部字段):恰好 **16 题**不同,id 集合与声明的清单完全一致(S05、S20、S20-2、S28-2、S34-2、S36、S36-2、S45-2、S57、S57-2、S68、S71、S71-2、S73、S73-2、S75-2)。变化字段只有 `reference`(16 题)与 `query`(13 题;S20、S20-2、S45-2 的 query 未变)。**`description`、`question`、`return_spec`、`tier`、`metrics`、`writer` 等其余字段 209 题全部相同。**
- `truth.json`:同样恰好这 16 题不同;16 题的 `answer` 逐位相同;`dist` 的键数相同、概率值排序后逐位相同(max diff 0.0);其余差异仅 `seconds`(运行耗时)。
- `reference/*.wppl`:165 个文件中恰好 16 个不同;逐行 diff 显示只改了 return 语句/加了 NAMES 映射与注释(每题 2–6 行),`PARAMS` 行全部相同。
- 16 题分布:T1 1、T3 9、T4 6;nested 8、process 5、compute 3;每个设置 46 次作答落在这些题上(与 `EXPERIMENTS.md:296` 一致)。
- 结论:报告 "One later correction renamed the values returned by 16 reference programs…; no probability or key answer changed"(appendix.tex:230)**与文件一致**。需注意的性质:(i) 这次更正发生在看到 E1 全部结果之后(`EXPERIMENTS.md:292-320`),属结果后修改判分依据;团队保留了前后文件并披露。(ii) 名字映射(如 "B"→"Harbor House")是事后从题面确定的;映射若错,WebPPL 的判分会受影响而 direct 不受影响。我的核对(`fix_names_check.py`):16 题新参考程序里的全部名字都出现在各自题面中(0 个缺失);13 个改过的 `query` 中被查询的名字/键都出现在 `question` 或 `return_spec` 中(如 S36 query `v === "Anchor"` ↔ 问题 "goes to the Anchor";S71 `"Harbor House"` ↔ "ends at Harbor House")。被查询实体的对应关系在更正前后一致(关键答案未变)。非被查询名字(如 S71 的其余 4 家餐馆与坐标的对应)我没有逐一对照题面地图核实【抽样/未全量】;它们只影响整分布判分,不影响关键概率判分。另外全量核对了 E1 的 7,679 个结果文件:每个 `prompt` 都逐字包含冻结版 `description`(direct 另含 `Question: {question}`,WebPPL 另含 `return_spec`),即被评测的题面 = 冻结题面(`prompt_vs_frozen.py`);带 `regraded_1205` 标记的结果文件 369 个,与 `EXPERIMENTS.md:339` 一致。(iii) `EXPERIMENTS.md:310-317` 记录更正使 thinking-on 四家的 Δ 从 −4.4…+6.6 变为 +5.8…+14.6,即**主要结论的方向依赖这次更正**;数值复算属另一位审计人范围。

### 2.3 冻结与首次评测的先后【直接观察 + 推断】

- 出题阶段模型调用日志 `build_problems/logs/calls.jsonl`:1,093 条(status ok 993),费用合计 $17.48,与文档 "1,093 次/993 次有回复/约 $17.5" 一致。按日期:11-23 189、11-24 104、11-25 9、11-28 289、11-30 306、12-01 140、12-04 56。**最后一条 2026-12-04T23:05:46**(无时区标记)。12/04 的 56 条全部在 22:54:10–23:05:46,涉及 14 个实例(S07、S07-2、S29-2、S44、S44-2、S56-2、S58、S58-2、S60-2、S61、S61-2、S70-2、S72-2、S76),与文档 "12/04 改了 14 道题" 一致。
- E1 结果 JSON 的 `called_at`(7,679 个文件全量扫描):最早 **2026-12-05T00:10:03-05:00**(6 个 thinking-off 设置的 direct 同时开始);thinking-on 最早 01:12:34;qwen-think 10:00:08;glm-think repair 16:45:45–17:25:02;最晚 glm-think direct 17:41:09。
- 因此:若两套时间戳同为本地时间(美东),**题库最后一次改动(23:06)早于 E1 首次调用(00:10)约 1 小时**——与 "frozen before E1" 一致。【推断:依赖文件内自报时间戳;git 无法独立证明】
- **12/04 试跑(trial)与冻结的先后【无法判断】**:`EXPERIMENTS.md:27-31` 记载 12/04 用全部 12 个被测设置 × 2 种做法跑了 S11 与 S60-2(48 次作答),结果在 `results/trial-1204/`;该目录被 `.gitignore`(`/schemeB-pilot/results/*` 仅保留 e1)排除,仓库中没有,无法看到其时间戳。S60-2 恰是 12/04 22:54–22:55 因 "不能靠猜得分"(旧答案 0.2473≈先验 0.25)被全部重抽数字并重写题面的题。若试跑早于 22:54,则被测模型在冻结前见过 S11(最终版)和旧版 S60-2;若晚于 23:06,则在冻结后、E1 前见过最终版两题。无论哪种,**"before any tested model saw them" 至少对 S11、S60-2 两题(2/154 = 1.3% 的 main 题)在字面上不成立**,且试跑后团队修改了评测规则(温度、超时算失败、重试上限,`EXPERIMENTS.md:51-57`)——这些是协议而非题目改动。试跑中 "GPT 思考关直接作答 S60-2 只写约 350 token 就答对…更像估算碰巧落在 2% 以内"(`EXPERIMENTS.md:48`)与旧版 S60-2 答案贴近先验这一事实相容,但不足以确定先后。
- **更根本的字面问题**:被测的 6 个模型同时是出题的写手与检查者(`PROBLEM_CONSTRUCTION.md:31` "写手和检查模型都是被测的 6 个模型之一";`calls.jsonl` 的 `model` 字段:gemini-4-hydrogen 256、glm-5.2 179、qwen3.8-max 174、gpt-6.1-terra 171、deepseek-flash 163、claude-sonnet-5-5 150)。所以被测模型在冻结前**读过**事实表(含全部数字、问题、返回格式)和题面——只是没有被要求解题。报告 "Tiers and problems were frozen before any tested model saw them"(benchmark.tex:21;appendix.tex:230)应理解为 "before any tested model was evaluated on them";字面表述不准确。报告在 appendix.tex:226、:234 另行披露了写手/检查者即被测家族。


### 2.4 种子抽取:"stratified random sampling within fixed quotas"【独立复算】

脚本:`audit/scripts_construction/selection.py`(自己重写了抽取逻辑,未调用项目代码)、`survey2.py`。

- `bench/logs/selection_meta.json` 记录 `seed: 20261115`、名额、三个输入文件的 SHA-256;我重算 `pool.csv`、`review.csv`、`eligibility.csv` 的 SHA-256,**三者均与 meta 一致**。随机种子有记录(`quotas.json` `"seed": 20261115`;`select_seeds.py:337-338` `sha256("%s:%s" % (seed, cand_id))`)。
- **独立重放**:用我自己的实现(候选按 `sha256("20261115:"+cand_id)` 升序;排除 → 无名额 → 同组已选 → forestdb 让位 → 名额满进候补 → 抽中;抽中后按 `eligibility.csv` 的 drop 标 dropped)得到 selected 77 / dropped 78 / excluded 528 / skipped 225 / reserve 182,与 meta 的 `counts` 相同;**1,090 个候选的状态与 `bench/logs/selection.csv` 逐行相同;selected 的顺序与 `bench/seeds/seeds.csv` 的 S01–S77 完全相同**。即:给定 pool/review/eligibility/quotas,这 77 个种子可确定性复现。
- 候选池 `pool.csv` 1,090 行:gs 695、probmods 154(其中 cand_id 前缀 `pilot` 22 个)、forestdb 135、problang 55(含 pilot 1)、agentmodels 40、bnlearn 8、own 3(pilot 的 H02/H05/H08,无名额)。自动排除 528(gs 499、probmods 18、agentmodels 7、problang 4)。
- **来源计数(appendix.tex:224)对照**:

| 声明 | 实测 | 结论 |
|---|---|---|
| "147 blocks in ProbMods" | `survey/inventory/probmods2_blocks.jsonl` 632 行,`enum=="ok"` 147 | 一致(但这是 survey 的代码块数,不是候选数;候选是 132 个 "模型族" + 22 个 pilot 题) |
| "74 in problang" | 131 行,enum ok 74 | 一致(候选 54 族 + 1 pilot) |
| "55 in agentmodels" | 122 行,enum ok 55 | 一致(候选 40 族) |
| "294 in forestdb" | 554 行,enum ok 294 | 一致(候选 135 族) |
| "about 715 Grinstead and Snell exercises" | `bench/selection/gs_exercises.csv` **695** 行;pool 中 gs 候选 695 | **不一致(715 是 `PLAN.md:140` 的早期粗估;实际提取并入池的是 695,`SEED_CONSTRUCTION.md:46` 也写 695)** |
| "the bnlearn networks" | 8 个候选,7 个入选 | 一致 |

  另:报告称这些候选 "admit exact enumeration"。实际候选池还包含 "含连续分布、离散化后可用" 的模型族(`SEED_CONSTRUCTION.md:54`;77 个种子中 7 个需离散化,`:9`),G&S 的 695 题入池时未按可枚举性预筛(499 题由规则自动排除)。措辞略有出入。
- **"fixed quotas" 的实际情况**【直接观察】:名额在看到去重/资格审核结果后调整过多次——`quotas.json` `_comment` 与 `CONSTRUCTION_PLAN.md:206-211`:11/15 problang 25→14、agentmodels 20→13、forestdb 12→23、G&S 35→42(合计 150);11/16 资格审核删 65 个后 "只补 process":G&S process 30→38、own 3→5→3(合计 158);11/21 去掉 own(合计 155)。调整依据是候选数量/类别缺口,**未见以模型表现为依据的记录**(我用正则在 `eligibility.csv` 的 155 条 reason 与 `review.csv` 的备注里搜 "模型做/答/表现、准确率、accuracy、0/6" 等,0 命中)。但 "fixed" 一词不准确:名额是迭代确定的。
- **"random sampling" 的实际强度**【独立复算】:各格 "可抽的不同模型组数 / 名额 / 抽中数":gs·process 38/38/38(**全取,非抽样**);bnlearn 8/8/8(全取);problang 16/14/14;agentmodels 17/13/13;forestdb 45/23/23;probmods 79/47/47;gs·compute 129/12/12。即只有 gs·compute、forestdb、probmods 三格存在实质性的随机取舍。
- **顺序问题**:报告写 "After eligibility filtering and deduplication, 77 seeds were drawn by stratified random sampling"。实际流程是:自动排除+去重 → 按哈希顺序抽中 **155** 个 → 之后才做资格审核(`select_seeds.py:27,33-39` "eligibility review of the drawn seeds (after the draw)";`SEED_CONSTRUCTION.md:139-160`),**删掉 78 个(50%)且不补**,剩 77。各来源 抽中→留下:probmods 47→21、gs 50→17、forestdb 23→12、problang 14→11、agentmodels 13→9、bnlearn 8→7。所以 77 个种子的最终构成有一半取决于抽取之后的资格审核。
- **资格审核与去重判断由 Claude(AI)作出**:`SEED_CONSTRUCTION.md:254` "人工合并和资格审核由 Claude 逐条给出理由,标准由组里事先定好";`PLAN.md:364` "Task 1 由 Yibo Yu 一人负责,全部处理由 AI 自动完成(11/22)"。155 条审核均有 keep/drop 与理由(`eligibility.csv`:keep 77、drop 78,无缺行)。报告未说明 "eligibility filtering" 的执行者是 Claude。
- **pilot 结果对设计的间接影响**【直接观察】:(i) `tracks.json` 规则理由写明 "textbook-scale nested problems were near ceiling in the pilot; scaled ones separate the two modes"——哪些来源×类别进难题档/放大,参考了 pilot 的结果;(ii) T3/T4 阈值 300 的依据是 "和 pilot 的 T4 同级(H01 320、H04 300)"(`CONSTRUCTION_PLAN.md:145`),而 `PLAN.md:93` 自述 pilot 的 T4 "恰好就是不开思考时直接作答 0/6 的那两题,容易被质疑是看了结果才定的档"。即阈值在最终被测模型上跑题之前确定(与报告字面一致),但其数值锚定在 pilot 阶段(早期模型:`EXPERIMENTS.md:23` "Claude Sonnet、DeepSeek Flash、Qwen Flash")已知直接作答失败的两道题上。报告 "fixed before running any tested model" 字面成立,但未披露这一锚定。

### 2.5 参考答案双重验证【独立复算】

脚本:`answers_check.py`、`verify_float2.py`、`recompute1.py`–`recompute4.py`。

**结构**:`build_problems/answers/<id>.json` 165 个(=154 main + 11 sweep,全覆盖);每个含 WebPPL 分布 `dist`、Python 分布 `python_dist`(分数字符串)、`tv_webppl_python`、`status`。`reference/` 165 个 `.wppl`、`verify/` 165 个 `.py`。E4 的 44 题没有参考程序/Python 解(`problems.json` 中 `reference: null`),答案在 `e4/answers/`。

**一致性(全量)**:
- 165 个 `status` 全为 `ok`;记录的 `tv_webppl_python` 最大 1.56e-12(S62)。
- 我从存储的两份分布**重新计算** TV(Fraction 解析 `python_dist`):165 题全部 < 1.6e-12;键集合(返回值的取值)两份完全相同(0 例不同);`python_dist` 均精确归一。
- `answers/*.json` 的 `dist` 与 `answer` 与 `problem_set_frozen_1204/truth.json` **逐值相同**(165/165);`answers.values` 与 `problems.json` 里参考程序首行 `PARAMS` 相同(165/165);`tier`、`hand_computation` 与 `problems.json` 相同。即题库中的标准答案确实来自这批双重核对记录。
- `answers/*.json` 的时间戳:11-24(28)、11-28(36)、11-30(58)、12-01(29)、12-04(14),最晚 2026-12-04 22:59:53。

**"exact fractions / exact rational arithmetic" 不完全属实**:
- `verify/*.py` 中 **52 个(其中 main 48/154 = 31%)实际用浮点计算**:文件 docstring 自述 "computed in floating point"(42 个)或代码使用 `math.exp/log/sqrt`(50 个),并集 52 个:S01、S02、S10、S17、S18、S24、S25、S26、S27、S29、S32、S33、S37、S40、S43、S46、S49、S53、S54、S55、S64、S67、S71、S77 各两个实例,及 S55-3…S55-6。原因是模型含 `exp(α·U)`/`ln`(softmax、RSA),答案是无理数。按档:T2 10、T3 18、T4 20;按类:nested 38、compute 10。例:`verify/S01.py` docstring "The speakers use exp(lambda ...), so this one is computed in floating point."
- 另:`CONSTRUCTION_PLAN.md:486` 记 "S57-2 的 Python 解在 1e-40 精度上取近似"(`answers.py` 写不下超过 4300 位的分数)。
- 因此 benchmark.tex:6 "computed twice, in Python with exact rational arithmetic and by a hand-written WebPPL program" 与 appendix.tex:234 "an independent Python solution in exact fractions" 对约三分之一的 main 题不成立;这些题的核对是两份浮点实现之间 TV<1e-9 的一致性。对判分(2% 容差、TV<0.001)没有实质影响,但表述不准确。
- **"hand-written" 不属实**:参考程序由 Claude(Claude Code 及其子代理)编写,bnlearn 的 14 个由脚本 `bif.py` 生成(`PROBLEM_CONSTRUCTION.md:91,105`;`CONSTRUCTION_PLAN.md:270,476`)。

**"independent" 的程度**【直接观察】:
- 两份程序都由同一作者(Claude)照同一份事实表写;Python 解不 import 参考程序、不调用 WebPPL(bnlearn 的 14 个 `verify` 共用 `tools/bn_exact.py` 变量消元,参考程序由 `bif.py` 生成,"只共用网络描述")。77 个第二实例中 51 个的 `verify` 与第一实例逐字节相同(参数化复用,正常)。
- 团队自己记录的两次共同失效:(a) S25、S29 "WebPPL 和 Python 程序共用了一份抄错的地图…两份程序互相核对时发现不了",改正后 S25 答案 0.688→0.614(`CONSTRUCTION_PLAN.md:484`);(b) S29 事实表漏写一条两份程序都有的规则(`:494`)。`PROBLEM_CONSTRUCTION.md:281` 承认 "两份程序都照同一份事实表写,能查出程序写错,查不出事实表本身和原题不符"。
- 没有人类逐题验算的记录;题面↔事实表的检查由被测模型做(不解题)。因此 "题面文字是否唯一确定参考答案" 这一环没有独立解题验证——这正是我下面抽样验证的内容。

**我的独立验算(抽样 9 题,非全量)**:
- 选题规则(事先固定):main 题按 (tier, category) 分成 9 个非空格,每格取 `sha256("audit-20261220:"+id)` 最小者 → S11(T1 compute)、S07-2(T2 compute)、S65(T2 nested)、S18-2(T3 compute)、S52(T3 nested)、S58(T3 process)、S61(T4 compute, bnlearn)、S24(T4 nested)、S16-2(T4 process)。覆盖 3 类 × 4 档、4 个写手家族(claude 4 题、gpt 2、glm 2、qwen 1;deepseek/gemini 写的题未抽到)。
- 方法:**只读 `problems.json` 的 `description`+`question`(即被测模型看到的题面),不看事实表、参考程序、verify**,自己写 Python。S11/S07-2/S58/S16-2/S65/S52/S61 用 `fractions` 精确计算(S61 从题面的 Markdown 表解析 12 个变量的 CPT 后对联合分布暴力求和);S24、S18-2 含 exp/ln,用浮点。
- 结果:

| 题 | 我的答案 | truth.json | 绝对差 |
|---|---|---|---|
| S11 | 1482/1771 = 0.8368153586 | 0.8368153586 | 3e-16 |
| S07-2 | 218491/250000 = 0.873964 | 0.873964 | 1e-16 |
| S58 | 122485851/1280000000 = 0.0956920711 | 0.0956920711 | 3e-17 |
| S16-2 | 334/919 = 0.3634385201 | 0.3634385201 | 3e-16 |
| S65 | 0.277529275830 | 0.277529275830 | 6e-17 |
| S24 | 0.149412981652 | 0.149412981652 | 3e-17 |
| S52 | 0.779220389900 | 0.779220389900 | 0 |
| S18-2 | 0.359463385546 | 0.359463385546 | 1e-16 |
| S61 | 0.547592489393 | 0.547592489393 | 1e-14 |

  **9/9 与参考答案一致**(都是我第一次按题面直读的实现,未做调参)。这说明在抽样范围内题面自洽且足以唯一确定参考答案;不能外推为 154 题全部无歧义。


### 2.6 写作与检查流程(writer 轮换、cross-family check)【独立复算】

脚本:`check_stats.py`(读 `build_problems/check/<id>/*`、`logs/check.csv`、`logs/calls.jsonl`、`assignments.csv`、`problems.json`)。

- **writer 家族分布**:main 154 题:glm 26、qwen 26、deepseek 26、gemini 26、gpt 25、claude 25(按 trial 加权:claude 59、deepseek 62、gemini 62、glm 60、gpt 59、qwen 60 / 362)。含 sweep 的 165 题:glm 29、qwen 28、deepseek 28、gemini 28、gpt 26、claude 26。同一 seed 的两个实例 writer 均不同(77/77)。`assignments.csv`(165 行)与 `problems.json` 的 writer/checkers 0 处不一致。**"a writer model rotated over six families"、"about one sixth" 属实;writer 归属数据存在,可支撑 "去掉自家题" 的分析。**
- **checker 确来自其他家族**:165 题中 writer 出现在自己 checkers 里的 0 例;每家恰好检查 55 题。进一步核对实际调用记录:每题最后一轮的 `check_r<k>_<family>_try*.json` 的家族集合 = 分配的两个 checker(165/165),记录里的 `model`/`config` 与家族对应(`<family>-think`,0 例不符);写手调用记录的 model 与分配的 writer 家族一致(0 例不符);事实表核对(factcheck)165 题均由分配的 writer 家族(think 配置)执行。
- **通过情况(最终版本)**:story 检查 165 题全部 `passed`,157 题第 1 轮、8 题第 2 轮;factcheck 156 题第 1 轮、9 题第 2 轮。与 `PROBLEM_CONSTRUCTION.md:135,146` 一致。
- **历史全量(含被作废的旧版本,`logs/check.csv` 776 行)**:story_check 485 次裁决中 ok 470、issues 15(3.1%);factcheck 283 次中 ok 239、problems 44(15.5%);story_numbers(脚本数字检查)issues 8。按家族 story_check 报 issues:gpt 5/95、claude 3/83、gemini 3/79、glm 2/86、deepseek 1/70、qwen 1/72。**检查模型极少报问题**(最终版本 2,737 条逐项判定中 same 2,728、missing 6、differs 3)。检查耗时中位数(11/28 起):claude-think 4.7 s、gemini 7.3 s、gpt 9.9 s、deepseek 12.3 s、glm 14.5 s、qwen 65 s;11/25 及以前 claude 1.7 s、gpt 1.9 s(对应文档自述 "Claude 和 GPT 常常一秒内只回 '没问题'",`CONSTRUCTION_PLAN.md:286,474`,后改为强制逐条引用)。
- **未通过的题如何处理**:没有任何 seed/实例因检查未通过而被剔除(77×2 全部入库;sweep 11 全部入库)。未通过 → 写手改写再查(最多 3 轮)。文档记录的 3 轮未过案例:S04-2(数字检查不认英文数词 → 改脚本规则后 "保留原题面重查")、S54-2(改事实表 F7 后重新核对)(`CONSTRUCTION_PLAN.md:478,490`);`check.csv` 中 round 3 的行与此相符(S04-2 story_numbers、S54-2 gemini issues)。**被作废的旧核对记录(`check/*/superseded_*/`)被 `.gitignore` 排除,仓库中没有,无法逐条复核历史版本。**
- **是否存在 "按模型可解性筛题"**:未发现。检查提示要求不解题(下条);没有因任何模型答错/答对而删题或改题的记录;12/01(收敛规则)与 12/04(不能靠猜、bnlearn 无效观察)两轮对已入库题目的修改都是基于题目自身性质的规则,且发生在 E1 之前。**例外性质的事后修改只有 12/05 的 16 题返回值重命名(§2.2)。** 12/04 试跑与同日修订的先后无法确定(§2.3)。
- **流程与报告表述的出入**:(i) 报告 "two models from other families checked the prose against the fact list item by item" 属实;但省略了前置步骤:写手模型还拿**事实表与出处原文(含教材代码)**核对(factcheck,`story.py factcheck`)。(ii) "Claude wrote a structured fact list" 属实,且 Claude 还写了参考程序、Python 解、做了选种资格审核、放大/缩小决定(`PROBLEM_CONSTRUCTION.md:280` 自认 "事实表、两份程序和结构上的改动都出自 Claude,被测模型里也有 Claude")。报告 discussion.tex:20 只写 "written with the help of LLMs"。(iii) 11/23–11/28 部分调用走 Gemini 免费层,内容可能被用于改进产品(`PROBLEM_CONSTRUCTION.md:297`)——报告未提。

### 2.7 污染 / 泄漏【独立复算 + 直接观察】

脚本:`leak.py`、`leak2.py`;提示模板 `pilot/prompts.py:19-33`(WebPPL)、`schemeB-pilot/run_b.py:112-121`(direct)。

- **题面是否含答案**:抽样的 9 题(§2.5)题面均不含答案数值;未做全量文本检查。E4 原文版按设计含教材原文与代码(22 题中 16 题的 description 含 `var `/`Infer`),但 E4 未运行。
- **两种方法拿到的信息**:
  - direct:`Problem:\n{description}\n\nQuestion: {question}` + 输出格式要求。
  - WebPPL:`Problem:\n{description}` + `The return value of model must be: {return_spec}` + WebPPL 速查表;**没有单独的 `{question}` 字段**。
  - 实测:154 道 main 题的 `question` 文本**全部逐字包含在 `description` 中**(154/154),所以 WebPPL 提示也含问题;"Both methods receive the same problem text"(protocol.tex:13)成立。
  - `return_spec` 是 WebPPL 独有的信息:长度 42–364 字符(中位 144);按开头粗分:object 76、string 40、number 24、array 8、boolean 4、其他 2。它规定返回哪些(通常是多个)隐变量及其取值名,例如 S29 `{type: "naive"|"sophisticated", vegMinusDonut: Veg's immediate plus delayed utility minus the donut restaurants' …}`、S53 `{reward, alpha, discount, predictWorkLastMinute}`、S39 `{hypothesis: "multiples_of_"/"powers_of_"+base | "evens" | "odds", testQueryResponse}`。89/154 的 return_spec 含题面中没有的实词,34/154 含题面中没有的标识符(多为把题面概念写成 camelCase 变量名)。
  - 评估【推断】:return_spec 主要是输出接口规范(要求返回联合分布,比 direct 的 "一个数" 更重),但它确实点名了应建模的隐变量/取值集合,属于 direct 得不到的结构性提示;我没有看到其中含数值答案。报告 introduction.tex:25 "The information in the prompt … stay fixed" 对 "两种方法之间" 而言**不严格成立**(WebPPL 多了 return_spec 和语言速查表;direct 多了一句显式的 Question)。discussion.tex:17 已承认 "the WebPPL arm also receives a primer, an exact inference engine and up to two repairs"。
  - 另:正是 return_spec 与参考程序返回名不一致导致了 16 题误判(§2.2)。
- **自评污染**:被测模型 = 写手 = 检查者(§2.3、§2.6)。`assignments.csv`/`problems.json` 有完整 writer 归属;"≤1.9pp" 的数值复算属另一位审计人。注意该分析只排除 "自己写题面" 的题,不排除 "自己当检查者/核对事实表" 的题(每家检查 55/165、并对自己写的题做 factcheck),也无法排除 Claude 作为事实表/参考程序作者对全部题目的影响。
- **训练数据污染**:种子来自公开教材/代码库;main 题均改数字+改故事(`draw_numbers.py` 规则:答案相对原题至少变 20%);用于量化污染的 E4 **未运行**(§2.8),因此 "new numbers and stories reduce … contamination"(discussion.tex:20)没有本项目的实验证据支撑,只是设计意图。

### 2.8 "Planned but not run":E2 difficulty sweep 与 E4 contamination check【独立复算】

脚本:`e2e4.py`。

- **已构建**:`problems.json` 中 `variant=="sweep"` 11 题(S55-3…6、S56-3…6、S69-4…6,来自 3 个 seed),`sweeps.json` 登记 11 个,均有 reference/verify/answers/check 记录且 status ok;`e4_original` 22 + `e4_numbers` 22(22 个 seed),`e4/answers/` 22 个文件 status 全 ok(时间 12-03 14:03 – 12-04 23:02)。E4 两版答案相对差最小 5.6%(S54),19/22 的只改数字版答案 = 第一实例答案,S34/S35/S54 不同——与 `PROBLEM_CONSTRUCTION.md:228` 一致。
- **已冻结**:这 55 题在 `problem_set_frozen_1204/` 与当前 `problem_set/` 中逐字段相同。
- **未运行**:`schemeB-pilot/results/` 下只有 `e1/`;其中 7,679 个结果文件涉及的题号恰为 154 个 main 题,**没有任何 sweep/E4 题的结果文件**。文档亦称 "they have not started"(`task1-textbook/README.md:118`;`PLAN.md:389`)。注:`.gitignore` 排除了 `results/` 下 e1 以外的目录,所以 "从未运行" 只能证明到 "仓库中无结果 + 文档自述未开始"。
- 报告 appendix.tex:236 "A difficulty sweep (11 problems from 3 seeds at growing sizes) and a contamination check (22 seeds in original textbook wording versus changed numbers) are built and frozen with the main set but were not run" **与实测一致**。

### 2.9 pilot 阶段与正式题库的重叠【独立复算 + 直接观察】

脚本:`pilot_overlap.py`、`models.py`。

- pilot 题:`pilot/problems/problems.json` 16 题(P01–P16)、`schemeB-pilot/hard/problems.json` 10 题(H01–H10)。pilot 运行结果目录(`results/20261029-214335` 等)被 `.gitignore` 排除,不在仓库。
- **pilot 用的模型与正式被测模型的关系**:`pilot/models.json` 中标注 "PILOT ONLY" 的条目:`claude-sonnet`/`claude-sonnet-think` → model `claude-sonnet-5-5`;`deepseek-flash`/`-think` → `deepseek-flash`;`qwen-flash`/`-think` → `qwen3.8-flash`。即 **pilot 的 Claude 与 DeepSeek 与正式实验的两家被测模型是同一个 API model ID**(Qwen 不同:flash vs max)。旁证:`PLAN.md:194` 只对 Qwen 说明 "pilot 用的是 `qwen3.8-flash`,所以正式实验和 pilot 的 Qwen 结果不能直接对比";`CONSTRUCTION_PLAN.md:79` "pilot 里不开思考时…H04 的直接作答 Claude 和 DeepSeek 都是 0/6"。保留:pilot 结果不在仓库,`models.json` 的 pilot 条目是否在 pilot 之后被改过无法核实【推断】。
- 77 个 seed 中 5 个的抽中候选是 pilot 题(S11←P04、S36←H09、S47←P01、S51←P10、S57←H04);文档称另有 10 个 pilot 题的模型组由教材原版代表(`CONSTRUCTION_PLAN.md:232-233`)。我对这 5 对做文本与数字比较:题面文字不同(SequenceMatcher ratio 0.15–0.51)、数字集合不同、答案不同(如 P04 0.625 vs S11 0.8368/0.1230;H04 "区间概念教学" vs S57 "五个骰子教学",情境完全不同)。pilot 26 题与 main 154 题没有相同题面;答案数值巧合相同的只有 P07/P15 的 1/9 与 S69-2 的 2/18(不同题)。
- 结论:被测模型(至少 claude-sonnet-5-5、deepseek-flash)在 pilot 中做过**同一教材模型的早期版本**,但不是正式题库的题面/数字;正式题目未被 pilot 评测过。**但 pilot 结果影响了设计**:难题档划分理由、T3/T4 阈值锚点(§2.4 末)。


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


---

## 4. 团队自己记录的已知问题、TODO、未完成事项、风险说明【直接观察】

(代码里没有真正的 TODO/FIXME 注释:在 `task1-textbook/**/*.py` 中搜 `TODO|FIXME|XXX|HACK|workaround|known issue`,命中的只有名为 `todo` 的局部变量;`bench/seeds/S37.md:249` 的 "TODO" 是教材原文代码里的注释。以下均来自文档。)

**A. 未做/推迟的实验与分析**
- E2、E4 "先不做,等 Yibo 说开始(12/05)" —— `PLAN.md:389`;`task1-textbook/README.md:116-118` "they have not started";E1_REPORT.md:494-500。
- E3 全部失败案例标注、McNemar、强模型一致答案的歧义复查 —— E1_REPORT.md:501-506;`EXPERIMENTS.md:104` "还没做按种子的置信区间和配对检验…属于 E3"(CI 后来在 §9-10 给出,McNemar 仍未做)。
- Python 对照、坑点速查表、前沿模型上限参照 "Not decided yet" —— `task1-textbook/README.md:120-123`;`PLAN.md:393-396`;E1_REPORT.md:507-510。
- 口语版(题面自然程度)"之后再做(11/22)" —— `PLAN.md:60`。
- `PLAN.md:337-350` §9 的 14 条改进清单**全部是未勾选的 `[ ]`**(包括已实际完成的几条,说明清单未维护)。
- 时间表 "12/07–12/13:做 E2、E4 和错误标注" —— E1_REPORT.md:512;未见执行。

**B. 题库/流程的已知缺陷(团队自述)**
- 两份程序共用抄错的地图(S25、S29),改正后 S25 答案 0.688→0.614 —— `CONSTRUCTION_PLAN.md:484`;`PROBLEM_CONSTRUCTION.md:281`。
- S29 事实表漏写一条程序里有的规则,"写手核对没查出来,两份程序一致所以对答案也查不出;按分布判分时差 0.0028" —— `CONSTRUCTION_PLAN.md:494`。
- 16 题参考程序返回值与题面不符;"参考程序的返回值没有对照题面检查过";"以后出题要加的检查" —— `PROBLEM_CONSTRUCTION.md:282-291`;`CONSTRUCTION_PLAN.md:518-530`。事实表仍是旧名字,"重跑 `assemble.py` 会生成旧版本"(靠文件只读拦住)—— `:528`。
- "检查模型不解题…题面里残留的、只有解题时才会暴露的歧义查不出来,要等评测时从错误分析里找" —— `PROBLEM_CONSTRUCTION.md:292`(而错误分析 E3 未做)。
- 11/28 前 Claude、GPT 的检查 "一两秒、不思考就回答(之前 28 个通过的故事里有 19 个靠这样的检查)" —— `CONSTRUCTION_PLAN.md:474`(后改逐条对照并全部重查)。
- 靠猜得分的检查只覆盖几类猜测;"有几道题离先验只差 2–4%…余量不大";E4 原文版 S11(0.5)、S46(0.493)、S04(≈1)可被猜中 —— `PROBLEM_CONSTRUCTION.md:293`。
- 收敛规则把过程题截短,"仍比原题…简单" —— `PROBLEM_CONSTRUCTION.md:294`。
- 手算量是粗略估计;S69 有闭式 2/(c+1),"手算量可能高估真实难度";不同类别公式不可比 —— `PROBLEM_CONSTRUCTION.md:295`;`CONSTRUCTION_PLAN.md:354`。
- 基础档里有手算量远超 300 的题仍是 T1/T2,"写报告时要说明这一点" —— `CONSTRUCTION_PLAN.md:148`。
- S44 到不了 T4;5 个目标 T4 的第一实例落在 T3 —— `PROBLEM_CONSTRUCTION.md:172,296`。
- 工具小问题未改:量枚举路径的脚本 "不把 observe 算作截断,也不支持 marginalize,还会把概率为 0 的分支算进去(只影响合理性检查)";"放大的种子不检查答案是否碰巧等于一个简单的猜测";代价是否重抽 "两种做法并存" —— `CONSTRUCTION_PLAN.md:476`。`answers.py` 写不下超过 4300 位的分数,S57-2 的 Python 解取近似 —— `:486`。
- 模型族靠启发式合并,会漏会并过头(problang 第 4 章辖域模型)—— `SEED_CONSTRUCTION.md:252`;`CONSTRUCTION_PLAN.md:264`。G&S 从 PDF 切题可能合并或漏掉 —— `SEED_CONSTRUCTION.md:253`。"人工合并和资格审核由 Claude 逐条给出理由" —— `:254`。
- "事实表、两份程序和结构上的改动都出自 Claude,被测模型里也有 Claude" —— `PROBLEM_CONSTRUCTION.md:280`。
- Gemini 免费层:11/23–11/28 提交内容 "可能被用来改进 Google 的产品、可能被人工审核员读到;具体哪几次…分不清" —— `CONSTRUCTION_PLAN.md:542`;`PROBLEM_CONSTRUCTION.md:297`。
- 许可证:probmods、agentmodels、problang 无许可证声明,"公开发布题库前要先问作者" —— `PLAN.md:411`;appendix.tex:352("we will ask the authors before any public release of the problem texts")。**注意:题面已在公开仓库的 `Yibo-task1-textbook` 分支上(`build_problems/problem_set/problems.json`、`bench/seeds/S*.md` 含教材原文摘录)。是否已征得作者同意,仓库内无记录【无法判断】。**

**C. 评测侧的已知问题(与题库相关的)**
- 试跑时 DeepSeek/GLM/Qwen 仍发 temperature 0,"Yibo 决定不重跑";出题阶段这三家也用 0 —— `EXPERIMENTS.md:31`;`PLAN.md:177`。
- Qwen thinking-off(按量接口)与 thinking-on(Token Plan)走两个接口;Token Plan 条款 "只允许在编程和智能体工具里交互式使用,批量脚本调用可能导致 key 被封;Yibo 知道这一点" —— `PLAN.md:186`;`EXPERIMENTS.md:136`。(注:`pilot/models.json` 当前 `qwen` 两个设置的 `base_url`/`api_key_env` 都已指向 Token Plan,即仓库中的配置不再能复现 thinking-off 当时用的端点。)
- Gemini/GLM 的 thinking-on 缺失作答 "不是随机的,而是排在最后的种子" —— `EXPERIMENTS.md:175`(GLM 后补齐)。
- Claude off S77 第 0 次采样:分布全对但关键概率记成 no answer(60 s 上限),"按原样算错" —— `EXPERIMENTS.md:364`;E1_REPORT.md:426。
- 超时请求是否计费未知 —— `EXPERIMENTS.md:49,102,208`。
- "每个设置只跑了一轮…T1、T2 每题只答一次,这两档的区间很宽";"写 WebPPL 的优势依赖报错反馈" —— E1_REPORT.md:427-432。
- `.gitignore`(注 "Not shared (Yibo, 2026-12-06)")排除了:10 月 pilot 结果、12/04 试跑、冒烟测试、12/05 更正前备份 `e1_before_fix_1205/`、作废的核对 `superseded_*`、运行日志 `*.log`、`budget_monitor.log`、`concurrency_log.jsonl`、`docs/checkpoint*.md`、`CLAUDE.md` —— `task1-textbook/.gitignore:5-16`;`task1-textbook/README.md:80-90`。这些正是核实 "冻结先于评测"、"更正前后对比"、"试跑内容" 所需的原始证据。

**K. 我发现、文档未记录的证据缺口**
- 报告里 textbook 的 cluster-bootstrap 区间、"去掉自家题 ≤1.9pp"、agreement 表的**生成代码不在任何分支**:appendix.tex:76,164 注释写 "generated by scripts/make_tables.py",但所有 ref 的文件名中都没有 `make_tables`;Yibo 分支 `git grep -i 'bootstrap|McNemar'` 只命中 docs;main 的树只有 `Report/`、`README.md`、`LICENSE`、`.gitignore`。checklist.tex:72 却称 "The repository contains … the scripts that produce every figure and table"。
- Textbook 的题库与逐次结果只在未合并的 `Yibo-task1-textbook` 分支上(`git merge-base --is-ancestor ad6db0c main` 为否;main 上 `task1|textbook` 路径数为 0)。
- checklist.tex:72 / appendix.tex:353 称 "raw model responses are not released";但 Yibo 分支的 `results/e1/**.json` 含完整 `response` 与 `attempts[].response` 字段(原始模型回复)。两处表述与分支内容不一致(是否算 "release" 取决于最终合并什么)。

---

## 5. 敏感信息扫描【独立复算】

- 方法:对 `wt_yibo` 全树(含 7,679 个结果 JSON 与 check 记录)用正则搜常见密钥形态(OpenAI/Anthropic 式 `sk-…`、Google `AIza…`、AWS `AKIA…`、GitHub `ghp_/github_pat_`、Slack `xox?-`、PEM 私钥头、`Bearer <长串>`、智谱式 `<32hex>.<16字符>`),以及 `(api_key|secret|token|password|authorization) = "<≥12 字符>"` 形式的硬编码赋值;并对 mirror 的 `Yibo-task1-textbook` 与 `main` 两个 ref 做 `git grep`;另查所有 ref 历史中新增过的 `.env*`/credential/pem 文件。
- 结果:**未发现疑似 API key/凭据**(三类扫描均 0 命中)。历史上被提交的 env 类文件只有 `*.env.example`(根 `.env.example`、`task1-textbook/pilot/.env.example`、`poker/.env.example`、`liars-dice/.env.example`);我查看了前两个:只有变量名,值为空(根文件 `QWEN_TOKEN_PLAN_BASE_URL` 一行为一个 URL 占位值,非密钥)。`pilot/models.json` 只引用环境变量名(`api_key_env`),`_comment` 写明 "Never put keys in this file"。
- 低敏感度提示(非凭据):`task1-textbook/pilot/models.json:172,193,237,288`(及 `:173,194` 的 `_previous_endpoint` 相关行)和 `task1-textbook/pilot/README.md`(1 处)含阿里云 Model Studio **工作空间专属的端点主机名**(账户级标识,不是密钥);结果 JSON 的错误信息中可能含服务商返回的账户状态文字(如余额不足),未见密钥。
- 局限:正则扫描不能保证发现非常规格式的密钥;未扫描二进制文件(pptx/pdf)内部。

---

## 6. 声明 vs 实测:汇总(按严重度)

**高(影响研究诚信表述或关键结论的证据链)**
1. "Tiers and problems were frozen before any tested model saw them"(benchmark.tex:21;appendix.tex:230;README;FROZEN.txt)——字面不成立:(a) 六个被测模型就是写手与检查者,冻结前读过事实表与题面(§2.3);(b) 12/04 用全部 12 个被测设置试跑过 S11、S60-2,结果未入库,与冻结的先后无法确定(§2.3);(c) pilot(10 月)用 `claude-sonnet-5-5`、`deepseek-flash` 跑过 pilot 题,其结果被用来定难题档划分与 T3/T4 阈值锚点(§2.4、§2.9)。"在被测模型被**评测**于正式题目之前冻结(除 2 题试跑)" 这一较弱表述与文件内时间戳相符(最后一次出题调用 12-04 23:05:46;E1 首次调用 12-05 00:10:03 −05:00),但 git 只有 12-05 的单次提交,不能独立证明。
2. 12/05 的 16 题参考答案重命名发生在看到全部 E1 结果之后,且使 thinking-on 的结论从 "两法相近"(Δ −4.4…+6.6)变为 "WebPPL 显著更好"(+5.8…+14.6)(`EXPERIMENTS.md:310-319`)。我核实:更正只动了 16 题的 `reference`/`query` 与 truth 的键名,概率、关键答案、题面、return_spec 均未变,新名字与题面/return_spec 一致;性质上是修正判分器错误而非改题,团队保留并披露。但更正前备份 `e1_before_fix_1205/` 未入库,更正前的逐条判分只能从结果文件里的 `regraded_1205` 字段看到(369 个文件)。报告正文对这次更正的影响幅度未作说明(只在附录一句话)。
3. "computed twice, in Python with exact rational arithmetic and by a hand-written WebPPL program"/"independent Python solution in exact fractions"——(a) 48/154 道 main 题的 Python 解是浮点实现;(b) 参考程序由 Claude/脚本生成,非手写;(c) 两份程序同一作者(Claude)同一事实表,团队记录过共同失效(S25/S29)。一致性本身成立(165/165,TV<1.6e-12),我按题面独立重算的 9 题也全部吻合。
4. LLM 使用披露不完整:checklist.tex:219 称 LLM 只用于 "write the textbook problem texts … and to cross-check them; every answer is computed by exact programs, not by an LLM";实际事实表、参考程序、Python 解、选种去重与资格审核(155 抽中删 78)、放大/缩小决定均由 Claude 完成,"全流程 AI 自动化,组员不参与"(`CONSTRUCTION_PLAN.md:536`)。无人工独立验题环节(原定盲解+组员裁决已取消)。
5. 分析代码与数据的可得性:textbook 的 bootstrap/自家题排除/agreement/制表脚本不在任何分支;题库与结果不在 main(§4-K)。与 checklist.tex:72、introduction.tex:35 的 "We release … analysis code" 不符(以当前仓库状态计)。

**中**
6. Proposal 级承诺未完成:Python control(根 README:30)、难度随规模变化(E2 未运行)、污染检查(E4 未运行)、失败案例人工标注(E3)、容差敏感性、McNemar、写手×作答交互、MacKay/K&F/Blitzstein 三本书未用;6 家模型中 Gemini、Qwen 的 thinking-on 未完成。报告对 Python control、E2/E4、Gemini/Qwen 有如实说明;对容差敏感性、McNemar、E3 未提。
7. "77 seeds were drawn by stratified random sampling within fixed quotas … After eligibility filtering and deduplication"——抽取可复现(我独立重放 1,090 个候选状态全同),但:名额迭代调整过;gs·process 与 bnlearn 是全取;资格审核在抽取之后、由 Claude 执行、删掉 50%。"without looking at any model's results" 在可见记录内成立(审核理由中无模型表现),但难题档划分规则引用了 pilot 结果。
8. "about 715 Grinstead and Snell exercises" 实为 695;"147/74/55/294" 是 survey 的代码块数而非候选数(候选为模型族)。
9. "For the 52 hard-tier seeds, the second instance changes the problem size so that the pair straddles the T3/T4 boundary"——只有 36/52 对跨线;12 对同在 T3、4 对同在 T4。
10. Textbook 的 "Answer: one probability"、"τ(p) on the queried probability"——19/154 题的关键答案是期望值(>1 或为金额/步数)。
11. "The information in the prompt … stay fixed"——WebPPL 提示多了 `return_spec`(点名要返回的隐变量与取值名)和速查表;direct 多一行显式 Question。题面本身相同(154/154 的 question 逐字含于 description)。
12. 污染:E4 未运行,"new numbers and stories reduce … contamination" 无本项目实验证据;展示稿 "nothing to memorize" 过强。

**低**
13. 文档内部陈旧数字:`PROBLEM_CONSTRUCTION.md:205`(37/11/4 应为 36/12/4)、附录 B `:403`(S56-2 应为 15 次)。
14. `PLAN.md` §9 清单全部未勾选;"正式跑前用约 10% 的题试跑" 实际只跑 2 题。
15. 展示稿 5 张内容页为空、"up to three times" 表述、CI 在不同文档间的末位差异。
16. `models.json` 含账户专属端点主机名(非密钥)。

**一致/已核实的声明(不应淡化)**:77/154/58-70-26/26-24-60-44/362/52-25 全部精确一致;tier 规则 0 例违反;冻结与更正后的 SHA-256 与文件吻合;16 题更正确为仅改名;165 题双解一致;writer 轮换均衡、checker 均来自其他家族且与调用记录吻合;没有因检查未过或模型表现而删题的记录;E2/E4 确已构建冻结且仓库中无任何运行结果;E1 的 7,679 个提示全部逐字使用冻结题面;抽样 9 题独立重算全部吻合;未发现凭据泄漏。

---

## 7. 无法核实的范围

- 原始 Proposal 原文(文件不在仓库)。
- 12/04 冻结时刻的仓库状态、试跑(trial-1204)的时间与内容、10 月 pilot 的结果、12/05 更正前的备份、作废的核对记录、运行日志——均被 `.gitignore` 排除;git 历史只有 12-05 的单次提交。
- 文档各次修订的真实时间(只能依赖文内日期)。
- 题面是否 "每题都无歧义且唯一确定答案":我只独立重算了 9/154 题(按固定哈希规则抽样);其余 145 题仅验证了两份团队程序彼此一致。
- 16 题更正中非被查询名字的映射(未逐题对照题面)。
- AA 智能指数、各家价格、Gemini 免费层条款等外部事实(未联网)。
- Python 解/参考程序是否曾被人类审阅(文档称全流程 AI 自动化;无人审记录)。
- 是否已就无许可证来源征得作者同意。
- PDF 版展示稿(未解析;假定与 pptx 相同)。

---

## 进度

已完成:文档通读(PLAN、CONSTRUCTION_PLAN、PROBLEM_CONSTRUCTION、SEED_CONSTRUCTION、EXPERIMENTS、E1_REPORT、三个 README、报告 benchmark/appendix/protocol/discussion/introduction 及 checklist 的 Justification 行);题库规模/分类/冻结 diff/时间线;选种独立重放;双解一致性全量复算与 9 题独立重算;writer/checker 全量核对;提示信息对等性;E2/E4 状态;pilot 重叠;展示材料提取;已知问题汇编;敏感信息扫描。
未做:`related_work.md` 未细读;`guesses.py`/`draw_numbers.py`/`bif.py` 的逻辑未逐行审;E4 题面与教材原文 "一字不差" 的声明无法核对(教材原文不在仓库);results.tex 中与 textbook 相关的数值由另一位审计人负责。

脚本清单(`audit/scripts_construction/`):`stats.py`、`freeze_diff.py`、`timeline.py`、`selection.py`、`survey2.py`、`answers_check.py`、`verify_float2.py`、`recompute1.py`–`recompute4.py`、`check_stats.py`、`leak.py`、`leak2.py`、`e2e4.py`、`pilot_overlap.py`、`models.py`、`fix_names_check.py`、`prompt_vs_frozen.py`、`pptx_text.py`、`misc.py`(另有 `peek*.py`、`show.py`、`pick.py` 等探查脚本)。

