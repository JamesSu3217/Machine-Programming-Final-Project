# Textbook 任务实验结果审计证据（只读审计）

审计对象：分支 `Yibo-task1-textbook` @ `26837bb9f2a5c37ffcd6a9c22046a304c2adbfe6`（检出目录 `wt_yibo`）中的 E1 逐样本记录，与 `main` @ `7367420` 报告草稿（`wt_main/Report`）中的 Textbook 数字。
审计日期：2026-12-20。审计脚本与输出全部在 `scripts_textbook\`（见 §9）。未调用任何 API、未联网、未修改 `wt_*` 与 `mirror.git`。

事实类型标注：【直接观察】= 直接读文件/记录看到；【独立复算】= 用本审计自写脚本从逐样本 JSON 算出；【推断】= 由证据推出但未直接看到；【无法判断】= 现有材料不足以判定。
路径如无说明均相对 `wt_yibo/task1-textbook/`；报告草稿路径相对 `wt_main/Report/`。

---

## 0. 结论速览

1. **主表数字可复现**。`tables/full_results.tex` Textbook 8 行的 n、Direct、First、Final、Runs、Recovered、Δ 点估计、Tokens 比值，共 8×8=64 个单元格，【独立复算】全部一致（差值 0）；`extra_models.tex` 两行一致；`tab:agreement` 24 个数全部一致。95% CI 用自写 seed-cluster bootstrap 重算，报告值全部落在 30 个不同随机种子的 Monte Carlo 波动范围内（端点差 ≤0.3pp）。
2. **判分无误判证据**。direct 判分用三种口径（记录里保存的 `grade.status`、项目 `extract_answer` 的逐字拷贝、本审计独立重写的抽取器）对 4,058 条 direct 记录逐条比对，0 条不一致；WebPPL 的 first/final key 判定用保存的 `key.value` 与 `truth.json` 重算，3,620 条记录 0 条不一致。**但 WebPPL 程序本身未能重新执行**（本机无 webppl，按约束不安装），`key.value` / TV 的数值真实性只做了内部一致性检查。
3. **最重要的诚信相关事项：结果产生后修改了 16 道题的参考答案并重新判分**。该修正把 4 个主模型 × 2 档共 223/2,896 条 WebPPL 试验由错改对（含 Gemini/Qwen 为 268 条）；thinking-on 四个模型的 Δ 由 −4.4/−0.8/+0.6/+6.6（区间全部含 0）变成 +5.8/+8.8/+9.4/+14.6（区间全部不含 0）。修正本身有依据（题面 `return_spec` 要求的名字与旧参考程序返回的内部名字不一致；概率与 key answer 未变，本审计已核对），且「两种方法都剔除这 16 题」的稳健性分析给出同向结论（+6.3 到 +15.5，区间全部不含 0）。分支内文档（`docs/EXPERIMENTS.md` §9–10、`docs/E1_REPORT.md` §1/§10）完整披露；**报告草稿只在附录用一句话提到改名，没有说明是在看到结果之后做的、也没有说明其对结论的影响**，正文仍写「frozen before any tested model saw them」。
4. **生成表格/区间/图的代码不在任何分支**：`scripts/make_tables.py` 只在 `appendix.tex` 的注释里出现；Textbook 分支内也没有任何计算 bootstrap CI、分档/分类表、agreement 表、「去掉自家题」表的脚本。这些数字只能靠本审计的独立复算确认。
5. 报告草稿中有若干小的数字/表述出入（§5.2）：thinking-on「无答案」196 应为 197；JS 数组回调统计的 98/364 与 37/158 未能复现（得到 92–93/34 或 101/38）；附录「295 of 724 direct trials」分母口径错；「prompts reproduced verbatim」实际删了一处括号说明等。

---

## 1. 运行台账

输入：`schemeB-pilot/results/e1/{direct,repair}/<dir>/*.json` 共 7,679 个 JSON（另有 `costs.csv`、`summary.md`、`problem_set.txt`，合计 7,682 个文件）。脚本 `ledger.py`，输出 `ledger_out.txt`。计划数按 `build_problems/problem_set/problems.json` 中 `variant=="main"` 的 154 题、`tier∈{T3,T4}` 取 3 次、其余 1 次：26+24+3×(60+44)=**362**【独立复算】。

### 1.1 每个 (method, model 目录)

| mode | 目录 | 文件数 | 题数 | 缺/重复 (problem,sample) | model_id | 首次调用时间范围 (2026-12-05, −05:00) | grade.status 分布 | stop_reason（逐次调用） |
|---|---|---|---|---|---|---|---|---|
| direct | claude | 362 | 154 | 0 / 0 | claude-sonnet-5-5 | 00:10:03–00:10:27 | pass 254, wrong_answer 108 | end_turn 362 |
| direct | claude-think | 362 | 154 | 0 / 0 | claude-sonnet-5-5 | 01:12:34–05:15:35 | pass 328, wrong_answer 12, no_answer 21, api_timeout 1 | end_turn 340, max_tokens 20, refusal 1, timeout 1 |
| direct | gpt | 362 | 154 | 0 / 0 | gpt-6.1-terra | 00:10:03–00:10:11 | pass 134, wrong_answer 225, no_answer 3 | stop 362 |
| direct | gpt-think | 362 | 154 | 0 / 0 | gpt-6.1-terra | 01:12:34–01:13:28 | pass 324, wrong_answer 10, no_answer 28 | stop 362 |
| direct | deepseek | 362 | 154 | 0 / 0 | deepseek-flash | 00:10:03–00:10:31 | pass 220, wrong_answer 126, no_answer 16 | stop 346, length 16 |
| direct | deepseek-think | 362 | 154 | 0 / 0 | deepseek-flash | 01:12:34–01:16:02 | pass 300, wrong_answer 4, no_answer 58 | stop 304, length 58 |
| direct | glm | 362 | 154 | 0 / 0 | glm-5.2 | 00:10:03–00:17:48 | pass 121, wrong_answer 225, no_answer 16 | stop 345, length 17 |
| direct | glm-think | 362 | 154 | 0 / 0 | glm-5.2 | 01:12:34–17:41:09（233 条在 01–03 时，129 条在 17 时） | pass 260, wrong_answer 13, no_answer 89 | stop 273, length 89 |
| direct | gemini | 362 | 154 | 0 / 0 | gemini-4-hydrogen | 00:10:03–00:41:07 | pass 302, wrong_answer 22, no_answer 38 | stop 324, length 38 |
| direct | **gemini-think** | **295** | 128 | **缺 67** / 0（缺 S64-2 部分与 S65–S77 全部） | gemini-4-hydrogen | 01:12:34–03:01:21 | pass 257, wrong_answer 1, no_answer 37 | stop 258, length 37 |
| direct | qwen | 362 | 154 | 0 / 0 | qwen3.8-max | 00:10:03–00:20:06 | pass 214, wrong_answer 14, no_answer 134 | stop 228, length 134 |
| direct | **qwen-think** | **144** | 65 | **缺 218** / 0 | qwen3.8-max | 10:00:08–16:36:56 | pass 99, api_timeout 44, **api_error 1** | stop 99, timeout 44, None 1 |
| repair | claude | 362 | 154 | 0 / 0 | claude-sonnet-5-5 | 00:10:27–00:24:56 | pass 329, wrong_distribution 18, runtime_error 10, timeout 4, syntax_error 1 | end_turn 444 |
| repair | claude-think | 362 | 154 | 0 / 0 | claude-sonnet-5-5 | 01:13:47–01:23:02 | pass 347, wrong_distribution 7, runtime_error 4, syntax_error 2, format_mismatch 1, timeout 1 | end_turn 455 |
| repair | gpt | 362 | 154 | 0 / 0 | gpt-6.1-terra | 00:10:11–00:25:31 | pass 300, wrong_distribution 26, runtime_error 34, timeout 1, format_mismatch 1 | stop 490 |
| repair | gpt-think | 362 | 154 | 0 / 0 | gpt-6.1-terra | 01:13:29–01:21:15 | pass 356, wrong_distribution 3, runtime_error 2, timeout 1 | stop 429 |
| repair | deepseek | 362 | 154 | 0 / 0 | deepseek-flash | 00:10:31–00:30:08 | pass 200, wrong_distribution 34, runtime_error 60, syntax_error 58, timeout 8, format_mismatch 2 | stop 721, length 1 |
| repair | deepseek-think | 362 | 154 | 0 / 0 | deepseek-flash | 01:16:02–01:39:40 | pass 331, wrong_distribution 9, runtime_error 12, syntax_error 5, no_code 4, timeout 1 | stop 463, length 1 |
| repair | glm | 362 | 154 | 0 / 0 | glm-5.2 | 00:17:16–00:35:44 | pass 199, wrong_distribution 48, syntax_error 74, runtime_error 39, format_mismatch 2 | stop 675 |
| repair | glm-think | 362 | 154 | 0 / 0 | glm-5.2 | 16:45:45–17:25:02 | pass 312, wrong_distribution 13, runtime_error 24, syntax_error 12, no_code 1 | stop 541, length 9 |
| repair | gemini | 362 | 154 | 0 / 0 | gemini-4-hydrogen | 00:20:25–00:59:20 | pass 328, wrong_distribution 13, runtime_error 16, timeout 4, syntax_error 1 | stop 468 |
| repair | qwen | 362 | 154 | 0 / 0 | qwen3.8-max | 00:17:03–00:32:39 | pass 233, wrong_distribution 26, runtime_error 52, syntax_error 47, timeout 4 | stop 638 |

（以上均【独立复算】，来源 `ledger_out.txt`；`repair` 下没有 `gemini-think` / `qwen-think` 目录【直接观察】。）

补充：
- 所有 22 个目录内：文件名与记录内 `problem`/`sample` 一致，记录内 `model` 与目录名一致，`level`/`category` 与 `problems.json` 一致，`problem_set=="bench"`，`temperature==null`（即未传温度）——全部 0 例外【独立复算】。
- 所有调用日期均为 2026-12-05；repair 记录内各次 attempt 时间单调递增，无跨 ≥2 小时的 attempt 间隔【独立复算，`probe6_out.txt` [1]】。按小时分布与 `docs/EXPERIMENTS.md` §4、§6、§7、§8 的经过描述吻合（例如 glm-think direct 233 条在 01–03 时、129 条在 17 时；glm-think repair 全在 16:45–17:25；qwen-think 在 10:00–16:37）【独立复算 + 直接观察】。
- **不完整运行**：`direct/gemini-think` 295 条（S01–S64，其中 S64-2 只做了部分），`direct/qwen-think` 144 个文件，其中 1 条 `S15-2__0.json` 为 `api_error`（`network error ... [Errno 54] Connection reset by peer`，无 response/usage），有效 143 条；44 条 `api_timeout`（44/143=30.8%）【直接观察 + 独立复算】。两者都没有对应的 WebPPL 记录。

### 1.2 JSON 字段结构【直接观察，逐字段读过 `direct/claude/S01__0.json`、`direct/deepseek-think/S01__0.json`、`repair/glm/S01__0.json`、`repair/gpt-think/S05__0.json`；全量键集合统计见 `ledger_out.txt`】
- direct（4,058 条键集合相同）：`mode, model, model_id, problem_set, problem, level, category, sample, temperature, prompt, timeouts[], n_calls, response, usage, latency_s, stop_reason, called_at, grade{status,value,abs_error}`。
- repair（3,620 条）：`mode, model, model_id, problem_set, problem, level, category, sample, temperature, max_retries, prompt, attempts[], grade, key{status,value,abs_error}, n_attempts`；其中 369 条另有 `regraded_1205{note, grade, key}`。每个 attempt（5,335 个，键集合相同）：`input, response, usage, latency_s, stop_reason, called_at, code, grade{status,tv,detail,seconds,candidate_top}, key`。
- 记录**包含完整 prompt 与完整原始回复文本、提取出的代码**。记录不含：provider 返回的模型版本字符串、请求体（thinking/max_tokens 参数）、代码 commit、主机信息。

### 1.3 模型标识符 / thinking / max tokens
- 配置来自 `pilot/models.json`【直接观察】：claude `thinking.type=between_tools, effort=medium, max_tokens=16000`；claude-think `adaptive, max_tokens=64000, timeout=1800`；gpt `reasoning_effort=none, max_completion_tokens=16000`；gpt-think 不传 reasoning_effort，64000/1800 s；deepseek/glm `thinking.type=disabled` 16000；*-think `enabled` 64000/1800 s；gemini `reasoning_effort=low` 16000；qwen `enable_thinking=false` 16000。默认 timeout 600 s（`pilot/providers.py` L132、L147）。全部 `sampling_params:false`（不传 temperature）。与报告附录 `tab:models` 的描述一致。
- 记录层面的佐证【独立复算，`probe2_out.txt`「thinking tokens by cell」】：claude-off 与 gpt-off 的 usage 中 thinking/reasoning tokens 全为 0（direct 362/362，repair 全部调用）；deepseek-off、glm-off、qwen-off 的 usage **不含** reasoning 字段（只能说明"未报告"，不能独立证明未思考）；*-think 各目录 reasoning tokens 非零（claude-think direct 361 条中 320 条非零——adaptive）。gemini（low）direct 362 条全部有隐藏思考 token（均值 6,929）。
- 截断调用的 billed output 恰为上限：off 目录 16,000、think 目录 64,000（gemini-think 为 64,000–64,004）【独立复算】。例外：gemini（low）有 3 条**未截断**的 direct 回复 billed output 为 24,788–29,573（`S02-2__2`、`S02__0`、`S29__1`；`completion_tokens` 约 1.2–1.6k，其余为隐藏思考），即 Gemini 的 16,000 上限并未覆盖思考 token【直接观察】。这只影响附录里的 Gemini 行，但与报告「Output limits include reasoning tokens」的一般性表述不完全相符。
- 【无法判断】记录中的 `model_id` 是从配置写入的（`run_b.py` L460），不是 provider 响应里的模型名，因此无法从记录独立确认实际服务的模型版本。

### 1.4 error / timeout / truncated / refusal / 重试痕迹
- direct 截断（`stop_reason∈{length,max_tokens}`）：claude-think 20（全在 T4）、deepseek 16、deepseek-think 58、glm 17、glm-think 89、gemini 38、gemini-think 37、qwen 134；claude、gpt、gpt-think 为 0【独立复算】。其中 `direct/glm/S37__2.json` 截断但文本中间已出现多行 `FINAL ANSWER:`，被抽到 0.99999999，判 wrong_answer（真值 0.8769）——这是 glm-off「length 17 / no_answer 16」差 1 的原因【直接观察】。
- direct API 超时：`claude-think/S53__1`（3 次请求均超 1800 s，`api_timeout`，算错）；`qwen`（off）有 10 条记录第一次请求 600 s 超时、第二次有回复（其中 9 条随后被截断、1 条答错）；`qwen-think` 44 条 3 次全超时【直接观察】。
- refusal：`direct/claude-think/S24__2.json` `stop_reason=="refusal"`、response 为空，判 no_answer【直接观察】。
- repair 中没有任何 attempt 是 `api_timeout`【独立复算】。repair 被截断的 attempt 共 11 个（deepseek 1、deepseek-think 1、glm-think 9），其中 10 个 `no_code`/1 个 `syntax_error`，均触发了下一次重试；所在 10 条记录最终 1 条 pass【独立复算，`probe6_out.txt` [6]】。
- 重复或缺失：10 个完整 cell × 2 种方法均无重复、无缺失。
- **重跑痕迹**：`run_b.py` L332–339 的续跑逻辑只重做 `grade.status=="api_error"` 的文件，并直接覆盖原文件；`docs/EXPERIMENTS.md` 记载了多次 `api_error` 后重跑（Gemini-off 94 条、DeepSeek-think 138 条、GLM-think 127+362+2 条、Claude-think 1 条）以及进程重启时「正在做的十几次作答作废」。这些被覆盖/作废的原始记录与运行日志（`results/e1.log` 等）不在仓库（`.gitignore` 排除 `*.log`）。【无法判断】被覆盖的条目是否全部是 provider 报错；能确认的只是最终记录的时间分布与日志叙述吻合，且代码路径上非 `api_error` 的记录不会被重跑（除非使用 `--force`，无证据显示使用过）。

### 1.5 能否确定运行所用代码 commit
**不能**。【直接观察】记录内无代码版本字段；`task1-textbook/` 的代码、题库、结果、文档在同一个 commit `ad6db0c`（author/committer 时间 2026-12-05 21:49:20 −0500）中一次性加入，晚于全部调用（00:10–17:48）与重判分。`docs/EXPERIMENTS.md` §4、§6 记载运行期间改过 `pilot/providers.py`（花费限速等待、余额不足立即报错）与 `run_b.py`（stop 文件开关），所以已提交代码是"最终状态"，不保证与产生早期记录时逐字相同。可做的一致性核对【独立复算】：4,058 条 direct prompt 与已提交的 `DIRECT_TEMPLATE`+当前 `problems.json` 的 description/question 逐字相同；3,620 条 repair prompt 均含 description 与 `return_spec`；所有反馈消息均以已提交的 `FEEDBACK_TEMPLATE` 开头并含上一轮错误文本；`max_retries==2`；无 `seeded_from`（未复用旧 pilot 程序）。
附带异常【直接观察】：`task1-textbook/.gitignore` L6 注释写「Not shared (Yibo, 2026-12-06)」，而该文件所在 commit 的时间戳是 2026-12-05 21:49 −0500（UTC 为 12-06 02:49）。【无法判断】是笔误/时区写法还是提交时间与实际不符；不影响数值。

---

## 2. 代码路径审查

读过：`schemeB-pilot/run_b.py`（517 行）、`summarize_b.py`（360 行）、`regrade_1205.py`（110 行）、`pilot/grader.py`（179 行）、`pilot/providers.py`（178 行）、`pilot/prompts.py`（40 行）、`pilot/costs.py`、`pilot/models.json`、`build_problems/tools/fix_names_1205.py`。以下均【直接观察】，除非另注。

### 2.1 提示词
- direct：system=`"You are an expert in probability."`；user=`DIRECT_TEMPLATE`（`run_b.py` L111–121）= 说明 + `Problem:\n{description}` + `Question: {question}` + 「至少 4 位有效数字」+ `FINAL ANSWER: <number>`。
- WebPPL：system=`prompts.SYSTEM`；user=`FORMALIZE_TEMPLATE`（`pilot/prompts.py` L19–33）= `{description}` + 要求（`var model = function(){...}`、返回值 `{return_spec}`、不要自己对 model 调 Infer）+ `WEBPPL_PRIMER`。
- **是否同一题面**：两者用同一个 `description`；154 道主题的 `question` 字符串都逐字出现在 `description` 中（154/154）【独立复算，`probe6_out.txt` [6]】，所以 direct 多出的 `Question:` 行只是重复。WebPPL 额外得到 `return_spec`（中位 143 字符，最长 364；description 中位 1,799 字符），内容是返回值的结构/取值名，例如 S73「an object {oakridge: {years, strong}, riverdale: {...}} ...」【直接观察】。`return_spec` 不含答案，但会给出建模变量的名字；报告「Both methods receive the same problem text」对 description 成立，未提 `return_spec` 这一差别（附录 prompt 模板里可见）。
- **是否泄漏答案/参考程序**：3,620 条 repair prompt 中没有任何一条包含 `reference` 程序文本或 `query` 文本；154 道主题的真值（4–6 位小数串）没有出现在 description/question/return_spec 中【独立复算，`ledger_out.txt`「prompt checks」】。`ctx["reference"]`/`ctx["answer"]`（`run_b.py` L463）只被 `mock_reply` 使用（L188–194），真实 provider 路径 `providers.complete`（L208/L212）不接收 ctx。
- 报告附录 `app:prompts` 称「reproduced verbatim」，但实际 primer 行是 `` `flip(p)` (true with probability p), `uniformDraw([...])` ``，附录里删去了「(true with probability p)」【独立复算，`probe7_out.txt`】——极小的出入。

### 2.2 repair 循环
- `--max-retries` 默认 2（L255），记录中全部 `max_retries==2`；即最多 3 个程序。
- 触发条件：attempt 的 `grade.status ∈ TRY_AGAIN = {syntax_error, runtime_error, no_model, timeout, no_code, api_timeout}`（L104、L108、L429）。**能运行但分布错（`wrong_distribution`）或返回格式不对（`format_mismatch`）不触发反馈**（循环在 L429 直接 break）。与报告附录「The textbook runner did not repair programs that ran but returned the wrong type」一致；与正文 protocol.tex L17「or returns the wrong type is sent back」的一般表述相反（附录 `tab:protocol` 已注明 textbook 为 no）。
- 反馈内容：`FEEDBACK_TEMPLATE`（L123–127）+ `error_message`（L217–223：timeout / no_code 用固定句子，其余用 `_short_error` 的一行报错）。全量检查 1,715 条反馈输入：均以模板开头、均含上一轮错误文本；未发现真值或 TV 泄漏（脚本初筛的 4 条命中是 `getV`、`contValue` 等标识符中的子串误报，逐条看过）【独立复算，`probe2_out.txt`、`probe3_out.txt` 末段】。
- 不变量全量核对【独立复算】：没有「非末次 attempt 是已运行状态」、没有「未满 3 次就停在运行失败」、没有超过 3 次、已运行的 attempt 都有 `key`、失败的 attempt `key==null`——0 违例。
- direct 只在 API 超时（`ProviderTimeout`）时重问，最多 3 次（L376–386）；有回复即停。direct 被截断不重试，WebPPL 被截断（无代码）会进入重试——这是两种方法之间的一个不对称点（规模见 §1.4：11 个 attempt）。

### 2.3 WebPPL 执行与超时
- `grader.run_program`（`pilot/grader.py` L88–129）：把候选代码 + HARNESS（`Infer({method:'enumerate'}, model)`，打印支持集与概率）写入临时文件，`subprocess.run([webppl, path], timeout=60)`；本地进程，无沙箱。并发上限 `PROGRAM_SLOTS = max(2, cpu_count)`（`run_b.py` L102）。
- 每个通过运行的程序会被**运行两次**：`grade_program`（整分布 TV）一次，`key_of_program`（加 QUERY_HARNESS 取 `expectation(__d, query)`）一次（`run_b.py` L424、L427、L179–183）。`key_of_program` 没有传 `timeout` 参数，用默认 60 s。
- 实际后果：`repair/claude/S77__0.json` 整分布 `pass`（TV=0，`seconds=58.74`），第二次运行超时 → `key.status=="no_answer"`，按 key 口径算错【直接观察】；全库仅此 1 例（`anomaly_out.txt` [5]）。文档 `EXPERIMENTS.md` §10 末已披露，影响 Claude-off WebPPL −0.3pp。
- 超时受机器负载影响：全部 attempt 中 141 个 `timeout`（记录 `seconds` 均为 60），主 8 格最终状态为 timeout 的 16 条。【无法判断】这些程序在空载或更长时限下能否完成。

### 2.4 判分
- 容差：`tolerance(truth)=max(0.0005, 0.02*abs(truth))`（`run_b.py` L166–168），`grade_value`：`|value−truth| ≤ tol` 为 pass（L171–176）。与报告 τ(p)=max(0.0005, 0.02p) 一致。
- direct 抽取：`extract_answer`（L153–163）取**最后一个** `FINAL ANSWER:` 之后的首个数（支持分数 a/b、百分号）。没有该标记 → `no_answer`。
- WebPPL：整分布 `tv<1e-3` 为 pass、支持集与参考完全不相交为 `format_mismatch`、否则 `wrong_distribution`（`grader.py` L150–155）；**报告用的"正确"是 key 口径**：对程序输出分布求 `query` 的期望，再按同一容差判（`summarize_b.key_ok` L39–44）。first = `attempts[0].key`，final = 记录级 `key`（= 最后一个 attempt 的 key；最后仍未运行则 `no_answer`，`run_b.py` L435–438）。
- 失败计分：截断/无数字/拒答/3 次 API 超时（direct）与始终未运行（WebPPL）都计入分母且算错；只有 `api_error` 不计分（`summarize_b.load` L32）。完整 cell 中没有残留 `api_error`，所以分母都是 362。
- `summarize_b.load` 对解析失败的 JSON 静默跳过（L27–31）；实际 7,679 个文件全部能解析【独立复算】，无影响。

### 2.5 缓存 / 恢复
- 任务跳过条件：目标文件存在且 status≠api_error（L332–339）。一个 `--out` 目录只能装一个题集（`problem_set.txt` 标记，L304–311；实际内容为 `bench`）。`--seed-run`（复用旧 pilot 首个程序）未使用：全部 attempt 无 `seeded_from` 字段【独立复算】。
- 未发现跨运行污染的迹象：同一 cell 内没有完全相同的长 direct 回复；同题不同 sample 的首个程序文本完全相同的有 47 组（gpt 11、gpt-think 11、claude 9、qwen 8、gemini 5、claude-think 2、glm 1）——短程序在默认温度下重复属可预期【独立复算】。`direct/claude-think/S29__0` 与 `S29__1` 的 `latency_s` 同为 958.83、usage 相同（都是 64,000 思考 token 截断、空回复）；两条都算错，对结果无影响，【无法判断】是否巧合。

### 2.6 mock / 硬编码 / 静默回退
- `run_b.py` L131–133 定义了 3 个 mock 模型（`provider:"mock_b"`），仅在 `--models mock-b-*` 时使用；结果目录中只有 12 个真实配置名与 6 个真实 model_id【独立复算】。
- 未发现硬编码分数。`summary.md` 的主表（12 行 × 3 列分子/分母）与本审计从 JSON 复算完全一致；`costs.csv` 7,678 行逐行与复算的 key_correct / input_tokens / output_tokens / cost 一致，0 处不符【独立复算，`probe4_out.txt` [4][5]】。

### 2.7 `regrade_1205.py` 做了什么、是否改变分数
- 对象：16 题 `S05 S20 S20-2 S28-2 S34-2 S36 S36-2 S45-2 S57 S57-2 S68 S71 S71-2 S73 S73-2 S75-2`（L25）在全部 repair 目录下的记录；只重判**最后一个** attempt 且仅当它当时运行成功；重新运行保存的程序，要求 `candidate_top` 与当时记录完全相同才写回（L73–75）；旧的 `grade`/`key` 存入 `regraded_1205`（L100）。
- 实际规模【独立复算，`probe2_out.txt`「regrade_1205」】：16 题共 460 条 repair 记录，369 条被重判（91 条最终未运行，不变）；369 条的 `candidate_top` 新旧完全相同（0 例不同）。状态迁移：format_mismatch→pass 且 key wrong→pass 154 条；format_mismatch→pass 且 key no_answer→pass 68 条；wrong_distribution→pass 且 key wrong→pass 44 条；format_mismatch→wrong_distribution 且 key wrong→pass 2 条（合计 **268 条 key 由错变对**，旧 key 值 200 条为 0、68 条为 None）；format_mismatch→pass 而 key 一直是 pass 的 83 条（S20、S20-2、S45-2，`query` 不涉及名字）；其余 18 条前后都错。
- **确实改变了分数，而且幅度大**，见 §3.6。
- 题库改动核对【独立复算，`probset.py` / `probset_out.txt`】：`problem_set` 与 `problem_set_frozen_1204` 的 `problems.json` 恰有这 16 题不同，变化字段只有 `reference`（16 题）与 `query`（13 题）；`description`、`question`、`return_spec`、tier 等均未变；`truth.json` 恰有这 16 题不同，`answer` 逐一相同，分布的概率多重集逐一相同（排序后最大差 0.0），只是键名变了；`reference/*.wppl` 恰有这 16 个文件不同。两套文件的 SHA-256 与 `FROZEN.txt` 记录的冻结前/修正后指纹一致。16 题的 `return_spec`（模型可见、未改）要求的正是修正后的名字（如 S71 要求 "Apple Inn"/"Harbor House"…，旧 query 为 `v === "B"`）【直接观察】。
- 即：报告附录「renamed the values returned by 16 reference programs…; no probability or key answer changed」的字面陈述属实；未陈述的是时间点与影响（§3.6、§7-A）。

---

## 3. 独立复算

**输入**：`schemeB-pilot/results/e1/**.json`（去掉 1 条 `api_error`）、`build_problems/problem_set/{problems.json,truth.json}`、`prices.json`。
**脚本**：`recompute.py`（主表、分档、分类、agreement、自家题、成本、regrade 影响；输出 `recompute_out.txt`、`textbook_trials.csv`、`textbook_cells.csv`）、`probe2.py`–`probe8.py`（专项）。
**口径**：
- 试验单位 = (model, thinking, problem, sample)；direct 与 WebPPL 按同一键配对。
- direct_correct：保存的 `grade.status=="pass"`；并用独立重写的抽取器 `my_extract`（`common.py`）+ `|v−truth|≤max(0.0005,0.02|truth|)` 重判。
- first / final：`attempts[0].key.status=="pass"` / `key.status=="pass"`；并用保存的 `key.value` 与 truth 重判。
- 交叉核对结果：direct 4,058 条三种口径（保存值 / 项目函数拷贝 / 本审计重写）0 不一致，抽取到的数值也逐条相同；WebPPL first、final 各 3,620 条 0 不一致；记录级 `grade`/`key` 与最后一个 attempt 的一致，0 例外（`recompute_out.txt` 首段 `{}`）。
- **限制**：WebPPL 的 `key.value` 与 `tv` 是运行当时写入的，本审计无法重新执行程序验证；只验证了「值 → 状态」这一步以及 `abs_error` 与 `|value−truth|` 的一致性（direct 与 repair 全部 attempt 0 例不一致）。

### 3.1 `tables/full_results.tex` Textbook 8 行（=`appendix.tex` L78–85）

Runs 的可复现定义：首个程序运行成功且状态不是 `format_mismatch`（另两种定义「首个程序运行成功」「运行成功且 key 值非空」分别在 claude-on/glm-off、glm-off 差 1，见 `probe2_out.txt` 末段）。Recovered = 收到过反馈（`n_attempts>1`）的试验中最终 key 正确的数 / 收到反馈的数。Tokens = WebPPL 全部 attempt 的（输入+输出，含思考）token 总和 ÷ direct 的（输入+输出）token 总和。

| 行 | 字段 | 报告值 | 复算值（分子/分母） | 差 | 一致 |
|---|---|---|---|---|---|
| Claude off | n / Direct / First / Final / Runs / Recovered / Δ / Tokens | 362 / 70.2 / 84.0 / 91.2 / 85.4 / 26/53 / +21.0 / 1.55 | 362 / 254→70.2 / 304→84.0 / 330→91.2 / 309→85.4 / 26/53 / +20.99 / 1,320,371÷850,483=1.55 | 0 | 是 |
| Claude on | 同上 | 362 / 90.6 / 81.5 / 96.4 / 82.0 / 54/64 / +5.8 / 0.38 | 362 / 328→90.6 / 295→81.5 / 349→96.4 / 297→82.0 / 54/64 / +5.80 / 1,592,527÷4,220,196=0.38 | 0 | 是 |
| GPT off | 同上 | 362 / 37.0 / 74.0 / 84.5 / 78.2 / 38/79 / +47.5 / 2.94 | 362 / 134→37.0 / 268→74.0 / 306→84.5 / 283→78.2 / 38/79 / +47.51 / 962,783÷327,179=2.94 | 0 | 是 |
| GPT on | 同上 | 362 / 89.5 / 88.4 / 98.3 / 89.0 / 36/40 / +8.8 / 1.04 | 362 / 324→89.5 / 320→88.4 / 356→98.3 / 322→89.0 / 36/40 / +8.84 / 1,056,775÷1,012,431=1.04 | 0 | 是 |
| DeepSeek off | 同上 | 362 / 60.8 / 38.1 / 56.6 / 43.1 / 67/206 / −4.1 / 1.52 | 362 / 220→60.8 / 138→38.1 / 205→56.6 / 156→43.1 / 67/206 / −4.14 / 2,423,430÷1,590,429=1.52 | 0 | 是 |
| DeepSeek on | 同上 | 362 / 82.9 / 79.3 / 92.3 / 80.1 / 47/72 / +9.4 / 0.60 | 362 / 300→82.9 / 287→79.3 / 334→92.3 / 290→80.1 / 47/72 / +9.39 / 5,802,242÷9,634,128=0.60 | 0 | 是 |
| GLM off | 同上 | 362 / 33.4 / 41.4 / 55.8 / 49.2 / 52/183 / +22.4 / 1.71 | 362 / 121→33.4 / 150→41.4 / 202→55.8 / 178→49.2 / 52/183 / +22.38 / 1,978,387÷1,157,951=1.71 | 0 | 是 |
| GLM on | 同上 | 362 / 71.8 / 65.5 / 86.5 / 66.6 / 76/121 / +14.6 / 0.66 | 362 / 260→71.8 / 237→65.5 / 313→86.5 / 241→66.6 / 76/121 / +14.64 / 8,177,390÷12,466,984=0.66 | 0 | 是 |

（【独立复算】`recompute_out.txt`、`textbook_cells.csv`。）注：Tokens 比值用的是**输入+输出**；若只算输出 token，比值为 0.89 / 0.19 / 4.23 / 0.64 / 0.59 / 0.54 / 0.75 / 0.60，与表中数字不同（尤其 Claude-off：1.55→0.89，方向相反）。报告图注写「tokens, including all repair calls and reasoning tokens」，没有明说含输入 token；WebPPL 的多轮对话会重复计入 prompt，这是 thinking-off 比值 >1 的主要来源。

### 3.2 95% cluster bootstrap CI（Δ = final − direct）

**我的实现**（`recompute.py::boot_diff`、`probe4.py` [3]）：以 `seed` 字段（77 个）为簇，有放回抽 77 个 seed，统计量 = 重抽样本上 Σ(final−direct) ÷ Σn（ratio 形式），10,000 次，percentile 2.5/97.5，numpy `default_rng`。为量化随机种子差异，对 30 个不同 RNG 种子各算一次，给出端点的 min–max。

| cell | 点估计 | 报告草稿 CI | 我的下限范围（30 个种子） | 我的上限范围 | 报告值是否在 MC 范围内 | `docs/E1_REPORT.md` CI |
|---|---|---|---|---|---|---|
| Claude off | +21.0 | [13.2, 29.4] | 12.9–13.2 | 29.2–29.8 | 是 | [13.0, 29.5] |
| Claude on | +5.8 | [1.2, 11.2] | 1.1–1.3 | 11.0–11.3 | 是 | [1.3, 11.1] |
| GPT off | +47.5 | [37.2, 57.3] | 36.9–37.6 | 57.1–57.6 | 是 | [37.4, 57.3] |
| GPT on | +8.8 | [3.8, 14.6] | 3.6–4.0 | 14.6–14.9 | 是 | [3.9, 14.7] |
| DeepSeek off | −4.1 | [−13.7, 5.5] | −13.9–−13.3 | 5.2–5.8 | 是 | [−13.6, 5.9] |
| DeepSeek on | +9.4 | [3.2, 16.3] | 2.8–3.2 | 16.1–16.5 | 是 | [3.2, 16.4] |
| GLM off | +22.4 | [12.6, 31.9] | 12.4–13.1 | 31.7–32.1 | 是 | [13.0, 32.1] |
| GLM on | +14.6 | [7.9, 22.2] | 7.5–7.9 | 21.9–22.2 | 是 | [7.9, 22.2] |
| Gemini (low) | +7.2 | [−0.6, 15.4] | −0.8–−0.3 | 15.3–15.7 | 是 | [−0.3, 15.7] |
| Qwen off | +6.1 | [−3.2, 15.4] | −3.3–−2.9 | 15.0–15.6 | 是 | [−3.1, 15.6] |

容差说明：10,000 次重抽下 2.5% 分位点的 Monte Carlo 标准误约 0.1pp，端点相差 ≤0.3pp 属随机种子差异。所有显著性结论（区间是否含 0）在全部 30 个种子下不变；最接近 0 的是 Claude-on 下限 1.1–1.3。
其他聚类口径（同一脚本）：固定分母、「seed 均值的均值」、按 problem 聚类（154 簇）、按试验独立（362）都算了一遍（`probe4_out.txt` [3]）。按试验独立的区间明显更窄（如 Claude-off [16.6, 25.4]），说明报告没有把 T3/T4 的 3 次采样当独立样本；按 seed 聚类是其中最保守的一类。「seed 均值的均值」口径下 Claude-on 为 [0.4, 9.1]（点估计不同，仍不含 0）。
**原始 CI 生成代码**：`appendix.tex` L76、L164 的注释写「generated by scripts/make_tables.py」。在 `mirror.git` 的 6 个分支上 `git grep make_tables` 只命中 `main:Report/sections/appendix.tex`；`git ls-tree -r` 各分支无 `make_tables` / `scripts/` 下的制表脚本（`liars-dice/initial-baseline` 的 `liars-dice/scripts/` 是该任务自己的脚本）；`git log --all -S make_tables` 只有引入报告草稿的 commit `ac14e23`【直接观察】。Textbook 分支 `git grep -i bootstrap` 只命中文档与一条模型回复，没有任何计算 CI 的代码【直接观察】。所以报告草稿与 `E1_REPORT.md` 的全部区间都**没有可追溯的生成代码**；两份文档的区间互相略有不同（如 GLM-off [12.6, 31.9] vs [13.0, 32.1]），说明至少跑过两次不同随机种子的计算。

### 3.3 `tables/extra_models.tex` 与附录 `app:extra`

| 项 | 报告值 | 复算值 | 一致 |
|---|---|---|---|
| Gemini (low) n / Direct / First / Final / Δ | 362 / 83.4 / 81.2 / 90.6 / +7.2 [−0.6, 15.4] | 362 / 302→83.4 / 294→81.2 / 328→90.6 / +7.18，CI 见上 | 是 |
| Qwen n / Direct / First / Final / Δ | 362 / 59.1 / 51.9 / 65.2 / +6.1 [−3.2, 15.4] | 362 / 214→59.1 / 188→51.9 / 236→65.2 / +6.08，CI 见上 | 是 |
| T4 增益「24.2pp for each」 | +24.2 / +24.2 | Gemini T4：direct 84/132=63.6，WebPPL 116/132=87.9，+24.2；Qwen T4：44/132=33.3，76/132=57.6，+24.2 | 是 |
| T4 区间 [7.1, 40.5]、[8.8, 40.4] | — | T4 只涉及 40 个 seed，分位点更离散；20 个 RNG 种子下 Gemini 下限 6.5–7.8、上限 39.9–40.6，Qwen 下限 8.3–9.1、上限 39.8–40.5（`probe9_out.txt`） | 是（在 MC 范围内）；这两个区间与 `E1_REPORT.md` §11.1 的数字逐字相同，即沿用了该文档的那次计算 |
| 「when they give a number it is correct 93–94%」 | 93–94% | Gemini 302/324=93.2%，Qwen 214/228=93.9% | 是 |
| 附录 `tab:models` 脚注「Gemini … after 295 of 724 direct trials and Qwen's after 144」 | 295 of 724；144 | Gemini-think direct 295 条，**direct 计划数是 362**，724 是 direct+WebPPL 的计划总数；Qwen-think 144 个文件 = 143 条有效 + 1 条 api_error | 数字对，**分母表述不准确** |
| 「a third of its responses exceeded the 30-minute limit」 | 约 1/3 | 44/143 = 30.8% | 近似成立 |

### 3.4 `results.tex` 中的 Textbook 数字

| 位置 | 报告说法 | 复算 | 一致 |
|---|---|---|---|
| L14 | GPT textbook +47.5pp, CI [37.2, 57.3] | +47.51；见 §3.2 | 是 |
| L19 | thinking-on 四模型增益 5.8–14.6pp，区间均不含 0 | +5.8 / +8.8 / +9.4 / +14.6；下限 1.1–1.3 / 3.6–4.0 / 2.8–3.2 / 7.5–7.9 | 是（**依赖 12/05 重判分**，见 §3.6） |
| L35 | T3→T4 direct 降 16–32pp，到 50%(GLM)–80%(Claude) | Claude 96.1→80.3（−15.8）、GPT 96.1→77.3（−18.8）、DeepSeek 93.9→64.4（−29.5）、GLM 81.7→50.0（−31.7） | 是 |
| L35 | WebPPL 降 1–11pp，保持在 79.5%–97.7% | Claude 97.8→93.9（−3.8）、GPT 98.3→97.7（−0.6）、DeepSeek 96.1→84.8（−11.3）、GLM 88.3→79.5（−8.8） | 是（0.6 取整为 1） |
| L36 | nested 类 direct（thinking on）62–84% | 84.1 / 83.5 / 74.7 / 62.1（n=182） | 是 |
| L36 | nested 是唯一四模型都显著的类别，+9.9 到 +20.9 | nested：+9.9 [1.7,19.5]、+14.3 [5.3,24.7]、+12.6 [1.7,24.7]、+20.9 [11.0,32.1]；compute 只有 DeepSeek 显著（+10.8 [2.1,21.4]）；process 无一显著 | 是 |
| L61 | thinking-off 失败 684/719 为错数 | 失败 108+228+142+241=719；`grade.status=="wrong_answer"` 108+225+126+225=684 | 是（其中 1 条 `glm/S37__2` 同时被截断；若按 stop_reason 先分类则为 683，即 `E1_REPORT.md` §7.1 的口径） |
| L62 | thinking-on 错数 39 | 12+10+4+13=39 | 是 |
| L62 | 「answers that never arrive (196)」 | 无数字的失败 = 截断 167（20+58+89）+ 未截断无数字 29（GPT 28 次拒给数 + Claude 1 次 refusal）+ API 超时 1（Claude）= **197**；总失败 236 = 39+197 | **差 1**：196 未含那 1 次超时，而 L56 图注把「timed out」算在「no number」里 |
| L62 | DeepSeek、GLM 触顶 58、89 次；GPT 拒答 28 次 | 58 / 89 / 28（28 条尾部文本逐条读过，均为明确表示无法给出数值；其中 27 条在 T4、1 条在 T2） | 是 |
| L63 | 有数字时正确率 95–99% | 328/340=96.5、324/334=97.0、300/304=98.7、260/273=95.2 | 是 |
| L66 | 首个程序失败 521/1448、297/1448 | 收到反馈（首个程序未运行）的试验：53+79+206+183=521；64+40+72+121=297 | 是（指「未能运行」；若指「首个程序不正确」则是 588 与 309） |
| L66 | 修复恢复 183、213 | 26+38+67+52=183；54+36+47+76=213 | 是 |
| L67 | never ran 289 / 69 | 15+35+126+113=289；7+3+22+37=69 | 是 |
| L67 | ran but wrong 116 / 27 | 17+21+31+47=116；6+3+6+12=27 | 是（116 中含 5 条 format_mismatch 与 1 条 `claude/S77__0`「分布对但取 key 超时」；27 中含 1 条 format_mismatch） |
| L67 | 「mid-tier models account for most of them」 | never ran 中 DeepSeek+GLM = 239/289、59/69 | 是 |
| L69 | 数组回调：3/2374、98/364、37/158 | 分母：主 8 格最终程序 整分布 pass 2,374；「无有效结果」= 未运行 358 + format_mismatch 6 = 364；wrong_distribution 158 —— **三个分母都是纯 Textbook，且可复现**。分子：用「`.map/.filter/.reduce/.forEach/.some/.every/.find/.findIndex/.flatMap/.reduceRight(`，排除 `_.` 前缀」得 **3 / 92 / 34**；若把 `.sort(` 也算入得 15 / 101 / 38；只匹配后跟 `function` 字面量得 3 / 93 / 34 | 3 一致；**98 与 37 未能复现**（差 5–6 与 3）。检测脚本不在仓库，【无法判断】原定义 |
| L95 | thinking-on token 比值 0.21–0.66（8 个 textbook+dice 设置中的 7 个），例外 GPT textbook 1.04 | textbook 四个：0.38 / 1.04 / 0.60 / 0.66 | textbook 部分是 |
| L97 | 每正确答案成本 Claude $0.026 vs $0.120 | WebPPL $9.041/349=$0.0259；direct $39.261/328=$0.1197 | 是 |
| L97 | 四模型 thinking-on 均为 WebPPL 每正确答案更便宜 | $0.0259<$0.1197；$0.0084<$0.0124；$0.0188<$0.0377；$0.1064<$0.2080 | 是 |
| L97 | GPT 98.3%，约 $0.008 per answer | 356/362=98.3%；$2.993/362=$0.0083（每正确 $0.0084） | 是 |
| L101 | agree 67–89%，agree 时正确 99.4–100% | 见 §3.5 | 是 |
| L102 | 不一致时程序更常正确，DeepSeek-off 除外 | only-WebPPL vs only-direct：81/5、28/7、187/15、37/5、57/72（DeepSeek-off）、45/11、114/33、70/17 | 是 |
| discussion.tex L11 | 「213 of 297 textbook cases with thinking on」 | 213/297 | 是 |
| checklist.tex L117 | 四家 textbook 运行约 $187（list price） | Claude 59.92 + GPT 9.73 + DeepSeek 20.73 + GLM 96.48 = $186.86 | 是 |
| abstract/intro | 3,960 matched pairs | textbook 部分 8×362=2,896 | textbook 部分是 |

成本口径【独立复算】：按 `prices.json` 标价（查询日 2026-11-15）、缓存输入按全价、API 超时调用按 $0，与 `pilot/costs.py`、`summarize_b.item_cost` 相同；实际扣费未知。

### 3.5 附录 `tab:agreement`（24 个数）

定义（可复现）：两种方法都给出数值且 `|direct_value − webppl_final_value| ≤ max(0.0005, 0.02·|truth|)` 记为 agree；「correct when agree」= agree 中两者都判对的比例；「either」= 至少一种判对 / 362。把容差基准换成 WebPPL 值对主 8 格结果无影响。

| cell | 报告 Agree / Correct when agree / Either | 复算 | 一致 |
|---|---|---|---|
| Claude off | 69% / 99.6% / 92.5% | 250/362=69.1% / 249/250=99.6% / 335/362=92.5% | 是 |
| Claude on | 89% / 99.4% / 98.3% | 323=89.2% / 321/323=99.4% / 356=98.3% | 是 |
| GPT off | 33% / 100% / 88.7% | 119=32.9% / 119/119 / 321=88.7% | 是 |
| GPT on | 88% / 100% / 99.7% | 319=88.1% / 319/319 / 361=99.7% | 是 |
| DeepSeek off | 41% / 98.7% / 76.5% | 150=41.4% / 148/150=98.7% / 277=76.5% | 是 |
| DeepSeek on | 80% / 100% / 95.3% | 289=79.8% / 289/289 / 345=95.3% | 是 |
| GLM off | 26% / 94.6% / 64.9% | 93=25.7% / 88/93=94.6% / 235=64.9% | 是 |
| GLM on | 67% / 100% / 91.2% | 243=67.1% / 243/243 / 330=91.2% | 是 |

### 3.6 12/05 重判分对结果的影响（报告草稿未给出的数字）

用每条记录 `regraded_1205.key` 还原修正前的 final 判定【独立复算，`recompute_out.txt`「effect of regrade_1205」】：

| cell | 重判记录数 | 错→对 | final 修正前 | final 修正后 | Δ 修正前 [95% CI] | Δ 修正后 | 剔除 16 题后的 Δ [95% CI]（n=316，两种方法都剔除） |
|---|---|---|---|---|---|---|---|
| Claude off | 42 | 31 | 299 (82.6%) | 330 (91.2%) | +12.4 [1.4, 23.0] | +21.0 | +22.5 [13.9, 31.6] |
| Claude on | 46 | 37 | 312 (86.2%) | 349 (96.4%) | **−4.4 [−13.4, 4.3]** | +5.8 | +6.3 [1.1, 12.3] |
| GPT off | 43 | 33 | 273 (75.4%) | 306 (84.5%) | +38.4 [27.3, 48.9] | +47.5 | +45.9 [35.0, 56.3] |
| GPT on | 45 | 35 | 321 (88.7%) | 356 (98.3%) | **−0.8 [−10.2, 8.2]** | +8.8 | +10.1 [4.4, 16.6] |
| DeepSeek off | 25 | 14 | 191 (52.8%) | 205 (56.6%) | −8.0 [−18.4, 2.7] | −4.1 | −0.9 [−11.1, 9.5] |
| DeepSeek on | 41 | 32 | 302 (83.4%) | 334 (92.3%) | **+0.6 [−9.1, 9.9]** | +9.4 | +10.8 [4.2, 18.0] |
| GLM off | 24 | 12 | 190 (52.5%) | 202 (55.8%) | +19.1 [8.8, 29.0] | +22.4 | +25.0 [15.2, 34.9] |
| GLM on | 39 | 29 | 284 (78.5%) | 313 (86.5%) | **+6.6 [−3.0, 16.0]** | +14.6 | +15.5 [8.3, 23.2] |
| Gemini (low) | 40 | 31 | 297 (82.0%) | 328 (90.6%) | −1.4 [−12.0, 9.3] | +7.2 | +9.5 [0.9, 18.7] |
| Qwen off | 24 | 14 | 222 (61.3%) | 236 (65.2%) | +2.2 [−7.6, 11.8] | +6.1 | +7.6 [−2.0, 16.8] |

- 主 8 格合计错→对 223 条（占 2,896 的 7.7%）；没有任何对→错。修正前后的分子与 `docs/EXPERIMENTS.md` §10 的表逐格相同；「剔除 16 题」一列的点估计与该文档 §9 的表逐格相同，区间端点相差 ≤0.6pp（单次 10,000 次重抽，未做多种子范围）。
- **thinking-on 四个模型「区间不含 0」的结论，在修正前的判分下一个都不成立**；在「改参考答案后重判」与「两种方法都剔除这 16 题」两种处理下都成立。报告引言所说 thinking-on「4 of 16 intervals favor WebPPL」恰好就是这 4 个 textbook cell。
- 修正只可能有利于 WebPPL（direct 只比一个数，不受返回名字影响）。修正的发现过程（`EXPERIMENTS.md` §9）是在看到 thinking-on 结果后、由「四家在 13 道题上全部 format_mismatch」这一异常触发，再系统比对了全部主题参考答案中的名字。剩余的同类风险：修正后主 8 格只剩 6 条 `format_mismatch`（附录「6 of 2,896」✓ 可复现：claude-on 1、gpt-off 1、deepseek-off 2、glm-off 2）；另查到 1 条疑似命名偏差被判错的 `repair/claude/S71-2__2.json`（返回 "Compass"/"Driftwood" 而题面要求 "The Compass"…，TV=0.99998，key=0），是模型未按 `return_spec` 命名，判错符合规则【直接观察，`probe2_out.txt`】。

### 3.7 汇总口径

- **微平均**：报告所有 textbook 百分比都是「正确试验数 / 362」，T3/T4 每题 3 次、T1/T2 每题 1 次，因此 T3+T4 占 312/362=86% 的权重（T4 占 36%）。按「每题权重 1」的宏平均、以及只取 sample 0（154 条）的结果【独立复算，`probe4_out.txt` [3b]】：

| cell | 微平均 D / W / Δ | 题目宏平均 D / W / Δ | 只取 sample 0 的 D / W / Δ |
|---|---|---|---|
| Claude off | 70.2 / 91.2 / +21.0 | 73.6 / 92.2 / +18.6 | 71.4 / 91.6 / +20.1 |
| Claude on | 90.6 / 96.4 / +5.8 | 92.2 / 96.8 / +4.5 | 91.6 / 98.1 / +6.5 |
| GPT off | 37.0 / 84.5 / +47.5 | 42.4 / 84.8 / +42.4 | 42.2 / 84.4 / +42.2 |
| GPT on | 89.5 / 98.3 / +8.8 | 91.3 / 98.7 / +7.4 | 90.9 / 98.7 / +7.8 |
| DeepSeek off | 60.8 / 56.6 / −4.1 | 64.9 / 59.5 / −5.4 | 63.6 / 57.1 / −6.5 |
| DeepSeek on | 82.9 / 92.3 / +9.4 | 84.8 / 93.5 / +8.7 | 83.8 / 92.9 / +9.1 |
| GLM off | 33.4 / 55.8 / +22.4 | 36.6 / 56.3 / +19.7 | 37.0 / 55.8 / +18.8 |
| GLM on | 71.8 / 86.5 / +14.6 | 76.6 / 89.0 / +12.3 | 77.9 / 85.7 / +7.8 |

  方向不变；宏平均下 Δ 小 0.7–5.1pp。报告正文（protocol.tex L26、`tab:benchmark`「154 (362)」）说明了 3 次采样，CI 按 seed 聚类，没有把 3 次采样当独立样本算区间；但百分比本身是试验加权的。
- **pooled 数字的 textbook 部分**（4 个主模型）【独立复算】：

| | n | direct 正确 | first 正确 | final 正确 | direct tokens (in+out) | WebPPL tokens (in+out) |
|---|---|---|---|---|---|---|
| thinking off | 1,448 | 729 | 860 | 1,043 | 3,926,042 | 6,684,971（比值 1.703） |
| thinking on | 1,448 | 1,212 | 1,139 | 1,352 | 27,333,739 | 16,628,934（比值 0.608） |

  用 `full_results.tex` 其余三组的百分比反推计数并与上表相加（仅作算术自洽检查）：off = (729+90+165+36)/1980 = 51.5%，first (860+153+127+34)/1980 = 59.3%，final (1043+173+149+45)/1980 = 71.2%；on = (1212+259+180+61)/1980 = 86.5%，first (1139+245+158+51)/1980 = 80.5%，final (1352+262+178+61)/1980 = 93.6% —— 与报告 L15、L21 的 6 个 pooled 数字一致【独立复算（textbook 部分）+ 推断（其余由表内百分比反推）】。Textbook 占 pooled 试验的 1448/1980=73%。
- thinking-off 的 pooled 只含 4 个主模型。Textbook 上若并入另两家已完成的 thinking-off cell：4 家 direct 50.3% → final 72.0%；加 Qwen 为 52.1% → 70.7%；6 家（含 Gemini low）为 57.3% → 74.0%【独立复算，`probe6_out.txt` [3]】。Gemini 的「最低思考」不计入 thinking-off 汇总是 `docs/PLAN.md` §6 在 11/15 预先写明的；Qwen 被排除是 12/05 运行中途的决定（`PLAN.md` §11，理由是 Token Plan 速度导致 thinking-on 超时），属结果可见之后的取舍，但 thinking-off 的 Qwen 数据是完整的。
- 「mean difference across the 16 cells falls from +13.9 to +2.4」的 textbook 部分：off 四格 +21.0/+47.5/−4.1/+22.4（均值 +21.7），on 四格 +5.8/+8.8/+9.4/+14.6（均值 +9.7）【独立复算】。

### 3.8 其他已复算项

- **去掉各家自己写的题**（`problems.json` 的 `writer` 字段；writer 分布 glm 26、qwen 26、deepseek 26、gemini 26、gpt 25、claude 25 题）：主 8 格 × 两种方法共 16 个准确率，变化最大的是 DeepSeek-off direct 60.8→62.7（+1.89pp）；报告「at most 1.9pp」一致。去掉后 Δ 及区间：Claude +20.1 [12.3, 28.6] / +5.3 [0.9, 10.9]；GPT +46.9 [37.4, 56.2] / +9.9 [4.0, 16.9]；DeepSeek −7.3 [−17.2, 2.9] / +7.7 [1.5, 14.6]；GLM +21.2 [10.9, 31.1] / +14.9 [7.3, 23.1]（off / on）——显著性结论不变【独立复算】。
- **首个程序 vs direct（各一次生成）**：thinking-on 四格首个程序都低于 direct：Claude −9.1 [−16.3, −2.5]（显著）、GPT −1.1 [−7.0, 4.7]、DeepSeek −3.6 [−10.5, 3.7]、GLM −6.4 [−15.3, 2.1]；thinking-off：Claude +13.8 [5.8, 22.1]、GPT +37.0 [26.0, 47.5]、DeepSeek −22.7 [−33.4, −11.7]、GLM +8.0 [−2.0, 18.1]【独立复算，`probe8_out.txt`】。报告 L21 以 pooled 形式（86.5 / 80.5 / 93.6）披露了这一点；thinking-on 的 WebPPL 优势完全来自 repair 轮次。
- **输出上限的作用（thinking on）**：direct 失败 236 条中 167 条是 64,000 token 截断、28 条 GPT 不给数、1 条 refusal、1 条 API 超时，只有 39 条是给了错数。只看 direct 有回复到达（未截断、未超时）的试验：Claude direct 96.2% vs WebPPL 97.1%（n=341）；DeepSeek 98.7% vs 96.1%（n=304）；GLM 95.2% vs 91.6%（n=273）；GPT 无截断，89.5% vs 98.3%。若把所有截断/超时的 direct 都记为对（上界，不是预测），Δ 变为 Claude 0.0、DeepSeek −6.6、GLM −9.9、GPT +8.8【独立复算，`probe8_out.txt`】。即 Claude/DeepSeek/GLM 三家 thinking-on 的 textbook 优势在数值上由输出上限造成的未完成回答决定；报告 L63 自己也写了「the bottleneck is budget more than reasoning quality」，但 L19 的「reliable advantage」表述没有带这个限定。
- **容差敏感性**（`docs/PLAN.md` §8 计划报告相对 1%、5% 与绝对 0.01 的敏感性；报告草稿对 textbook 未给）【独立复算，`probe4_out.txt` [2]】：

| cell | 基准 2% | 相对 5% | 相对 1% | 相对 0.5% | 约 4 位有效数字 (0.06%) |
|---|---|---|---|---|---|
| Claude off | 70.2 / 91.2 / +21.0 | 76.2 / 92.3 / +16.0 | 67.1 / 90.9 / +23.8 | 64.6 / 90.9 / +26.2 | 61.9 / 90.9 / +29.0 |
| Claude on | 90.6 / 96.4 / +5.8 | 91.4 / 96.7 / +5.2 | 90.6 / 96.4 / +5.8 | 90.1 / 96.1 / +6.1 | 88.4 / 95.9 / +7.5 |
| GPT off | 37.0 / 84.5 / +47.5 | 47.8 / 84.5 / +36.7 | 30.9 / 84.5 / +53.6 | 26.8 / 84.5 / +57.7 | 21.0 / 84.5 / +63.5 |
| GPT on | 89.5 / 98.3 / +8.8 | 90.1 / 98.3 / +8.3 | 88.4 / 98.3 / +9.9 | 86.5 / 98.3 / +11.9 | 85.6 / 98.3 / +12.7 |
| DeepSeek off | 60.8 / 56.6 / −4.1 | 65.7 / 57.5 / −8.3 | 58.3 / 56.6 / −1.7 | 55.8 / 56.4 / +0.6 | 54.7 / 56.4 / +1.7 |
| DeepSeek on | 82.9 / 92.3 / +9.4 | 83.1 / 92.5 / +9.4 | 82.3 / 92.0 / +9.7 | 82.0 / 92.0 / +9.9 | 82.0 / 92.0 / +9.9 |
| GLM off | 33.4 / 55.8 / +22.4 | 39.8 / 56.6 / +16.9 | 30.9 / 55.8 / +24.9 | 28.5 / 55.8 / +27.3 | 26.5 / 55.5 / +29.0 |
| GLM on | 71.8 / 86.5 / +14.6 | 72.4 / 86.7 / +14.4 | 71.0 / 86.5 / +15.5 | 71.0 / 86.5 / +15.5 | 70.7 / 86.5 / +15.7 |

  （每格 direct / WebPPL final / Δ；均保留 0.0005 的绝对下限。）方向在各容差下不变；2% 容差对 direct 更宽松（越严 Δ 越大），所以现用容差对主结论是保守的；thinking-off 的 direct 准确率对容差敏感（GPT-off 21.0%–47.8%）。

---

## 4. 异常与风险扫描

脚本 `anomaly.py`（输出 `anomaly_out.txt`）、`probe1.py`、`probe2.py`、`probe4.py`、`probset.py`。除注明「抽样」者外均为对全部 4,058 条 direct / 3,620 条 repair 记录的全量扫描。

### 4.1 全量检查结果【独立复算】
- **空回复**：direct 195 条 response 为空（claude-think 截断 20 + refusal 1 + 超时 1；deepseek-think 截断 58；gemini 截断 35；gemini-think 截断 36；qwen-think 超时 44）。其中被判 pass 的 0 条。
- **解析失败却判对**：0 条（判 pass 的记录都有抽取值，且值与 truth 的差在容差内）。
- **答案字段与原始文本不符**：0 条（保存的 `grade.value` 与用项目函数/独立抽取器从 `response` 重抽的值逐条相同）。
- **`FINAL ANSWER:` 行不"干净"**（最后一个命中不是单纯的数/百分数/分数）共 26 条：14 条 pass（均为 `FINAL ANSWER: FINAL ANSWER: x` 之类的重复标记或 `approximately 4.7`，抽取值正确）、4 条 wrong_answer、8 条 no_answer（「unavailable / undefined / unknown / not determined / Unable to determine」）。逐条看过命中行与保存的数值，判定都与之相符。`direct/gpt-think/S53-2__2.json`：`FINAL ANSWER: approximately 4.7`，真值 4.7439，按 2% 容差判对（只给了 2 位有效数字）。
- **多个 `FINAL ANSWER:` 且数值不同**：21 条，规则取最后一个；逐条看过，没有「取最后一个把本来对的判错/把错的判对」的情况需要纠正（例如 `glm/S05-2__2` 前一处命中是推导中的句子）。
- **未截断却没有数字**：32 条（gpt-think 28、gpt 3、claude-think 1 条 refusal）。32 条尾部文本全部读过：31 条都是模型明确表示不借助计算无法给出数值，1 条为空（refusal）。不存在「有数字但因格式没被抽到」的情况。
- **量纲错误**：1 条 `direct/claude/S59__2.json` 给 0.9（真值 0.00866；若当成百分数则对）——按规则判错，合理。
- **WebPPL：整分布 pass 但 key 不 pass**：1 条（`repair/claude/S77__0.json`，见 §2.3）。**key pass 但整分布不 pass**：10 个完整 cell 共 25 条（主 8 格 22 条：claude-off 2、claude-on 2、gpt-off 6、deepseek-off 5、deepseek-on 3、glm-off 3、glm-on 1），TV 0.002–0.25；其中 `S30`/`S30-2`（返回 `{stayWins, switchWins}`）8 条是联合分布错而被问的边缘概率恰好对（TV 0.07–0.25）。按 key 口径算对，与 direct 的判法对称；若改用整分布口径，主 8 格 WebPPL final 合计少 21 条（2,395→2,374，−0.7pp）。
- **TV 阈值一致性**：pass 的记录 `tv<1e-3`、wrong_distribution 的 `tv≥1e-3`，0 例外。
- **oracle 在不同模型目录间是否一致**：记录里不存 truth，只存 `abs_error`；用当前 `truth.json` 重算 `|value−truth|` 与保存的 `abs_error` 比较，direct 与 repair 全部 attempt 0 例不一致（阈值 1e-6）——说明所有目录都是对同一组 key answer 判的分（16 道修正题的 key answer 未变，见 §2.7）。
- **与 `build_problems/answers` 是否一致**：165 个文件（154 主题 + 11 道 sweep 题）的 `answer` 与 `truth.json` 全部相同（1e-9）；分布概率全部相同；149 个键名相同，16 个与 `problem_set_frozen_1204/truth.json` 的旧键名相同（即 `answers/` 未随 12/05 修正更新，`FROZEN.txt` 也写了「fact lists … still have the old names」）；`tv_webppl_python` 最大 1.6e-12；`verify/` 下每道主题都有 Python 解文件。Python 解本身未在本审计中运行。
- **`problem_set` vs `problem_set_frozen_1204`**：见 §2.7，差异确如报告所说仅限 16 道题的返回值名字（及相应 query、分布键名），概率与 key answer 不变【独立复算】。

### 4.2 边界样本（全量列出后逐条看数值）
- direct 误差落在 [0.5τ, 2τ] 的共 148 条：68 条 pass、80 条 wrong（`anomaly_out.txt` [4]）。阈值两侧的判定都与公式一致；最靠近阈值的两条 `deepseek/S26-2__0`（err 0.00943 vs τ 0.00942）、`gpt/S42__2`（0.00969 vs 0.00967）判错，是严格按公式。
- 2% 容差会放过**近似正确但推导不同**的答案。例：`deepseek/S16__1` 答 0.3226（=10/31），真值 0.3171（=13/41），误差 0.87τ，判对；`S52-2` 上 glm/glm-think/qwen/claude 多次给 0.5701–0.571、gpt/gpt-think 给 0.556051（真值 0.560488，后者被 6 个家族的 WebPPL 程序精确复现），都判对；而结构相同的 `S52` 上的 0.7964（真值 0.7792，误差 1.10τ）判错。这类情况只影响 direct，方向是抬高 direct（见 §3.8 容差敏感性）。
- WebPPL final key 误差在 [0.25τ, 2τ] 的只有 10 条（6 条 pass、4 条 wrong），其余都是精确命中或明显偏离。

### 4.3 抽样人工核对（抽样，不是全量）
- 规则：`random.Random(20261220)`；在主 8 格的 direct 记录中按 `_rel` 排序后，从 pass 中抽 12、wrong_answer 中抽 10、no_answer 中抽 6；在主 8 格 repair 记录中从 key pass 抽 6、wrong_answer 抽 6、no_answer 抽 4。共 **44 条**（`anomaly_out.txt` [6][6b] 列出了文件、保存的判定、真值、回复尾部 300 字符或程序尾部/输出分布前几项）。
- 结果：28 条 direct 全部判分正确（12 条 pass 的最终数值与真值相符；10 条 wrong 的最终数值确实偏离；6 条 no_answer 中 5 条为截断、1 条为 GPT 明确不给数）。16 条 WebPPL：6 条 pass 的输出分布前几项与 truth 分布相符；6 条 wrong 的输出分布确与 truth 不同；4 条 no_answer 最终状态为 runtime_error/timeout。**44 条中未发现误判**。
- 另外全读的专项集合（非随机）：32 条「未截断无数字」、26 条「不干净的 FINAL ANSWER 行」、21 条「多个 FINAL ANSWER」、10 条 format_mismatch/TV≈1 可疑记录。
- 由此对评测器误判率的估计：direct 方向，在已检查集合内为 0；全量的「重抽取一致性」保证了数值抽取这一步没有实现分歧。WebPPL 方向，「值→状态」这一步全量一致；程序实际输出未重跑。**不能据此给出一个有统计意义的总体误判率上界**（随机抽样只有 44 条：若总体误判率为 5%，44 条全对的概率约 10%）。

### 4.4 与 oracle 不一致的答案聚集（题目歧义/参考答案风险的结果侧信号）
`docs/PLAN.md` §8 把「几个强模型一致给出另一个答案的题要复查」列为有效性检查，`E1_REPORT.md` §12 把它列为未做的 E3。本审计做了一次机械扫描【独立复算，`probe4_out.txt` [1]】：对每道主题收集全部数值答案（direct 值与 WebPPL final key 值），找出「≥5 个答案、来自 ≥3 个家族、彼此在 0.5% 内、但不在 oracle 容差内」的簇，得到 5 个：
- `S29-2`、`S29`、`S01`：分别聚集在 0.5、0.5、1.0，全部来自 direct（多为 thinking-off 的猜测/退化推理），不构成对 oracle 的质疑。
- `S16`：5 个 WebPPL 程序输出 1（退化）。
- **`S02`（T4，oracle 0.677799）**：8 个答案聚集在 0.6273–0.6282，来自 4 个家族，其中 6 个是 WebPPL 程序输出（claude-off、claude-on×2、deepseek-on、gemini、glm-on），另有 claude-on 的 2 个 direct 答案；oracle 只被 GPT 的 5 个程序复现（gpt-off 2、gpt-on 3）。同一 seed 的 `S02-2` 上 oracle 被 deepseek-on、glm-on、gpt-on 三家程序复现。【无法判断】S02 的题面是否存在第二种合理读法；需要对照题面与参考程序人工复查。涉及每格 3 条试验。
- 所有主题都至少被某个 cell 的某种方法答对过；没有 WebPPL 在 10 个 cell 中全错的题；direct 在所有 cell 全错的题有 5 道：S02、S29、S29-2、S32、S53（均 T4）。

---

## 5. 文档 vs 数据

### 5.1 分支内文档【独立复算对照】
- `schemeB-pilot/results/e1/summary.md`「Key probability accuracy」表 12 行 × 3 列的分子/分母与复算全部一致；`costs.csv` 7,678 行逐行一致（§2.6）。
- `docs/E1_REPORT.md`：§3（总体，3 张表的准确率与 Δ）、§4（分档准确率与 T3/T4 的 Δ）、§5（分类）、§6（开/关思考的点估计）、§7.1（direct 失败构成，按「先看是否截断」分类：GLM-off 给了数但错 224 + 截断 17）、§7.2（WebPPL 失败构成）、§8（agreement，含 only-direct / only-WebPPL 计数）、§9（费用、输出 token、用时）、§10（去掉自家题；修正前 thinking-on Δ 为 −4.4 到 +6.6）、§11（Gemini/Qwen）——思考关、思考开两组表中的点估计与计数，本审计逐格对照复算输出，全部一致；「合在一起」各表的准确率是两组分子相加（抽查 §3.3 的 8 个数一致）。§3、§4 的区间与我的计算相差在 MC 范围内（T4 区间见 `probe9_out.txt`）。**未单独复算**：§6（开−关思考）的区间、各「合在一起」表的区间、§11.2 的同子集对比表。唯一发现的口径差异：§11.1 Gemini「给出同一个数 282 / 其中答对 280」，按「容差以 truth 为基准」是 281/280，按「以 WebPPL 值为基准」是 282/280。
- `docs/EXPERIMENTS.md` §10 的修正前/后表、§9 的「去掉 16 题」表：与复算一致（§3.6）。§4、§6、§8 中较早的中间结果（如 Claude-off WebPPL 83%）是修正前的数字，文档自己在 §9–10 标明作废。
- `README.md`（task1-textbook）结果表：与 `E1_REPORT.md` 相同。
- `presentation/WebPPL_final_presentation.pptx` 第 7 张（`pptx_out.txt`）：8 组「direct / WebPPL」与复算一致；「WebPPL is more accurate in 7 of 8 settings」「Thinking off: up to +48 points」「Thinking on: +6 to +15 points」成立。`speech_script.md`「more than half of its answers had a program that failed to run at least once」= 206/362=57% 成立。幻灯片与讲稿都没有提 12/05 的重判分。

### 5.2 报告草稿 vs 数据 / vs 分支文档 的出入（逐条）
1. `results.tex` L62「(196)」→ 数据为 197（或把图注里的「timed out」去掉）。差 1。
2. `results.tex` L69 的 98/364、37/158 → 未能复现（92–93、34；或含 `.sort` 的 101、38）；3/2374 可复现。
3. `appendix.tex` L25「295 of 724 direct trials」→ direct 计划数为 362；724 是两种方法合计。「Qwen's after 144」→ 144 个文件中 1 条是 `api_error`，有效 143（`E1_REPORT.md` §11.2 写的是 143）。
4. `appendix.tex` L230「One later correction renamed … no probability or key answer changed」与 `benchmark.tex` L21「Tiers and problems were frozen before any tested model saw them」→ 字面属实，但**未披露修正发生在看到 E1 结果之后、且改变了 223 条主试验的判定与 thinking-on 的显著性结论**；分支文档 `EXPERIMENTS.md` §9–10、`E1_REPORT.md` §1/§10、`FROZEN.txt` 有完整披露。另外，「before any tested model saw it」需与以下事实并读：被测的 6 个模型家族同时是出题时的写手与核对模型（`PLAN.md` L151；报告附录 `app:construction` 有说明），且 12/04 的试跑用了题库中的 S11 与 S60-2 两题（`EXPERIMENTS.md` §1）。
5. `appendix.tex` L270「The textbook prompts are reproduced verbatim」→ primer 的 `flip(p)` 一行少了「(true with probability p)」。
6. `protocol.tex` L17「A program that fails to run or returns the wrong type is sent back」→ textbook 不反馈 wrong type（附录 `tab:protocol` 与 L57 已注明）。
7. `appendix.tex` L353「We release … scored records, but not raw model responses」→ Textbook 分支的 7,678 条记录包含完整 prompt 与原始回复文本【直接观察】。属发布说明与仓库内容不一致，不影响数值。
8. `protocol.tex` L9 / `tab:models`「output budgets … including reasoning」→ 对 4 个主模型成立（截断时 billed output 恰为上限）；Gemini (low) 有 3 条未截断回复的 billed output 超过 16,000（§1.3），仅涉及附录的 Gemini 行。
9. 报告正文没有说明 Tokens 比值含输入 token（§3.1 注）。
10. 报告的区间与 `E1_REPORT.md`/README 的区间逐格略有不同（≤0.4pp），因为是不同随机种子的两次计算；两者的生成代码都不在仓库。

---

## 6. 缺失产物

### 6.1 引用但在任何分支都找不到
| 产物 | 被哪里引用 | 检查方式 |
|---|---|---|
| `scripts/make_tables.py` | `Report/sections/appendix.tex` L76、L164 注释 | `git -C mirror.git grep make_tables <各分支>` 仅命中该 tex；`ls-tree -r` 各分支无此文件 |
| 生成 `figures/fig3_gaps.pdf`、`fig4_difficulty.pdf`、`fig5_anatomy.pdf`、`fig6_cost.pdf`（均含 textbook 数据）的绘图代码 | `results.tex` | `git grep fig3_gaps` 等仅命中 `results.tex`；各分支无对应脚本 |
| Textbook 的 bootstrap CI、分档/分类表、agreement 表、「去掉自家题」表、JS 数组回调统计的计算代码 | `docs/E1_REPORT.md`、报告草稿 | Textbook 分支 `git grep -i bootstrap` 只命中文档与一条模型回复；`summarize_b.py` 不计算这些 |

### 6.2 被 `.gitignore` 明确排除（`task1-textbook/.gitignore` L1–17，L6 注释「Not shared」；文档中有引用）
- `schemeB-pilot/results/*` 中除 `e1/` 以外的全部：`e1_before_fix_1205/`（修正前的 369 个记录文件、旧 `summary.md`/`costs.csv`）、`trial-1204/`、10 月 pilot 运行、smoke 测试。
- `schemeB-pilot/results/e1/stop/`、`e1/budget_monitor.log`、`e1/concurrency_log.jsonl`；`schemeB-pilot/probe_concurrency.log.jsonl`；`schemeB-pilot/scheduled/`（Qwen 定时脚本）；全部 `*.log`（`results/e1.log`、`e1-gemini.log`、`e1-think5.log`、`e1-think5b.log`、`e1-claude-think-fix.log`、`e1-qwen-think.log`、`e1-glm-think-fill.log`，均在 `EXPERIMENTS.md` 中被引用为证据）。
- `docs/checkpoint*.md`、`CLAUDE.md`、`build_problems/check/*/superseded_*/`、`materials/*`（第三方题源，仅留 README 与 bnlearn）、`node_modules/`（WebPPL 安装）、`.env`。
- 影响：修正前的判定可由每条记录的 `regraded_1205` 字段完整还原（本审计已用），所以 `e1_before_fix_1205/` 的缺失不妨碍核对；运行日志的缺失使「哪些条目曾是 api_error 并被重跑覆盖」「重启时作废了哪些在途条目」无法从仓库独立核实。

### 6.3 仓库中存在、足以支持复算的
逐样本记录（含 prompt、原始回复、代码、usage、时间戳）、`costs.csv`、`summary.md`、`problem_set/` 与 `problem_set_frozen_1204/`（含 `reference/*.wppl` 各 165 个）、`answers/`、`verify/`、运行与判分代码、`prices.json`、`concurrency.json`、`models.json`。

---

## 7. 问题清单（按严重度）

**A.（中–高，披露问题）结果产生后修改参考答案并重判分，报告草稿未充分披露。** 事实见 §2.7、§3.6。修正的实质合理性有证据支持，且剔除 16 题的稳健性分析同向；问题在于草稿正文/附录没有写明时间点与影响（thinking-on 四格由「全部不显著」变为「全部显著」；引言「4 of 16 intervals favor WebPPL」全部来自这 4 格）。

**B.（中）表格、区间、图的生成代码缺失。** `scripts/make_tables.py` 不存在于任何分支；Textbook 分支也没有 CI/分层分析代码（§3.2、§6.1）。数值本身本审计已独立复现，但读者无法用仓库复现。

**C.（中–低）thinking-on 的 textbook 优势在三家模型上由 64,000 token 截断决定。** direct 失败 236 条中只有 39 条是错数；在 direct 有回复到达的试验上 DeepSeek、GLM 的 direct 高于 WebPPL（§3.8）。草稿在 L62–63 给出了这些计数，但 L19「reliable advantage」未带此限定。

**D.（中–低）两种方法的尝试预算不对称。** WebPPL 最多 3 次生成（含截断后重试），direct 1 次；只比首次生成时 thinking-on 四格 WebPPL 均低于 direct（Claude 显著）。草稿以 pooled 数字披露了 first vs final。

**E.（中–低）未复现的数字**：JS 数组回调 98/364、37/158（§3.4）。

**F.（低）数字/表述小错**：196→197；「295 of 724 direct trials」；「144」vs 143；prompt「verbatim」；「not raw model responses」与仓库内容不符；Tokens 比值未说明含输入 token（§5.2）。

**G.（低）容差与口径**：2% 容差放过近似答案（只利好 direct，结论保守）；计划中的容差敏感性分析未出现在草稿；百分比是试验加权（T3/T4 占 86%），宏平均 Δ 小 0.7–5.1pp（§3.7、§3.8、§4.2）。

**H.（低）模型取舍**：4 个主模型是 12/05 运行中途确定的（Gemini 的单列是预先规定；Qwen 的排除是事后，理由为成本/超时，有记录）；Qwen thinking-off 的完整结果（Δ +6.1，区间含 0）只在附录。

**I.（低）执行环境的非确定性**：60 s 时限 + 并发执行；`claude/S77__0` 因第二次运行超时被判错（已披露）；141 个 attempt 级超时无法复核。

**J.（低）可追溯性**：无法确定运行所用代码版本；运行期间改过代码；`.gitignore` 注释日期（12-06）晚于所在 commit 的时间戳（12-05 21:49 −0500）。

**K.（低，待复查）`S02`**：4 个家族的程序收敛到 ≈0.628 而非 oracle 0.678（§4.4）。

未发现：伪造/硬编码分数、mock 结果混入、重复计数、漏算失败、答案或参考程序泄漏进 prompt、判分实现与文档公式不符。

---

## 8. 无法核实的范围

1. **WebPPL 程序的实际输出**（`key.value`、`tv`、`candidate_top`、运行/报错状态）：本机无 webppl 且不允许安装，未重新执行任何程序。已核对的只是这些保存值之间及其与 truth 的一致性。`regrade_1205.py` 自述的「重跑后前 4 个最可能值与当时记录相同」在记录层面表现为新旧 `candidate_top` 相同（369/369），但这同样是保存值。
2. **API 侧事实**：实际服务的模型版本、thinking 参数是否生效（deepseek/glm/qwen 的 thinking-off 只能看到 usage 不含 reasoning 字段）、时间戳真实性、实际计费。
3. **被覆盖/作废的记录**：`api_error` 重跑会覆盖原文件；进程重启时在途条目不留文件；日志未入库。
4. **修正前备份目录**与 12/04 试跑结果未入库（前者可由 `regraded_1205` 字段还原）。
5. **oracle 的正确性**：本审计只核对了 `truth.json` 与 `answers/` 的一致性和 WebPPL–Python 的记录 TV，没有重算任何一道题的答案；`S02` 的疑点未裁决。
6. **报告中的图**（fig3–fig6 的 textbook 部分）：无绘图代码与数据文件，未逐点核对图中数值，只核对了正文和表格中的数字。
7. 非 textbook 部分（Liar's Dice、Hold'em）的数字不在本审计范围；§3.7 中用到的其余三组计数是由 `full_results.tex` 的百分比反推的。

---

## 9. 脚本与输出清单（`scripts_textbook\`）

| 文件 | 作用 | 输出 |
|---|---|---|
| `common.py` | 加载器、独立重写的 direct 抽取/判分、项目抽取函数的逐字拷贝（`run_b.py` L137–163）、token/成本口径 | `_records.pkl`（缓存） |
| `ledger.py` | §1 运行台账、prompt 检查 | `ledger_out.txt` |
| `recompute.py` | §3 主复算；写出两份 CSV | `recompute_out.txt`、`textbook_trials.csv`、`textbook_cells.csv`、`_trials.json` |
| `probset.py` | 题库两版本 diff、`answers/` 一致性、SHA-256 | `probset_out.txt` |
| `probe1.py` | 特殊记录（超时、refusal、api_error、截断仍有数字） | `probe1_out.txt` |
| `probe2.py` | 反馈循环不变量、regrade 迁移、thinking token、Runs 定义、JS 回调 | `probe2_out.txt` |
| `probe3.py` | JS 回调方法的多种定义尝试 | `probe3_out.txt` |
| `probe4.py` | 非 oracle 答案聚集、容差敏感性、bootstrap 多种子/多口径、`costs.csv` 与 `summary.md` 交叉核对 | `probe4_out.txt` |
| `probe5.py` | 单题逐 cell 明细（S02、S02-2、S52、S52-2） | 终端 |
| `probe6.py` | 时间线、剔除 16 题、六家汇总、`E1_REPORT` §7.2 构成、杂项 | `probe6_out.txt` |
| `probe7.py`、`probe8.py`、`probe9.py` | return_spec 统计、Gemini 超限、prompt 逐字性；首次生成对比与截断上界；T4 区间 | `probe7_out.txt`、`probe8_out.txt`、`probe9_out.txt` |
| `anomaly.py` | §4 全量异常扫描与抽样（种子 20261220） | `anomaly_out.txt` |
| `pptx_text.py` | 幻灯片文字抽取 | `pptx_out.txt` |

**机器可读交付**：
- `textbook_cells.csv`：每行一个 (model, thinking)。字段 `model, thinking, n, direct_correct, first_correct, final_correct, first_ran, first_ran_valid, first_ran_paper, fed_back, recovered, never_ran, ran_wrong, direct_wrong_number, direct_no_number, direct_tokens_total, webppl_tokens_total, direct_out_tokens_total, webppl_out_tokens_total, direct_cost_total, webppl_cost_total, first_dist_pass, final_dist_pass`。`first_ran`=首个程序运行成功；`first_ran_paper`=再排除首个程序为 format_mismatch 的（与报告 Runs 列一致）；`direct_no_number`=no_answer+api_timeout；token 总数为输入+输出（含思考）。末两行是不完整的 gemini-think / qwen-think（只有 direct 字段，其余留空，因为没有 WebPPL 记录）。
- `textbook_trials.csv`：4,058 行，每行一个 (model, thinking, problem_id, sample)，含 `seed, tier, category, writer, truth, direct_correct, webppl_first_correct, webppl_final_correct, direct_state, direct_status, direct_stop_reason, direct_value, webppl_state, webppl_first_status, webppl_final_status, webppl_first_key_status, webppl_final_key_status, webppl_final_value, n_attempts, first_ran, first_ran_valid, first_ran_paper, fed_back, regraded_1205, webppl_final_correct_before_regrade, direct_in_tokens, direct_out_tokens, webppl_in_tokens, webppl_out_tokens, direct_cost, webppl_cost` 以及三列本审计独立重判的 `*_my`。gemini-think / qwen-think 的行 WebPPL 字段为空。
