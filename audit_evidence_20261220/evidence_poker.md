# evidence_poker.md — Texas Hold'em 实验分支只读审计证据

- 审计对象:分支 `fengyu/poker-baseline` @ `6b1315c585f3f4be6c4affa6a25d47afc1f6cb1b`(检出 `audit\wt_poker`),祖先 `fengyu/dataset-feasibility` @ `1789aa4`;对照的报告草稿为 main @ `7367420`(`audit\wt_main\Report`)。
- 审计方式:只读。未联网、未调用 API、未安装依赖、未运行 Docker/WebPPL、未修改 `wt_*` 与 `mirror.git`。所有脚本与输出在 `audit\scripts_poker\`。
- 标注约定:【直接观察】=读到的文件内容;【独立复算】=我用自写脚本算出的结果;【推断】=由证据合理推出但未直接验证;【无法判断】=仓库内无可用证据。
- 路径均相对于分支根(`poker\...`、`Feasibility\...`)或 `Report\...`(main)。

---

## 0. 结论速览

1. **数字层面:全部一致。** 报告草稿中所有 Hold'em 数字(`full_results.tex` 16 行、results/appendix 中的各项计数、CI、token 比)都能从 `poker\results\cases.csv`/`attempts.csv` 逐样本记录独立复算出来,0 处不一致(3 个 per-cell CI 端点与"精确 bootstrap 分位数"差一个离散步长,属 Monte Carlo/离散性,见 §3.3)。
2. **参考答案层面:全部正确。** 我用自写的 7 张牌评估器和 fractions oracle 重算了 252 个候选手的 category/outcome/turnCategory 与 68 题(含 pilot)的后验、call EV、最优动作,与 `answers.jsonl` 精确相等。
3. **可验证深度的上限:**公开的是"脱敏后的逐样本评分表"。原始模型响应、生成的 WebPPL 源码、journal、request manifest、semantic 诊断文件、花费账本、时间戳均不在仓库(`poker\.gitignore` 忽略 `runs/`)。因此"预测值→判分"这一段已独立验证;"模型输出→预测值/状态/ token/语义探针"这一段**无法验证**。
4. **主要问题是表述与设计层面,不是数字造假:**(a) results.tex 把 DeepSeek river 45→26 归因于"程序跑不起来",但该格 19 个失败中 13 个是"跑通但答错";(b) two-street 是事后、选板、n=8 boards 的探索性补充,+14.1pp 对容差与模型构成敏感,且决策准确率方向相反,报告未提;(c) Hold'em 的 repair 反馈是白名单脱敏诊断而非原始报错,报告协议表未披露;(d) pilot 板实际有两块(P01、S00)且 pilot 结果未公开;(e) Hold'em 成本未报告。

---

## 1. 运行台账

### 1.1 逐样本文件的性质【直接观察】+【独立复算】
- `poker\results\cases.csv`:976 行 × 48 列,一行 = 一个 (dataset, model, setting, case, method) trial;`poker\results\attempts.csv`:1,122 行 × 24 列,一行 = 一次模型回复。脚本 `explore1.py` 输出:`(976, 48) (1122, 24)`,重复键 0。
- 两文件**确为逐样本**,含最终预测三元组 `prediction_win/tie/lose`(仅 valid trial)、状态、token、延迟、`reversed`/`reweighted` 探针标志。**不含**:原始回复文本、提取出的程序源码、反馈诊断文本、时间戳(`called_at`)、provider response id、endpoint。
- 仅含 `split=evaluation`、`protocol=poker-v3`、`sample=0`;position 为 P02–P16 与 S01–S08(无 P01/S00)。

### 1.2 "sanitized" 的含义【直接观察】
- `poker\export_results.py` L58–104:从私有归档 `poker/runs/full-v3`、`poker/runs/styles-v1` 的 journal 中只导出选定字段;L62 断言 evaluation trial 无 transport 事件、L70 断言无 truncation、L55–57 断言 `(provider, response_id)` 唯一且 `returned_model == model_id`。
- `poker\results\INTEGRATION.md` L56:"Never include API keys, raw journals, prompts or generated code in the handoff."`poker\README.md` L77:"Keep `runs/`, credentials, traces and raw replies local."
- `poker\.gitignore`:`node_modules/`、`runs/`、`.env*`、`*.local.json`。根 `.gitignore`:`/Datasets/`。
- 被脱敏/未入库的是:`requests.jsonl`、`reservations.jsonl`、`calls.jsonl`(原始回复)、`responses.jsonl`(提取源码、trace、诊断)、`failures.jsonl`、`scores.jsonl`、`team.jsonl`、`summary.jsonl`、`contrasts.jsonl`、`spending.jsonl`、`diagnostics-evaluation*.jsonl`、Docker 输出。

### 1.3 运行标识与参数
| 项 | 值 | 证据 |
|---|---|---|
| 运行目录(run id) | `poker/runs/full-v3`(river)、`poker/runs/styles-v1`(two-street),均未入库 | 【直接观察】`export_results.py` L13–16;`PROTOCOL_V3.md` L129;`STYLES.md` L65 |
| manifest SHA-256 | `8b8dc30f…37842a`(768 行)、`a52aba3e…d475c6`(320 行) | 【独立复算】`regen_manifest.py`:把 `benchmark.py/styles.py/plan.py/v3.py/protocol.json/data` 复制到 `scripts_poker\pkgcopy` 后离线重建 `requests.jsonl`,两个哈希**均 MATCH**。说明入库的 prompt、数据、协议能逐字节重现文档声称的 manifest |
| 模型标识 | `claude-sonnet-5-5`、`gpt-6.1-terra`、`deepseek-flash`、`glm-5.2` | 【直接观察】`plan.py` L10–15;`attempts.csv` 列 `model_id` |
| thinking 控制 | Claude off=`thinking:{type:between_tools}`+`effort:medium`,on=`adaptive`;GPT off=`reasoning_effort:none`,on=省略;DeepSeek/GLM=`disabled`/`enabled` | 【直接观察】`plan.py` L18–27;重建 manifest 的 `native_control_preview` |
| max tokens | 16,000(off)/ 64,000(on) | 【直接观察】`protocol.json` L21 |
| temperature | 省略(null) | `protocol.json` L20 |
| API timeout | 600 s / 1,800 s | `protocol.json` L19 |
| 程序时限 | 60 s(`timeout -k 2 60`),Docker client 80 s | `Dockerfile` L9;`isolated.py` L43 |
| repair | 最多 2 次(共 3 次生成),仅 WebPPL | `protocol.json` L12;`run.py` L134;`journal.py` L44–45 |
| transport 重试 | 每次调用最多 2 次不变重试(`MAX_RETRIES=2`),不计入 program attempt | `run.py` L19、L70–109 |
| 并发 | Claude 2 / GPT 2 / DeepSeek 4 / GLM 3,Docker 2 | `run.py` L18、L168 |
| 运行日期 | 公开数据无时间戳。边界:v3 代码引用的 dice 提交 `977d174` 提交于 2026-12-20 07:05(-0500);结果提交 `6b1315c` 于 2026-12-20 16:42:42 | 【直接观察】git log;【推断】river pilot+评测、supplement 设计+pilot+评测都发生在 12 月 19–20 日之间,很可能集中在 12 月 20 日 |

### 1.4 各 cell 台账【独立复算】(`recompute.py` → `scripts_poker\poker_cells.csv`;调用数来自 `deep.py` §D)
计划数 = 实际数(每 cell Direct n + WebPPL n,无缺失、无 pending)。`calls` = Direct 回复数 / WebPPL 回复数(含 repair)。

| bench | model | think | n | Direct✓ | First✓ | Final✓ | first ran | fed back | recovered | never ran | ran wrong | calls D/W | tokens D | tokens W |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| river | Claude | off | 45 | 45 | 45 | 45 | 45 | 0 | 0 | 0 | 0 | 45/45 | 51,251 | 58,558 |
| river | Claude | on | 45 | 45 | 45 | 45 | 45 | 0 | 0 | 0 | 0 | 45/45 | 65,135 | 72,929 |
| river | GPT | off | 45 | 41 | 40 | 45 | 40 | 5 | 5 | 0 | 0 | 45/54 | 22,656 | 46,870 |
| river | GPT | on | 45 | 45 | 40 | 45 | 40 | 5 | 5 | 0 | 0 | 45/50 | 33,652 | 57,088 |
| river | DeepSeek | off | 45 | 45 | 20 | 26 | 27 | 18 | 6 | 6 | 13 | 45/76 | 63,698 | 71,505 |
| river | DeepSeek | on | 45 | 45 | 40 | 43 | 41 | 4 | 3 | 1 | 1 | 45/50 | 77,708 | 195,087 |
| river | GLM | off | 45 | 34 | 22 | 33 | 27 | 18 | 11 | 6 | 6 | 45/72 | 49,352 | 73,463 |
| river | GLM | on | 45 | 45 | 33 | 45 | 33 | 12 | 12 | 0 | 0 | 45/58 | 346,420 | 428,434 |
| two-street | Claude | off | 16 | 16 | 15 | 16 | 15 | 1 | 1 | 0 | 0 | 16/17 | 34,984 | 29,906 |
| two-street | Claude | on | 16 | 15 | 14 | 14 | 16 | 0 | 0 | 0 | 2 | 16/16 | 51,137 | 30,922 |
| two-street | GPT | off | 16 | 1 | 13 | 14 | 13 | 3 | 1 | 2 | 0 | 16/22 | 11,885 | 27,460 |
| two-street | GPT | on | 16 | 14 | 11 | 16 | 11 | 5 | 5 | 0 | 0 | 16/21 | 26,175 | 32,170 |
| two-street | DeepSeek | off | 16 | 16 | 0 | 6 | 2 | 14 | 6 | 8 | 2 | 16/41 | 55,551 | 62,803 |
| two-street | DeepSeek | on | 16 | 16 | 13 | 15 | 14 | 2 | 2 | 0 | 1 | 16/18 | 95,942 | 88,305 |
| two-street | GLM | off | 16 | 3 | 6 | 9 | 7 | 9 | 3 | 5 | 2 | 16/30 | 40,905 | 48,053 |
| two-street | GLM | on | 16 | 16 | 13 | 16 | 13 | 3 | 3 | 0 | 0 | 16/19 | 409,440 | 125,472 |

合计:976 trial、1,122 回复(river 720+90 repair;two-street 256+56 repair),总 token 2,884,916,API 延迟串行合计约 4.63 h(并发下墙钟更短)。

### 1.5 异常/重试/截断【独立复算】(`deep.py` §B、§D;全量 1,122 行,非抽样)
- `raw_status`:ok 948、runtime 174;**无** syntax / timeout / missing_output / api_error。WebPPL 的 `invalid_output` 0 次。
- `stop`:全部 `stop`(877)或 `end_turn`(245);无 `length`/`max_tokens`。最大输出 token:off 5,217(上限 16,000),on 34,779(上限 64,000)→ **无截断**。
- API 延迟最大 317.1 s(GLM-think),远低于 600/1,800 s;Docker 最大 1.91 s → **无超时**。
- Direct `invalid_output` 4 次,全部 GLM thinking-off:`P06-omniscient`、`S02-check-persistent`、`S04-check-independent`、`S07-bet-persistent`(输出 token 513/4,754/5,217/1,628)。无预测值,无法知道是缺 FINAL ANSWER、和不为 1 还是其他。【无法判断】
- 拒答:数据中无独立类别。【无法判断】是否存在(若有会落在 Direct invalid_output 的 4 例内)。
- transport 重试 / provider error:`INTEGRATION.md` L23 称 "Neither held-out poker archive had one";`export_results.py` L62 会在有 transport 事件时报错。公开数据无 `failures.jsonl`。【无法判断】(仅有代码断言作为间接证据)。
- reasoning token:Claude off 全为 0;GPT off 全为 0;DeepSeek/GLM off **未报告**(空)。Claude "thinking on" 为 adaptive:two-street WebPPL 16 次调用 reasoning 全为 0;river WebPPL 45 次中 13 次为 0,river Direct 45 次中 8 次为 0。即 Claude 的部分 "thinking on" 回复实际没有思考 token。

### 1.6 v1 / v2 / v3 的区别与历史结果【直接观察】(git 只读)
分支独有 6 个提交,均**只增不删**(`git log --diff-filter=DR` 无输出):

| 提交 | 时间(-0500) | 内容 |
|---|---|---|
| `1789aa4` | 12-03 18:51 | Feasibility(PokerBench/PHH/Tenhou) |
| `d1fad65` | 12-17 23:35 | 离线 benchmark:`data\{positions,cases,answers}.jsonl`、oracle、`reference.wppl`;`protocol.json` 全 null |
| `2da4b2c` | 12-19 11:05 | native runner;`protocol.json`:`primary_extraction: strict`、`team_output_schema: poker-v1`、tvd_0.001、16k/64k、2 repairs |
| `cc5d0c6` | 12-19 11:26 | Docker 校验 48 题、识别 parser error |
| `8042d49` | 12-20 16:42:42 | v3:`v3.py`、`journal.py`、`report.py`、`semantic.py`、`styles.py`、two-street 数据 |
| `6b1315c` | 12-20 16:42:42 | 结果 CSV、图、`integrate.py`、文档 |

- v1/v2 prompt(`benchmark.py` L172–185 "Frozen v1/v2 user message"):Direct = "Return only one JSON object. Give no code or explanation."(只给答案);WebPPL = 模型自己写 `Infer` 并 `console.log('RESULT_JSON:…')`;无 primer。
- v3(`v3.py` L20–47):Direct 允许逐步推理 + `FINAL ANSWER:` 行;WebPPL 只定义 `var model`,harness 注入 `hands` 并做 enumerate;加入团队统一 primer;提取规则放宽(Markdown 标记);repair 反馈改为白名单诊断。
- `PROTOCOL_V3.md` L20–24:`runs/full-v1/` 是"incomplete DeepSeek pilot";`runs/full-v2/P01-four-models.md` 汇总"all 48 revised trials from 73 API calls";v2 下 "Claude Direct scored 1/6 under strict JSON extraction and 6/6 when surrounding prose was accepted";"GLM exhausted both repairs on all six programs"。`check_docker.py` L105 期望 full-v1 16 次调用、full-v2 73 次调用。
- **v1/v2 结果从未进入 git 历史**(`git log --all -- poker/runs '*responses.jsonl' '*calls.jsonl' …` 在本分支无命中;唯一命中是 textbook 的 `ad6db0c`)。v1/v2 只在文档中被描述,且都只跑了 P01。`README.md` L30:"Do not reuse v1/v2 runs for v3 collection."
- 最后两个提交的 author/committer 时间完全相同(16:42:42),即 v3 运行代码、two-street 数据集和全部结果是同一时刻一次性提交的 → git 历史不能证明"代码/数据先冻结、后运行"。【直接观察】

### 1.7 "One further board served as a development pilot and is excluded" 的依据
- 【直接观察】`plan.py` L69:`split = "pilot" if position_id in ("P01","S00") else "evaluation"`;`README.md` L30、L93;`PROTOCOL_V3.md` L30–35("P01 informed the protocol and must be reported separately");`STYLES.md` L7–10、L42(S00 = source row 5936,4 题 64 trial);`results\README.md` L15("P01 and S00 are excluded")。
- 【直接观察】river 数据文件自 `d1fad65`(12-17)后未变(`git log d1fad65..6b1315c -- poker/data/{positions,cases,answers}.jsonl` 为空);P01 是哈希序第一块板(`benchmark.py` L58、L82),不是事后挑选。
- **与报告的差异**:appendix.tex L260 说 "One further board";实际 pilot 板有**两块**(P01:3 题/48 trial;S00:4 题/64 trial),另有 v1/v2 在 P01 上的早期试跑。pilot 结果均未公开。【直接观察】+【无法判断】(pilot 数值)

---

## 2. 代码路径审查

### 2.1 Prompt【直接观察】+【独立复算】(重建 manifest 后打印了 `P02-private`、`S01-check-persistent` 的 Direct/WebPPL prompt)
- Direct 与 WebPPL 的 "Problem:" 段完全相同(同一个 `problem(case)` / `styles.problem(case)`,`v3.py` L22)。每个候选手都给出 weight、对手 category、hero outcome(two-street 另给 turn category)。**不含参考答案、公式或选板信息。**
- Direct 末尾示例 `{"win":0.25000000,"tie":0.15000000,"lose":0.60000000}` 标注 "illustrative numbers only";【独立复算】(`hypotheses.py`)该三元组不等于 68 个参考答案中的任何一个。
- 信息差异:WebPPL 额外获得 harness 注入的 `hands` 数组(`v3.py` L88–97),不需要手抄表格;Direct 要求 ≥8 位小数。
- **标签词汇不一致(设计瑕疵)**:规则文本写 "one pair"、"trips or better",而表格/`hands` 的 category 取值是 `pair`、`trips`、`straight`、`flush`、`full house`…(`benchmark.py` L17–18、L24–26;`styles.py` L164)。按字面做查表的程序会静默算错。见 §5.3 的数值印证。

### 2.2 Repair 循环【直接观察】
- `run.py` L132–143:每 trial 最多 3 次生成;`journal.py` L44–45 `terminal`:Direct 一次即终止;WebPPL 在 `status=="ok"`(得到合法分布,**不论对错**)或第 3 次后终止。
- 触发条件:`isolated.execute_model` 返回 `missing_output`(无 `var model = function()`)、`syntax`、`runtime`、`timeout`、`invalid_output`(额外 stdout、返回值不是 win/tie/lose、标签重复、和不为 1)。→ **wrong-type 会被修**(与 appendix 表 L47 "Repair of wrong return type: yes" 一致)。
- 反馈内容:`v3.py` L100–110 + `plan.py` L104–134。只回传**白名单匹配到的错误片段**(8 个正则),否则给通用句("WebPPL execution failed without a recognized diagnostic." / "WebPPL could not parse the program.");不回传源码片段、stack trace、目标值。
  - **与报告的差异**:protocol.tex L17 "sent back with its error message"、appendix.tex L316–324 的反馈模板(`{error}`)描述的是 textbook 的做法;Hold'em 的反馈是脱敏诊断且措辞不同。appendix 表 `tab:protocol` 未列出这一差异。对 Hold'em 内部的配对比较无影响,但会影响跨任务比较 repair recovery。实际有多少次反馈落在"通用句"上 → 诊断文本未公开,【无法判断】。
- transport 失败不消耗 program attempt(`run.py` L70–109)。

### 2.3 执行与隔离【直接观察】(未实际运行)
- `isolated.py` L37–41:`docker run --rm --pull=never --network=none --read-only --user=1000:1000 --cap-drop=ALL --pids-limit=64 --memory=512m --cpus=1 … -i poker-webppl:0.9.15-v2`;`Dockerfile` L9 `timeout -k 2 60`,返回码 124 → `timeout`。
- harness(`v3.py` L92–97):`Infer({method:'enumerate'}, model)`,输出 `[label, exp(score)]`;缺失标签补 0(`isolated.py` L81)。

### 2.4 判分【直接观察】+【独立复算】
- `score.py` L22–59 `parse`:三键齐全、数值在 [0,1]、`|sum-1| ≤ 1e-6`(Fraction 精确比较);L62–75 `metrics`:TVD = ½Σ|err|,`tvd_pass = tvd ≤ 1/1000`(含等号);`strict_pass`:max err ≤ 1e-6;`textbook_pass`:每分量 err ≤ max(0.0005, 0.02×target);`action = call if pred_ev ≥ 0`;`decision_correct = action ∈ optimal`(EV=0 时两者皆对);`regret = max(0,true_ev) − (true_ev if call else 0)`。
- Direct 提取(`v3.py` L64–76):取**最后一个能通过校验的** `FINAL ANSWER` 标记对象;无标记时才用"唯一 JSON 对象"回退。
- 失败计分:invalid / 耗尽 repair 的 trial 留在分母里记为错(`report.py` L70–104;`summarize.py` L84–116);decision 同样记错。
- first vs final:first = 第 1 次生成的判分;final = 最后一次。`final − first = recovered` 被两处代码断言(`report.py` L81;`summarize.py` L113)。
- 【独立复算】`recompute.py` §1:对全部 944 个 valid 最终预测,用**我自己的参考答案**重算 TVD、tvd_pass、strict、textbook、action、decision_correct、regret、sum 检查、optimal、target → 与 `cases.csv` 对应列 **0 处不一致**。(`call_ev_error` 列未复核。)

### 2.5 Semantic 检查【直接观察】
- `semantic.py` L14–18:`reversed` = 候选手数组反序;`reweighted` = **第一手**的 weight ×3;每种编辑都用 oracle 重算参考(L27–29),TVD ≤ 0.001 记 pass。
- 适用范围:所有 `status=="ok"` 且源码含 `\bhands\b` 的程序(L40–41)——"提到 hands" 只是启发式;README L135 自述 "Passing these checks cannot prove the program followed the required algorithm"。
- 结果存放:私有 `runs/*/diagnostics-evaluation.jsonl`;公开的只有 `cases.csv` 的 `reversed`/`reweighted` 两列(`export_results.py` L47–51、L99–103),且 `export` 断言每个 valid WebPPL trial 恰有两个探针。
- 重跑需要程序源码 → 我**无法重跑**,只能核对公开标志的计数(§3.4)。

### 2.6 缓存/恢复/journal【直接观察】
- `journal.py` L35–36:request key = hash(cfg, request 行, attempt, endpoint URL, 完整 payload);L55–128 恢复时逐条校验 key、checksum、输入、model_id、提取源码一致性,不一致即报错;`run.py` L196–197 单写者锁。river 与 two-street 使用不同目录、不同 request id(P../S..),数据集不同时 `evaluate` 拒绝混合(`score.py` L84–85)。
- 设计上未见跨运行污染路径。实际归档未公开 → 【无法判断】运行中是否发生过人工干预。

### 2.7 mock / 硬编码 / 静默回退【直接观察】
- `patch(...)` 只出现在 `test_*.py`、`check_docker.py::synthetic`、`check_styles.py::synthetic`(临时目录、假凭据、断言不发 HTTP)。生产路径(`run.py/native.py/isolated.py/score.py/report.py`)无 mock、无 host 执行回退(`isolated.py` 只走 Docker)、无网关回退(`native.py` L71–73 禁止重定向)。
- `figures.py` L172 有一句硬编码脚注("Original recovered 42/62 … in 90 calls. Supplement recovered 21/37 … in 56 calls."),数值与复算一致;其余图数据读 `summary.csv`/`team_comparison.csv`(L259–264)。
- 未发现漏算失败:16 个 cell 的分母均为 45 / 16,全部 trial 在表内。

### 2.8 其他两个任务的数字如何进入 `team_comparison.csv`【直接观察】+【独立复算】
- `results\integrate.py`:**读文件,不是硬编码**。`dice()`(L56–77)读 `liars-dice/results/{sonnet55_72,terra_72,deepseek_72}/cases.csv`;`textbook()`(L87–122)读 `task1-textbook/schemeB-pilot/results/e1/costs.csv`、`summary.md` 和每个 `repair/<model>/<problem>__<sample>.json`;`snapshot()`(L22–26)要求兄弟检出恰好在 pin 的提交(dice `977d174…`、textbook `ad6db0c…`)。入库的 `team_comparison.csv` 是那次 `--rebuild` 的快照;不带 `--rebuild` 时只校验 CSV 自洽。
- 【独立复算】`check_team.py`:去掉 git 检查后,把同样的逻辑跑在 `wt_dice`(tip `44115c7`)和 `wt_yibo`(tip `26837bb`)上。先用 `git diff --stat` 确认所读文件在 pin 与 tip 之间未变(dice 仅删除 `sonnet55_72/ablation24/*`;textbook e1 无变化)。结果:14 行(6 dice + 8 textbook)× 11 个计数 **全部一致**。
- `INTEGRATION.md` L47:GLM 的 dice 只有 12 题 pilot,被排除。而最终报告 `full_results.tex` 已含 GLM dice n=72(dice 分支后来新增 `glm_off_72`、`glm_on_webppl_72`、`four_models_72`)。→ `team_comparison.csv` / `figures\06-team.png` 是**过期快照**,不是最终报告数字的来源;报告中 textbook 8 行、dice 的 Claude/GPT/DeepSeek 6 行与该 CSV 一致。
- 项目自带离线校验:把 `summarize.py`、`integrate.py` 和 6 个 CSV 复制到 `scripts_poker\results_copy` 后运行,输出 `summary.csv 16 verified / breakdown.csv 104 verified / panels.csv 6 verified / Verified 30 separate task, dataset and model settings.`【独立复算】

---

## 3. 独立复算(核心)

输入:`poker\results\cases.csv`、`attempts.csv`;参考答案:`scripts_poker\refs_river.json`、`refs_styles.json`(我自己算的,见 §4)。脚本:`recompute.py`(逐 cell、panel、CI、与 tex 对比)、`deep.py`(探针、失败分类、阈值敏感性、精确 bootstrap)。筛选:无(全量)。正确性定义:valid 且 TVD ≤ 0.001;invalid 记错。

### 3.1 `full_results.tex` Hold'em 16 行
对每行比较 n、Direct、First、Final、Runs、Recovered(x/y)、Δ、CI、Tokens 比。判定容差:显示舍入(百分比 ±0.05,token 比 ±0.005)。**16/16 行一致**(`recompute.py` 输出 "ALL 16 CELLS CONSISTENT WITH TABLE: True")。

| bench / model / think | Direct 报告/复算 | First | Final | Runs | Recovered | Δ 报告/复算 | CI 报告 | CI 复现(seed 72) | Tok 报告/复算 |
|---|---|---|---|---|---|---|---|---|---|
| river Claude off | 100.0/100.00 | 100.0/100.00 | 100.0/100.00 | 100.0/100.00 | —/— | +0.0/0.00 | [0.0, 0.0] | [0.00, 0.00] | 1.14/1.143 |
| river Claude on | 100.0/100.00 | 100.0/100.00 | 100.0/100.00 | 100.0/100.00 | —/— | +0.0/0.00 | [0.0, 0.0] | [0.00, 0.00] | 1.12/1.120 |
| river GPT off | 91.1/91.11 | 88.9/88.89 | 100.0/100.00 | 88.9/88.89 | 5/5 / 5/5 | +8.9/8.89 | [0.0, 20.0] | [0.00, 20.00] | 2.07/2.069 |
| river GPT on | 100.0/100.00 | 88.9/88.89 | 100.0/100.00 | 88.9/88.89 | 5/5 / 5/5 | +0.0/0.00 | [0.0, 0.0] | [0.00, 0.00] | 1.70/1.696 |
| river DeepSeek off | 100.0/100.00 | 44.4/44.44 | 57.8/57.78 | 60.0/60.00 | 6/18 / 6/18 | −42.2/−42.22 | [−53.3, −31.1] | [−53.33, −31.11] | 1.12/1.123 |
| river DeepSeek on | 100.0/100.00 | 88.9/88.89 | 95.6/95.56 | 91.1/91.11 | 3/4 / 3/4 | −4.4/−4.44 | [−11.1, 0.0] | [−11.11, 0.00] | 2.51/2.511 |
| river GLM off | 75.6/75.56 | 48.9/48.89 | 73.3/73.33 | 60.0/60.00 | 11/18 / 11/18 | −2.2/−2.22 | [−17.8, 11.1] | [−17.78, 11.11] | 1.49/1.489 |
| river GLM on | 100.0/100.00 | 73.3/73.33 | 100.0/100.00 | 73.3/73.33 | 12/12 / 12/12 | +0.0/0.00 | [0.0, 0.0] | [0.00, 0.00] | 1.24/1.237 |
| 2-street Claude off | 100.0/100.00 | 93.8/93.75 | 100.0/100.00 | 93.8/93.75 | 1/1 / 1/1 | +0.0/0.00 | [0.0, 0.0] | [0.00, 0.00] | 0.85/0.855 |
| 2-street Claude on | 93.8/93.75 | 87.5/87.50 | 87.5/87.50 | 100.0/100.00 | —/— | −6.2/−6.25 | [−25.0, 12.5] | [−25.00, 12.50] | 0.60/0.605 |
| 2-street GPT off | 6.2/6.25 | 81.2/81.25 | 87.5/87.50 | 81.2/81.25 | 1/3 / 1/3 | +81.2/81.25 | [62.5, 100.0] | [62.50, 100.00] | 2.31/2.310 |
| 2-street GPT on | 87.5/87.50 | 68.8/68.75 | 100.0/100.00 | 68.8/68.75 | 5/5 / 5/5 | +12.5/12.50 | [0.0, 25.0] | [0.00, 25.00] | 1.23/1.229 |
| 2-street DeepSeek off | 100.0/100.00 | 0.0/0.00 | 37.5/37.50 | 12.5/12.50 | 6/14 / 6/14 | −62.5/−62.50 | [−87.5, −31.2] | [−87.50, −31.25] | 1.13/1.131 |
| 2-street DeepSeek on | 100.0/100.00 | 81.2/81.25 | 93.8/93.75 | 87.5/87.50 | 2/2 / 2/2 | −6.2/−6.25 | [−18.8, 0.0] | [−18.75, 0.00] | 0.92/0.920 |
| 2-street GLM off | 18.8/18.75 | 37.5/37.50 | 56.2/56.25 | 43.8/43.75 | 3/9 / 3/9 | +37.5/37.50 | [18.8, 62.5] | [18.75, 62.50] | 1.17/1.175 |
| 2-street GLM on | 100.0/100.00 | 81.2/81.25 | 100.0/100.00 | 81.2/81.25 | 3/3 / 3/3 | +0.0/0.00 | [0.0, 0.0] | [0.00, 0.00] | 0.31/0.306 |

- 差值:全部为 0(显示舍入内)。
- 外观问题:恰好落在 x.x5 的值按 round-half-even 显示,方向不一(6.25→6.2、−6.25→−6.2、81.25→81.2、56.25→56.2、31.25→31.2;但 93.75→93.8、68.75→68.8、18.75→18.8、43.75→43.8)。不影响结论。
- 项目自己的 `summary.csv` / `panels.csv`:与我的复算逐字段对比(18 个计数字段 + CI),**0 处不一致**。

### 3.2 results.tex / appendix.tex 中的各项声明
| 声明(位置) | 报告值 | 复算值 | 一致 |
|---|---|---|---|
| river Direct 正确(results L47) | 345/360 | 345/360 | ✓ |
| 其中 thinking on(L47) | 180/180 | 180/180 | ✓ |
| river WebPPL final(L47) | 327 | 327/360 | ✓ |
| two-street thinking-off Direct(L48) | 36/64 | 36/64 | ✓ |
| formalization +14.1pp(L48) | +14.1 | 45−36=9 → +14.0625 | ✓ |
| CI(L48) | [6.3, 21.9] | [6.25, 21.875](seed 72 复现;精确分位数相同) | ✓ |
| GPT 1→14 of 16(L48) | 1→14 | 1→14 | ✓ |
| GLM 3→9(L48) | 3→9 | 3→9 | ✓ |
| DeepSeek river 45→26(L16) | 45→26 | 45→26 | ✓(但归因有问题,见 §7.2) |
| thinking on:river 每个模型距 Direct ≤4.4pp(L20) | 4.4 | 最大 |Δ| = 4.44(DeepSeek) | ✓ |
| river 决策 WebPPL 336 vs Direct 358 of 360(L82) | 336 / 358 | 336 / 358 | ✓ |
| river token 比 1.1–2.5(L98) | 1.1–2.5 | 1.120–2.511 | ✓ |
| 1e-6 敏感性:supplement Direct 97/128→75/128(app L61) | 97→75 | 97→75 | ✓ |
| 同上 WebPPL 不变 106/128(app L61) | 106 | 106 | ✓ |
| semantic:326/327 river(app L263) | 326/327 | 326/327 | ✓(标志计数) |
| semantic:102/106 supplement(app L263) | 102/106 | 102/106 | ✓(标志计数) |
| "five exceptions"(app L264) | 5 | 1 + 4 = 5 | ✓(成因无法验证,见 §3.4) |
| 61 questions(abstract L4) | 61 | 45 + 16 | ✓ |
| 6–12 candidates(benchmark L33) | 6–12 | river 6/8/10/12;two-street 12 | ✓ |
| "sum to one within 1e-6"(app L58) | — | `score.py` L53–58 | ✓ |
| 跨任务合并(L15、L21):51.5/59.3/71.2 与 86.5/80.5/93.6 | — | 用本审计验证过的 Hold'em 计数 + tex 表中 textbook/dice 的计数:1020/1174/1410 of 1980;1712/1593/1853 of 1980 → 51.5/59.3/71.2;86.5/80.5/93.6 | ✓(其中 textbook/dice 部分取自 tex,未由我验证) |
| 16 格平均 Δ:+13.9 → +2.4(L18) | — | 由 tex 表 Δ 列:222.8/16=13.9;38.6/16=2.4 | ✓(同上) |

`poker\results\README.md` 的其他数字(policy 分解 118/103/115 等、107 vs 95、46/64 vs 45/64、26/32·25/32·26/32·24/32、jointly valid 346/111 及均值、token +41.4% / −38.7% / +1.0%、42/62、21/37、90、56、173,668、115,414、20/13、7/15、"18 = 15 + 3"、"12 = 3 + 9"、"11/45 四位有效数字不过 sum 检查")我也全部复算一致(`deep.py` §F、`misc.py`、一行脚本验证 11/45 与 0/45)。

### 3.3 Bootstrap CI
- 原 CI 代码:`report.py` L107–120(per-setting)与 `results\summarize.py` L119–132(per-setting 及 All/Off/On panel)。方法:按 board 聚类(river 15、two-street 8),每 board 的 `Σ(web_correct − direct_correct)`;`random.Random(72)`,10,000 次 `choices(totals, k=boards)`;排序后取下标 250 与 9749(percentile)。panel 级把同一 board 的所有模型/设置合在一起重采样。
- 【独立复算】(a) 我按文档重写了同一过程(seed 72)→ 16 个 cell 与 6 个 panel 的端点**逐位一致**。(b) 我用 numpy(不同 RNG、seed 1/2/3、`np.percentile`)和(c) **精确 bootstrap 分布**(对 board totals 做卷积,取累积 ≥2.5% / ≥97.5% 的最小值)做了对照:
  - 所有 panel 级 CI 与精确分位数一致:river All [−8.61, −1.39];river Off [−15.56, −2.22];river On [−2.78, 0.00];two-street All [0.78, 13.28];Off [6.25, 21.875];On [−6.25, 6.25]。
  - 3 个 per-cell 端点与精确分位数差一个离散步长(6.25pp):two-street GPT off 上界 报告 100.0 / 精确 93.75(seed 0–39 中 36 个给 93.75);GPT on 上界 报告 25.0 / 精确 31.25(36/40);GLM off 下界 报告 18.8 / 精确 12.5(21/40 给 12.5)。属随机误差 + 离散性,不改变"区间是否含 0"。
  - river Off panel 的下界在不同 seed 下在 −15.0 与 −15.56 之间跳动,同理。
- 解释上的限制(项目自己在 `results\README.md` L30 已写明):聚类单位只有 15 / 8 块**被选出**的板,每条件 1 次响应;区间描述板间变异,不是重复运行变异;未做多重比较校正。

### 3.4 Semantic 探针【独立复算】(`deep.py` §A;仅能核对公开标志)
- river:WebPPL 360 trial,valid 347(全部带两个探针标志),correct 327;correct 且两探针都过 = 326。例外 1 个:`glm / P09-random`(reversed=1,reweighted=0,repairs=0)。P09 是等权板 → 与 README L88 "One original GLM program used uniform weights" 的说法相容。
- supplement:128 trial,valid 113,correct 106;两探针都过 = 102。例外 4 个:`deepseek / S02-check-persistent`(0,0)、`deepseek / S05-bet-persistent`(0,0)、`deepseek / S06-bet-persistent`(0,0)、`glm / S05-bet-independent`(1,0)。模式与 README "Three supplementary DeepSeek programs embedded the weights by index and a GLM program copied the entire table" 相容(按下标写死权重 → 反序即错;整表拷贝 → 反序不变、改权重即错)。
- 报告 "The five exceptions ignored the prior weights or copied them in by position"(app L264):计数 ✓;**成因是对程序源码的陈述,源码未公开 → 【无法判断】**,只能说探针标志模式与之不矛盾。
- 27 个 valid-but-wrong 程序(river 20、supplement 7)两探针全为 0(本来就错,预期如此)。

### 3.5 "Two of Claude's silently wrong supplement programs omitted a case"(app L265)【独立复算】
- Claude 在 supplement 上 valid-but-wrong 的 WebPPL 程序恰有 2 个,都在 thinking on:`S01-check-independent`(TVD 0.14106)、`S06-bet-independent`(TVD 0.03037)。
- `hypotheses.py`:假设"只认识 high card / pair / two pair / trips 四个字面标签,其余(straight、flush…)查表落空并以 0.5 的概率下注(两条街都如此)",算出的后验与这两条记录的 `prediction_*` **在 1e-7 内吻合**。→ 支持报告/README 的说法(`results\README.md` L36 "Treating those unrecognized hands as 50% bets reproduces both errors")。这是数值吻合,不是对源码的直接观察。
- 同一类"标签落空"假设还精确吻合另外 3 个 supplement 静默错误(`deepseek S01-check-persistent` 落空→0.5;`glm S05-bet-persistent`、`glm S06-bet-independent` 落空→0),即 supplement 的 7 个静默错误中 5 个与"`trips or better` 与实际标签不一致"相容(§2.1 的词汇问题)。
- river 的 20 个 WebPPL 静默错误中 8 个精确吻合"omniscient 角色颠倒(把 4/5 用在 hero 赢的时候)"。其余 12 个未匹配到我列的简单假设。
- README L36 另称 Claude 的 S02 Direct 错误是"stated the correct fraction but converted it incorrectly"(该记录 TVD 0.00157)→ 原始回复未公开,【无法判断】。

### 3.6 机器可读输出
- `scripts_poker\poker_cells.csv`:16 行,列 benchmark, model, thinking, n, direct_correct, first_correct, final_correct, first_ran, fed_back, recovered, never_ran, ran_wrong, direct_decision_correct, webppl_decision_correct, direct_tokens_total, webppl_tokens_total(另附 direct_invalid, direct_wrong, repair_calls, repair_tokens, *_strict, *_textbook, probes_both, ci_lo, ci_hi)。
- `scripts_poker\poker_trials.csv`:488 行(360 + 128 个配对),列 benchmark, board_id, policy, turn_action, case, model, thinking, direct_correct, webppl_first_correct, webppl_final_correct, direct_status, webppl_first_status, webppl_final_status, webppl_attempts, direct/webppl_decision_correct, direct/webppl_tokens, webppl_reversed, webppl_reweighted。

---

## 4. 数据集与参考答案核查

脚本 `verify_data.py`(不 import 项目代码;自写 5 张牌评估器 + 21 组合取最大;自写 oracle,two-street 用显式枚举 (hand, turn style, river style) 而非项目的闭式)。

### 4.1 结构【独立复算】
- river:`positions.jsonl` 16 行、`cases.jsonl` 48 行、`answers.jsonl` 48 行;评测 = P02–P16 = **15 boards × 3 policies = 45** ✓。16 块板互不相同;pot 恒为 100;bet 各 3 块:25/40/50/75/100;range size:6×3、8×4、10×4、12×4(P01 为 6)→ "6–12" ✓;15 块评测板中 7 块等权(P03/05/07/09/11/13/15)。
- two-street:9 / 20 / 20 行;评测 = S01–S08 = **8 boards × 2 = 16** ✓;全部 12 手、非等权、bet 75 into 100;S00 有 4 题(check/bet × 两种规则)。
- 每个 case 的 hero/board/hands/pot/bet/source_row 与其 position 完全相同。牌合法性:无重复、无与已知牌冲突。
- 评测集参考标签:river call 25 / fold 19 / 无差别(EV=0)1;30/45 题 tie 概率为 0(与 `PROTOCOL_V3.md` L42 一致);38 个不同后验;P03 的 private 与 random 后验相同;相对 random,omniscient 有 7 块板最优动作改变,private 1 块。two-street:call 8 / fold 8;S01、S02、S05、S06 两个变体最优动作不同(switch),其余 4 块相同;两变体间 TVD 0.022–0.107。

### 4.2 策略概率【直接观察】
- random 1/2;omniscient 4/5(对手赢=hero lose)、2/5(tie)、1/10(对手输);private 1/10、3/10、3/5、9/10(high card / pair / two pair / trips 及以上)——`benchmark.py` L19–27、L123–131,与 appendix.tex L257 一致。
- two-street:tight/aggressive = 5/52、19/66、55/76、88/93(%),style 先验 2/3、1/3——`styles.py` L25、L33–50。(报告正文未列这些数值,只说 "varies whether the opponent's style persists"。)

### 4.3 参考答案【独立复算】
- 全部 68 题(48 + 20,含 pilot;评测 61 题)的后验三元组、`call_ev`、`optimal`:我的结果与 `answers.jsonl` **精确相等(Fraction 比较),0 处不一致**。
- call EV 公式 `(P+B)·p_win + P/2·p_tie − B·p_lose`(`benchmark.py` L134–136)与 appendix.tex L258 一致。

### 4.4 "Two independent hand evaluators verified every category and showdown result"(app L259)
- 【直接观察】证据在 `benchmark.py` L106–109(`validate` 对每手用 `rank7` 与 `rank7_direct` 各算一遍并与存储的 outcome/category 比较)和 `styles.py` L121、L128–130(turn category 用 `rank7` 复核)。两个评估器都在 `Feasibility\pilot.py` L22–57:一个取 21 个 5 张子集的最大值,一个直接对 7 张计数;**同一作者、同一文件、共用 `straight()` 与 `RANKS`**,"independent" 是算法路线不同,不是实现完全独立。
- 【独立复算】我的第三个评估器核对了全部 252 手(river 144 + two-street 108)的 outcome、category,以及 108 手的 turnCategory(6 张牌取最佳 5 张):**0 处不一致**。
- "Every reference answer is computed twice … Python + hand-written WebPPL"(benchmark.tex L6):`reference.wppl`、`styles-reference.wppl` 存在且语义正确(代码审阅);一致性声明("within 2.23 × 10⁻¹⁶"、"3.34 × 10⁻¹⁶",`PROTOCOL_V3.md` L131、`STYLES.md` L76)只有文字,无日志产物,我未运行 WebPPL。【无法判断】执行结果;【独立复算】答案本身正确。

### 4.5 "cards come from the PokerBench test set"(benchmark L32)
- 【直接观察】证据:`positions.jsonl` 每行有 `source_row`(postflop test CSV 的 0 基行号;river:5889, 4137, 8724, 3282, 5692, 3176, 8286, 49, 6033, 750, 5073, 2077, 5354, 3755, 7227, 8309;two-street:5936, 5591, 982, 2165, 8614, 8398, 2058, 1159, 6605);`README.md` L113 给出 CSV 路径与 SHA-256 `234bc185…e035e`;`benchmark.py` L51–87 与 `styles.py` L85–112 是确定性生成器;`python -m poker verify --source` 可比对。只复用 hero 牌与 board,pot/bet/range/policy 均为合成(README L113)。
- 源 CSV 不在仓库(`/Datasets/` 被忽略),我不能联网 → **无法核对这些牌确实等于 PokerBench 对应行**。【无法判断】
- `Feasibility\results\dataset_audit.json`:postflop test 10,000 行,其中 River 5,268 行,可见牌无非法/重复。

### 4.6 Ceiling effect 与 two-street 的探索性质
- river(【独立复算】):Direct 8 个 cell 中 6 个 45/45;thinking on 全部 180/180;Claude 两种方法 180/180。WebPPL 5 个 cell 45/45。→ river 集在 thinking on 时对 Direct 没有区分度;"WebPPL 不如 Direct" 的净 −18 题(−5.0pp)= DeepSeek off −19、DeepSeek on −2、GLM off −1、GPT off +4,其余 4 格为 0。报告正文称 Hold'em 为 "limiting case",与数据相符。
- two-street:Direct 8 个 cell 中 4 个 16/16、1 个 15/16;区分度主要来自 GPT off(1/16)和 GLM off(3/16)两格。
- 【直接观察】事后设计:`STYLES.md` L5("After 180/180 correct Claude trials on P02–P16, we selected a second dataset")、L57("The new boards are deliberately selected after observing baseline results");`results\README.md` L14("designed after seeing the original ceiling and selects substantial reference shifts, including four boards requiring an action change")。报告 benchmark.tex L37、discussion.tex L21 也写了 "exploratory"、"designed after we saw ceiling effects"。**披露是到位的。**
- 选板规则(`styles.py` L59–65、L85–112;`STYLES.md` L38–48):72 块新板 → 47 块(≥2 win 且 ≥2 lose)→ 要求两变体参考 TVD ≥ 0.02 且 EV≠0 → 每种 turn action 取哈希序前 2 个 switch、1 个 fold、1 个 call。只依赖 oracle,不依赖模型输出(代码层面属实)。`STYLES.md` L53:"Never choose test boards based on model failures."
- 不能由 git 证明的部分:选板常量、数据、S00 pilot、评测结果在同一时刻提交;S00 pilot 之后是否调整过规则/prompt → 【无法判断】。能证明的是:入库代码+数据能重现文档中的 manifest 哈希(§1.3)。
- 对结论的影响见 §7.3。

---

## 5. 异常与风险扫描(全量,非抽样)

### 5.1 一致性规则【独立复算】(`recompute.py` §2,976 trial / 1,122 attempt)
检查项与结果(均为 0):attempt 序号不连续;Direct 多于 1 次;超过 3 次;valid 之后仍 repair;invalid 终态但不足 3 次;trial token ≠ attempt 之和;input+output ≠ total;first/final 状态与 attempt 不符;correct 标志不符;**first 对但 final 错**;repairs 计数不符;model_id / setting 不一致;raw_status 与 valid 矛盾;Direct 有 docker 时间;WebPPL 无 docker 时间;重复 id;token 为 0。attempts 分组无剩余。
- 状态与分数矛盾:0;invalid 却有分数/预测:0。

### 5.2 失败分类【独立复算】(`deep.py` §B)
| | Direct invalid | Direct valid-wrong | WebPPL never ran(3 次 runtime) | WebPPL ran-wrong |
|---|---:|---:|---:|---:|
| river(360) | 1 | 14 | 13 | 20 |
| two-street(128) | 3 | 28 | 15 | 7 |
- river WebPPL 失败按模型:DeepSeek off = 13 ran-wrong + 6 never ran;GLM off = 6 + 6;DeepSeek on = 1 + 1。
- two-street WebPPL:DeepSeek off = 2 + 8;GLM off = 2 + 5;GPT off = 0 + 2;Claude on = 2 + 0;DeepSeek on = 1 + 0。
- WebPPL trial 的 attempt 分布:1 次 389(370 pass + 19 wrong);2 次 52(47 pass + 5 wrong);3 次 47(16 pass + 3 wrong + 28 runtime)。

### 5.3 TVD 阈值敏感性【独立复算】(`deep.py` §C;invalid 记错)
正确数随阈值变化(阈值 1e-6 / 1e-5 / 1e-4 / **1e-3** / 5e-3 / 1e-2 / 2e-2 / 5e-2):
- river All(360):Direct 345/345/345/**345**/346/348/348/353;WebPPL 327/327/327/**327**/327/327/327/330。→ river 结论对容差不敏感。
- two-street All(128):Direct 75/85/94/**97**/99/100/105/112;WebPPL 106/106/106/**106**/106/106/106/107。
- two-street Off(64):Direct 16/25/34/**36**/37/38/41/48;WebPPL 45(全程)。→ 差距 +9(0.001)→ +7(0.01)→ +4(0.02)→ **−3(0.05)**。
- two-street On(64):Direct 59/60/60/**61**/62/62/64/64;WebPPL 61/…/62。
- GPT off 的 15 个 Direct 错误 TVD 在 0.015–0.30(中位约 0.06);GLM off 的 10 个在 0.004–0.31。即 two-street 上 Direct 的错误多数是"差几个百分点",不是离谱;而 WebPPL 的错误要么完全对、要么无输出/大错。
- 决策准确率(`deep.py` §F):two-street Direct 116/128、WebPPL 110/128;thinking off 52/64 vs 47/64(**Direct 更高**);river 358 vs 336。

---

## 6. Feasibility 阶段(`fengyu/dataset-feasibility` @ `1789aa4`)

- 【直接观察】`Feasibility\feasibility_report.md` L5:"**Recommendation: proceed with a small poker benchmark built from bounded river decisions and explicitly stated opponent policies. Keep Mahjong as a secondary probability task until the group has a defensible opponent model and a validated rules pipeline.**"
- 数据盘点(L13–20;`results\dataset_audit.json`):PokerBench 1,000 preflop + 10,000 postflop test 行(River 5,268 / Turn 4,097 / Flop 635),63,200 + 500,000 train 行;PHH 10,088 手(10,012 NLHE;Pluribus 10,000 手,2,748 到 river);Tenhou 13 个 replay、126 局。
- 数据风险(L24–30):4,732 个非 river 行含未来 river 牌;CSV 与 JSON 不能按行号对齐;train/test 有 10 + 227 行精确重合;Tenhou 禁止再分发(L104)。
- pilot 实际做了什么(`pilot.py`;报告 L46–87):生成 6 道 poker 题(3 个 PokerBench river 牌面 × rare/frequent bluff,8 手等概率)与 3 道 Mahjong 形状完成概率题;Python fractions 与 WebPPL 0.9.15 参考在 1e-10 内一致;2,970 个对手持牌上两种评估器一致。L87:"**No LLMs were evaluated**"。
- 结果文件:入库的只有 `results\dataset_audit.json` 和 6 个 `webppl\poker_*.wppl`。`pilot_tasks.json`、`pilot_results.json`、`model_inputs.jsonl`、`webppl_verification.json`、`webppl\mahjong_*.wppl` 被 `Feasibility\.gitignore` 忽略(README L40:因含 Tenhou 衍生局面)→ pilot 的数值结果只能从报告文字读到,无文件可核。
- 被推迟/取消及原文:任务表 L39 "Poker unrestricted play … Defer";L41 "Mahjong defensive discard … Design next if Mahjong stays in scope";L42 "Mahjong unrestricted best move … Defer";L77 "do not yet fulfill the proposal's strategic-opponent requirement for Mahjong";L91 "Treat the existing Mahjong probes as secondary until a finite defensive-discard model is specified"。后续:`poker\results\README.md` L102 "GLM's Dice pilot and Mahjong are omitted because the pinned sources lack corresponding full evaluations";`INTEGRATION.md` L7 "Keep future Mahjong results as their own task"。main 的 `README.md` L23 仍把 Japanese Mahjong 列为 Task 2 的一部分,而报告草稿没有麻将实验。(麻将已由用户确认剔除,此处仅记录原文。)
- Feasibility 建议的下一步(L92–93:12 个场景 × 2 策略、单模型、Direct/WebPPL/Python 三臂、先不 repair)与最终实施(16 板 × 3 策略、4 模型 × 2 thinking、两臂、2 次 repair)不同;`protocol.json` 的 `python_control: false` 记录了 Python 臂被关闭。属计划演进,文档有迹可循。
- `Feasibility\README.md` L24 含一条本机用户目录路径(个人路径,非凭据)。

---

## 7. 文档 vs 数据:不一致与表述风险

### 7.1 数值类
未发现任何数值不一致(§3)。

### 7.2 DeepSeek river 的归因(中)
- results.tex L16:"The main exception is DeepSeek, which loses accuracy on every set except Liar's Dice **because many of its programs never run** (§…); on the river set it drops from 45 to 26 correct answers."
- 【独立复算】river DeepSeek off 的 19 个 WebPPL 失败 = **13 个跑通但分布错 + 6 个始终跑不起来**。该句给出的机制(never run)对它举的 river 例子不成立;river 上该格以静默错误为主。(two-street DeepSeek off 的 10 个失败 = 8 never ran + 2 wrong,机制成立。)

### 7.3 two-street +14.1pp 的表述(中)
- 数字正确,且报告标了 exploratory。但:
  1. 构成:thinking off 的净 +9 = GPT +13、GLM +6、Claude 0、**DeepSeek −10**。results.tex L48 只写 "driven by GPT … and GLM",未提 DeepSeek 在同一 panel 损失 10 题(L16 泛泛提到 DeepSeek 例外)。
  2. 容差敏感:TVD ≤ 0.02 时差距 +4(+6.25pp),≤ 0.05 时反转为 −3(§5.3)。
  3. 决策:同一 panel 上 Direct 的 call/fold 正确数更高(52 vs 47;全体 116 vs 110)。results.tex L82 只报告了 river 的决策对比,未提 two-street。
  4. 样本:8 块按参考答案差异挑选的板、每条件 1 次响应;CI 的聚类单位 n=8。
  5. first-attempt 对比:two-street thinking off 上 WebPPL first 34 < Direct 36;优势来自 repair(11 次恢复),而 Direct 没有重试机会(`results\README.md` L56、L69 自己指出 "unequal opportunities for feedback"、"no independent retry-without-feedback control")。

### 7.4 协议差异未在报告中披露(中-低)
- repair 反馈为白名单脱敏诊断(§2.2)vs 报告 "sent back with its error message"。
- Direct 要求 ≥8 位小数、三分量 JSON(appendix.tex L270 只说 "the game prompts use the same structure with task-specific problem text and return types")。
- WebPPL 由 harness 注入 `hands` 表(报告只说 "Both methods receive the same problem text")。
- Direct 提取取"最后一个合法的标记对象"。

### 7.5 pilot 表述(低)
- appendix.tex L260 "One further board";实际两块(§1.7)。

### 7.6 成本(低)
- checklist.tex L117 只给了 textbook(约 $187)与 Liar's Dice(约 $10 + CNY 112)的花费,**未给 Hold'em**。`spending.jsonl` 未公开;公开数据只有 token 数(评测部分合计 2,884,916;不含 pilot)。

### 7.7 "thinking on/off" 的实际生效情况(低)
- §1.5:Claude adaptive thinking 在不少 "on" 调用中 reasoning token 为 0(two-street WebPPL 16/16 次为 0);DeepSeek/GLM 的 off 没有 reasoning 字段可核。报告 appendix `tab:models` 对控制方式的描述与 `plan.py` 一致。

### 7.8 main 分支与 Hold'em 数据的衔接(低)
- main @ `7367420` 只有 `Report\`、`README.md` 等,**没有 `poker\` 目录,也没有生成 `full_results.tex` 的脚本**。Hold'em 行如何从 `poker\results\*.csv` 进入 tex → 仓库内无脚本可追溯(数值一致)。【直接观察】

---

## 8. 缺失产物

| 产物 | 被引用处 | 状态 |
|---|---|---|
| `poker/runs/full-v3/*`、`poker/runs/styles-v1/*`(requests/reservations/calls/responses/failures/scores/team/summary/contrasts/spending/diagnostics-*.jsonl) | README L77、L125–135;`export_results.py`;INTEGRATION L54 | 被 `poker\.gitignore`(`runs/`)忽略;作者明确不发布原始回复与生成代码 |
| `poker/runs/full-v1/`、`full-v2/`(含 `P01-four-models.md`) | PROTOCOL_V3 L20;`check_docker.py` L103–128 | 同上,被忽略 |
| P01(48 trial)与 S00(64 trial)的 v3 pilot 结果 | PROTOCOL_V3 L3;STYLES L3 | 未导出(`summarize.py` L152–153 明确排除) |
| `Datasets/PokerBench/postflop_10k_test_set_game_scenario_information.csv` | README L113;`benchmark.py` L14 | 根 `.gitignore` 的 `/Datasets/` |
| `poker/node_modules/`、Docker 镜像 `poker-webppl:0.9.15-v2` | README L11、L42 | 被忽略 / 本地构建 |
| `poker/.env`、`poker/budgets.local.json` | README L61、L71 | 被忽略(应当如此) |
| `Feasibility/results/{pilot_tasks,pilot_results,webppl_verification}.json`、`model_inputs.jsonl`、`webppl/mahjong_*.wppl`、`runtime/` | Feasibility README L31–36 | 被 `Feasibility\.gitignore` 忽略 |
| `../final_proposal.md` | feasibility_report L101 | 分支内未找到(未被 ignore 规则覆盖 → 未找到) |
| 兄弟检出 `Final-Project-LiarsDice`、`Final-Project-Textbook` | PROTOCOL_V3 L16;`integrate.py` L143–144 | 仓库外部路径;对应内容在其他分支 |
| Docker / WebPPL 参考校验日志("2.23e-16"、"3.34e-16"、"36 tests passed") | PROTOCOL_V3 L130–131;STYLES L76 | 无日志产物,仅文字 |

---

## 9. 团队已记录的限制(原文位置)
- `results\README.md` L15:两个数据集板、range、证据都不同,"the change between them cannot isolate a causal effect of complexity"。
- L30:CI 只描述板间变异;"No correction for multiple comparisons was applied"。
- L34:"One model can change the headline";L48:"limited evidence for a general improvement in recognizing style persistence"。
- L50:range size 与权重方式耦合(`README.md` L93 同);turn action 在板内固定。
- L56、L69:final 分数包含不对等的反馈机会;没有"无反馈重试"对照。
- L75:只看 jointly valid 会反转决策排序,不能替代全量对比。
- L94:token 节省依赖单一设置(GLM thinking on)。
- `README.md` L91:题目不测牌力判断、完整博弈策略或对 PokerBench 动作标签的模仿;L135:semantic 检查是启发式。
- `STYLES.md` L55、L57:"The small, selected sample limits generalization";"report this follow-up as exploratory and avoid pooling the scores"。
- `INTEGRATION.md` L48:跨任务合榜会混淆样本权重、难度、判分与 repair 规则;L56:快照会过期。
- `PROVIDERS.md` L13:`deepseek-flash` 是别名,"An earlier run with the same alias can be a different revision"。
- 代码中无 TODO/FIXME(`git grep` 仅命中文档中的 "limitations" 标题)。

## 10. 疑似凭据
- 【独立复算】对分支 tip 的 `poker/`、`Feasibility/` 做了凭据模式扫描(`sk-…`、`AKIA…`、`Bearer …`、`api_key=…`、私钥头):**无命中**。
- `poker\.env.example`:所有 key 字段为空;`GLM_BASE_URL` 为公开 URL;`AWS_REGION` 为区域名。
- `Feasibility\README.md` L24:本机用户目录路径(隐私,非凭据)。
- git 作者邮箱存在于提交元数据(未抄录)。

---

## 11. 无法核实的范围(汇总)
1. 模型原始回复 → 提取出的预测/程序;Direct 提取规则在真实回复上的行为;4 个 Direct invalid 的原因。
2. 每次 WebPPL 尝试的真实报错、发回模型的诊断文本、repair 对话。
3. semantic 探针的实际执行与 5 个例外的源码成因;Claude S02 Direct "换算错误"的说法。
4. token、延迟、`returned_model`、无 transport 重试、无重复 response id 等来自私有 journal 的字段。
5. 运行日期与先后顺序;two-street 是否在评测前冻结;S00/P01 pilot 的结果及其对设计的影响。
6. 牌面是否确为 PokerBench 对应行。
7. WebPPL 参考程序与 Python oracle 的实际一致性日志;Docker 隔离与 60 s 超时的实际生效(评测中无超时样本)。
8. Hold'em 的实际花费。
9. 报告图(fig3–fig6 的 Hold'em 部分)未由本审计核对;报告中 Hold'em 表格行的生成脚本不在仓库。

## 12. 抽样说明
- 判分复算、一致性扫描、CI、探针计数、阈值敏感性:**全量**(976 trial / 1,122 attempt / 68 题 / 252 手)。
- prompt 人工阅读:抽 2 题 × 2 方法(`P02-private`、`S01-check-persistent`,GPT off);其余依据生成代码。
- 假设匹配(§3.5):全部 69 个 valid-but-wrong 预测(Direct 42、WebPPL 27)。
- 未运行:项目单元测试、Docker/WebPPL、任何发请求的代码。

## 13. 脚本清单(`audit\scripts_poker\`)
`explore1.py`(结构)、`verify_data.py`(评估器+oracle → `refs_*.json`)、`recompute.py`(逐 cell/panel/CI/对 tex → `poker_cells.csv`、`poker_trials.csv`)、`deep.py`(探针、失败、阈值、token、精确 bootstrap、板级)、`hypotheses.py`(错误模式匹配、示例答案泄漏检查)、`regen_manifest.py`(离线重建 manifest,输出在 `plans\`,用到 `pkgcopy\` 中的项目纯函数副本)、`check_team.py`(team_comparison 对照)、`misc.py`(policy 分解等);`results_copy\` 为运行项目自带 `summarize.py`/`integrate.py` 的副本。
