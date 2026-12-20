# Texas Hold’em protocol v3

**Collection complete.** All 48 baseline pilot trials and 720 held-out trials are complete. Keep the original [frozen configuration](protocol.json) and local `runs/full-v3` archive intact. The [two-street supplement](STYLES.md) used a separate dataset, manifest and reporting panel. Both evaluations are in the [comparative report](results/README.md).

## References

The `fengyu/poker-baseline` branch keeps v1 and v2 readable for historical scoring. V3 uses the v2 Docker image and a new harness supplied over stdin. The public candidate table is available to generated programs as `hands`. This allows separate semantic replays without editing generated code.

Use Xingyu's game experiment as the primary reference. Borrow Yibo's adaptive scheduling and budget controls. Keep poker's exact oracle, native API routes, Docker isolation and three-outcome scoring.

| Reference | Pinned revision and relevant files |
| --- | --- |
| Xingyu · Liar’s Dice | [977d174 · repair metrics](https://github.com/JamesSu3217/Machine-Programming-Final-Project/blob/977d174ed4dd57e2c131f2960a0c4456698e71e9/liars-dice/REPAIR_METRICS.md) and [runner directory](https://github.com/JamesSu3217/Machine-Programming-Final-Project/tree/977d174ed4dd57e2c131f2960a0c4456698e71e9/liars-dice/ldice/textbook). Read `prompts.py`, `protocol.py`, `experiment.py`, `grader.py` and `compare72.py`. |
| Yibo · Textbook | [ad6db0c · Scheme B](https://github.com/JamesSu3217/Machine-Programming-Final-Project/tree/ad6db0cad20890794772633adef00b3856d765f1/task1-textbook/schemeB-pilot) and [providers](https://github.com/JamesSu3217/Machine-Programming-Final-Project/blob/ad6db0cad20890794772633adef00b3856d765f1/task1-textbook/pilot/providers.py). Read `run_b.py`, `concurrency.json` and `budget_monitor.py`. |

The corresponding local worktrees are siblings named `Final-Project-LiarsDice` and `Final-Project-Textbook`. Keep the references unchanged.

## Why v3 needs a fresh pilot

The local, Git-ignored `runs/full-v1/` holds the incomplete DeepSeek pilot. `runs/full-v2/P01-four-models.md` summarizes all 48 revised trials from 73 API calls. The other 720 rows are unrun placeholders. Preserve both archives for regression tests and historical reporting.

- Claude Direct scored 1/6 under strict JSON extraction and 6/6 when surrounding prose was accepted. Three rejected Claude programs also gave correct answers when their code blocks were extracted and replayed offline.
- The v2 WebPPL prompt omitted the team's standard language primer and asked the model to implement inference and print probabilities. Twelve failed attempts involved categorical parameters. GLM exhausted both repairs on all six programs. The pilot cannot establish how much of the gap the new design will resolve.
- Xingyu's published results agree with her proposal across 456 WebPPL trials. The audit found 44 repaired trials, 66 feedback calls and 23 recoveries. Her generic runner can count an API timeout as an attempt. Follow the written proposal for this edge case.

## Experiment design

Keep the same [cases](data/cases.jsonl) and [exact answers](data/answers.jsonl). Each position has Random, Omniscient and Private policies. Both methods receive the same public information, candidate hands, prior weights, hand categories and showdown outcomes. The task measures conditional probability given an observed bet. The scorer derives call or fold and regret from the predicted distribution.

| Split | Positions | Questions | Initial trials across four models |
| --- | --- | ---: | ---: |
| Development pilot | P01 | 3 | 48 |
| Held-out evaluation | P02–P16 | 45 | 720 |

Use one sample for each question × model × thinking setting × method. Keep all policies of one position together. P01 informed the protocol and must be reported separately. Defer repeated samples, Python generation, enhanced prompts and additional difficulty variants to clearly labeled follow-ups.

### Prompts, extraction and execution

1. **Direct.** Use Xingyu's probability expert system prompt. Allow reasoning without code. Request at least eight decimal places and a final line such as `FINAL ANSWER: {"win":0.25000000,"tie":0.15000000,"lose":0.60000000}`. Read the last valid marked distribution, allowing Markdown emphasis, case variations, whitespace before the colon and either `:` or `：`. Only replies with no recognized marker may use the single unambiguous JSON object fallback. Reject duplicate keys. Record literal formatting compliance separately.
2. **WebPPL.** Use the team's WebPPL expert system prompt and standard quick reference, including functional restrictions and categorical syntax. Ask for a zero-argument `var model = function() { ... };` that samples the hidden hand, conditions on the bet and returns exactly one of `"win"`, `"tie"` or `"lose"`. The model supplies no outer inference or printing code.
3. **Extraction.** Prefer the last fenced block defining `model`, then the last code block. Accept complete raw source and keep helper declarations. Save the original reply and extracted source separately. Use no reference probabilities when choosing a candidate.
4. **Harness.** Append trusted exact enumeration and distribution extraction code inside the existing isolated WebPPL 0.9.15 execution path. Run once per attempt. Convert log scores to probabilities. Reject unexpected return types and labels. Fill absent permitted outcomes with zero. Thirty of the 45 evaluation questions have zero tie probability.
5. **Isolation.** Preserve non-root, read-only, network-disabled Docker execution with no host mounts, bounded resources and a 60-second program limit. Keep bounded traces local and send only sanitized diagnostics. Never give generated programs access to credentials or the oracle.

### Correctness and analysis

Use the same numerical check for both methods. The primary score requires a valid distribution and total variation distance **≤ 0.001**. Keep the existing per-component checks of absolute error ≤ 0.000001 and error ≤ `max(0.0005, 0.02 × target)` as secondary measures. The teammates' main scalar answer check uses the latter tolerance.

The frozen v3 rule requires three finite numbers in [0, 1] with a sum within 0.000001 of one, inclusive. Request eight decimal places because rounding the exact evaluation answers to four significant digits failed this check on 11/45 questions. Eight decimal places passed all 45. Precision compliance is reported separately from numerical accuracy.

Report action accuracy, regret in chips, probability error, valid counts and matched valid pairs. Either action is optimal at zero call EV. Record invalid predictions as accuracy failures and leave their continuous errors undefined. Compare methods within question and sample. Follow Xingyu's paired bootstrap with 10,000 resamples of the 15 held-out positions, keeping policy variants together. Show policy and range-size breakdowns. Range size and prior weighting are coupled.

For supplementary semantic checks, replay eligible programs offline under changed prior weights, bet likelihoods or reordered candidate hands. Apply the same change to the oracle. State coverage and distinguish modeling errors from implementation errors. Keep diagnostic edits separate from official scores.

## Repair policy and five shared metrics

Allow one initial WebPPL generation and up to two feedback-based repairs in total. Missing code or model, syntax errors, runtime errors, execution timeouts and invalid return formats share this budget. Include the previous response and a short error or format requirement. Never disclose the target, numerical error or solution. Stop at the first valid execution even if numerically wrong. Direct receives no feedback.

Follow Xingyu on format repair. Yibo's historical E1 runner excluded `format_mismatch`. Preserve truncation flags. V3 grades complete extractable answers and applies ordinary failure rules to incomplete outputs.

API failures produce no candidate program. Log transport events separately, retry the unchanged conversation within bounded limits and account for possible charges. Do not count transport retries as repairs or failed first programs. Flag unresolved cases as incomplete and report coverage.

Group by task, dataset version, protocol, model, thinking setting and prompt variant. Let N count evaluated WebPPL trials including exhausted failures. Pair Direct and WebPPL by question and sample.

| Metric | Definition |
| --- | --- |
| First-attempt accuracy | Correct first answers / N |
| Final accuracy | Correct final answers / N, including trials needing no repair |
| Execution success rate | First programs that ran and returned the required format / N |
| Repair recovery rate | Repaired trials ending correct / trials receiving any feedback |
| Repair token overhead | Sum of input and output tokens across all feedback calls, including unsuccessful ones |

Show counts and percentages. With no repairs, report recovery as N/A and overhead as zero. Missing usage makes overhead unknown. State how many calls lack usage. Count reasoning and cached input only once. Check that final correct minus first correct equals recovered trials. Direct execution and repair metrics are N/A.

## Runtime and integration

Keep the native model IDs and controls in [plan.py](plan.py) and routes in [native.py](native.py). Omit temperature. Use the shared declared settings of 16,000 output tokens and 600 seconds for thinking off, 64,000 and 1,800 seconds for thinking on. Record requested controls, returned model and actual reasoning usage where reported. Individual Liar’s Dice provider scripts override some timeouts.

- **Scheduling.** Start conservatively with proposed provider worker limits of Claude 2, GPT 2, DeepSeek 4 and GLM 3. Share each limit across thinking modes. Keep each trial's repairs sequential. Bound Docker execution separately. Reduce concurrency on genuine rate limits. Pause only the affected provider for exhausted funds or authentication failures.
- **Accounting.** Use one synchronized writer and atomic call reservations. Include in-flight requests when enforcing limits. Track estimates separately by provider, account and currency. Distinguish call limits from currency limits. Do not assume dashboard balances or copy Yibo's measured quotas.
- **Recovery.** Journal responses before execution. Bind cache entries to the complete request, protocol, endpoint and sample identity. Resume without repeating saved calls. Preserve independent samples. Reject incompatible checkpoints and keep v1/v2 readable offline after prompts change.
- **Exports.** Save task, split, version, position, policy, sample, prompt variant, attempt, grade, timing, usage, stop reason and repair history. Export zero-based team sample IDs with a documented mapping. Separate API, Docker and queue time. Validate coverage before computing denominators. Keep credentials, raw replies and traces out of Git.

## Final alignment check

Both GitHub branch tips matched the revisions pinned above on December 20. The local reference worktrees were clean. The main design follows Xingyu's Original WebPPL comparison and written repair policy. Yibo supplies the shared model settings and the scheduling pattern. The methods are comparable across tasks. Each task still has its own answer contract and difficulty.

| Area | Result of the comparison |
| --- | --- |
| Settings | Checked all 768 manifest rows against both model files. All eight model/think combinations agree on model ID, controls, output cap, declared timeout and omitted temperature. Checked the constructed native request body against Yibo's field conventions, including Claude's top-level system message and GPT's `max_completion_tokens`. Both system strings and the standard primer match exactly. Problem text and return instructions are poker-specific. |
| Actual timeouts | Poker uses the declared 600/1,800 seconds. Xingyu's Terra and GLM pilot scripts use 1,800 in both modes. Her DeepSeek batch caps the connection timeout at 600 seconds and can shorten it to meet a batch deadline. Treat latency and timeout rates separately from accuracy. |
| Execution | Like Xingyu, run exact enumeration once per attempt and derive the answer from that distribution. Yibo may run a second query. Poker supplies the public `hands` array, preserves raw helpers, looks for a zero-argument definition in fences, rejects extra stdout and isolates code in Docker. The teammates' extractors look for the word `model` and can discard helpers before a raw definition. |
| Scoring | Both teammates score a scalar with their relative/absolute tolerance. Their auxiliary distribution graders use TVD < 0.001. Poker's agreed primary criterion is inclusive TVD ≤ 0.001 on three outcomes for both methods. Its `textbook_pass` applies the scalar tolerance to **each** component. Report the criterion with each task's accuracy. |
| Feedback | Follow Xingyu on invalid return formats. Yibo's E1 omits these from repair. Both generic loops can consume a try for an API timeout. Follow Xingyu's written guide by separating transport attempts from program attempts. Prior replies and sanitized errors are the only new feedback. |
| Sampling and analysis | One sample and Original WebPPL only. Like Xingyu, resample paired positions with replacement using seed 72, 10,000 draws and percentile indices 250 and 9,749. Poker requires all 15 evaluation positions and keeps three policies together. The pilot has no bootstrap interval. |
| Operations | Borrow Yibo's shared limits across thinking modes, backoff and separate program slots. Use our smaller provider pools, two Docker slots, cumulative estimated currency reservations and per-invocation HTTP limits. Keep native routes even where a reference config includes Bedrock profiles. |

**Direct formatting resolved before collection.** The [v3 parser](v3.py) accepts the teammates' marker variants, including `**FINAL ANSWER:**`, `FINAL ANSWER :` and `final answer：`. It also handles `**FINAL ANSWER**:` and asterisks around the JSON object. Emphasis is handled at the boundary of the object. JSON keys and numbers still undergo the same validation. When markers are present but none carries a valid distribution, the answer is invalid even if an earlier unmarked estimate is valid.

For example, `**FINAL ANSWER:** {"win":0.33333333,"tie":0.16666667,"lose":0.50000000}` earns full numerical credit for P01 Random. Its separate `format_compliant` flag is false because the requested final line uses the plain uppercase marker and at least eight decimal places. This distinction also applies to `first_format` and `final_format` in the summary. The [regression tests](test_v3.py) exercise marker precedence, invalid distributions and scoring through the runner.

### Repair metrics and export mapping

Mapped Xingyu's published Sonnet, Terra and DeepSeek 72-question results and GLM 12-question pilot into [poker's aggregation function](report.py). Counts, denominators and overhead agreed independently in all eight settings. This tests reporting with her published grades and token totals. It does not apply poker scoring to Liar's Dice.

| Pooled cross-check only | Xingyu's published trials and poker aggregation |
| --- | ---: |
| First correct | 342 / 456 |
| Final correct | 365 / 456 |
| First valid execution | 412 / 456 |
| Recovered among repaired trials | 23 / 44 |
| Feedback token overhead | 157,964 across 66 feedback calls |

For the team merge, select completed `team.jsonl` rows in the intended split. Use `task`, `dataset`, `protocol`, `prompt_variant`, `model` and `thinking` as group fields. Pair `problem` and zero-based `sample` across `mode=direct` and `mode=repair`. The model alias already carries the `-think` suffix when applicable.

| Xingyu's analysis field | Poker team row |
| --- | --- |
| `first`, `correct` | `first.tvd_pass`, `grade.tvd_pass` |
| `first_valid` | `first.valid` for WebPPL. A valid wrong answer counts here. |
| `repairs`, `repaired`, `recovered` | For completed WebPPL rows use `n_attempts - 1`, whether positive, and whether positive with `grade.tvd_pass`. |
| `repair_tokens` | Sum `attempts[].tokens` where `feedback` is true. Preserve unknowns. Direct repair fields are N/A. |

Use `summary.jsonl` with `breakdown=all` for overall results. For partial runs, its token totals cover evaluated trials only. Use the journals and spending ledger for all calls. Check returned models, duplicate provider response IDs when present and missing usage before publication. The checkpoint logic enforces unique request/attempt pairs. Xingyu also checks provider response IDs in her analysis.

## Pilot handoff

The following notes describe the historical baseline handoff before collection. For the completed experiments use the [integration guide](results/INTEGRATION.md).

- The original v3 plan in the ignored `poker/runs/full-v3` directory began with only `protocol.json` and `requests.jsonl`. Its manifest SHA-256 was `8b8dc30fba2dd3ab99c32fb7e2e0e912012e2f6dde66c60da9379bb0b637842a`. The runner checks the plan before collection. Never mix the two earlier pilot archives into this run.
- After the Markdown fix, all 36 tests passed on Windows and Ubuntu WSL. All 29 archived Direct predictions and both sets of historical v1/v2 scores were unchanged. The 768-row manifest still matched its original hash and the P01 dry run selected 48 trials. No prompts or numerical criteria changed.
- Earlier Docker verification remains applicable. All 48 reference distributions matched within 2.23 × 10⁻¹⁶ and the real 60-second cutoff worked. The temporary synthetic P01 check used 52 mocked replies for 48 trials, including four forced repairs, two resumes and 48 counterfactual replays. These are software checks only.
- From the checkout root, the safe preview is `wsl.exe -d Ubuntu -- python3 -m poker.run poker/runs/full-v3 --model all --position P01`. Ubuntu WSL has Docker Engine and `poker-webppl:0.9.15-v2`. The live runner does a Docker preflight. Keep keys and raw replies private.
- Only after explicit paid authorization, use the [P01 collection instructions](README.md#planning-and-collection). Keep `--position P01`, `--max-calls 96` and `--per-provider 24`. These limits include retries and restart on each invocation. Check the remaining approved allowance before resuming. No currency ceiling is implied. The runner defaults to conservative peak DeepSeek pricing. Compare against actual provider billing for the run window.
- Report coverage for all eight settings, three Direct and three WebPPL trials each. Review formatting, truncations, repairs, model IDs, reasoning usage, throughput, tokens and charges. Stop after P01 for review. The 720 P02–P16 trials need separate authorization.
