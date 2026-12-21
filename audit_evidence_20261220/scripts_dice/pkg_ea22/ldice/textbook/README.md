# Liar’s Dice with the textbook protocol

[Sonnet 5.5 proposal metrics](../../results/sonnet55_72/metrics.md) · [Scoring definitions and failure audit](../../results/sonnet55_72/README.md)

Run these commands from the `liars-dice` directory after the [local setup](../../VS_CODE.md). They run offline and replace only their own generated files under `runs/textbook/`.

| Command | Output |
|---|---|
| `make textbook-plan` | `plan.jsonl` with the three policies for position shared_02, four models, two thinking settings and two methods. This gives 48 tasks. |
| `make textbook-mock` | `mock.jsonl` with six test records. The mock supplies the exact Direct answer and deliberately omits the first program before supplying the reference code. |
| `make textbook-rescore` | `historical.jsonl` with both scores for the 288 saved predictions and grouped totals in the terminal. |
| `.venv/bin/python -m ldice.textbook plan` | A full V2 plan with 768 tasks. Use `--samples 2` or `--samples-by-tier hard=3` to preview extra repetitions. |

One sample per case is the budget default. Every task allows up to three attempts including timeouts. Task counts exclude retries. The mock tests the experiment machinery and gives no evidence about model performance.

## Shared protocol

The prompts, parsing, feedback and grading are adapted from [Yibo's textbook implementation](https://github.com/JamesSu3217/Machine-Programming-Final-Project/tree/ad6db0cad20890794772633adef00b3856d765f1/task1-textbook). The [settings](models.json) preserve the selected model IDs, thinking options, default sampling without an explicit temperature, and output caps of 16,000 tokens with thinking off and 64,000 with thinking on. Request timeouts are 600 and 1,800 seconds respectively.

GPT and Claude have US Bedrock profiles selected in us-east-2. The catalog listed both profiles. Account permissions and support for each thinking setting still need a live check. The `textbook_extra_body` values describe the original provider requests. A Bedrock adapter must translate and verify those settings before a live run. DeepSeek and GLM retain the textbook endpoint settings. Record the resolved model version for mutable aliases such as deepseek-flash. The offline CLI has no live provider and never falls back to another model. The original pilot runner uses its own settings.

Both methods see the same dice, claim, observation and policy. Direct allows reasoning without code and ends in `FINAL ANSWER: <number>`. WebPPL defines a Boolean model. The grader runs exact enumeration in WebPPL 0.9.15 with a 60-second limit. It reads the unrounded probability of true from that distribution. Only run trusted code locally. The WebPPL subprocess provides no security isolation.

Use `grade.status` for Direct and `key.status` for WebPPL probability accuracy. A valid probability passes when its absolute error is at most `max(0.0005, 0.02 * abs(target))`. Invalid probabilities and missing predictions fail. WebPPL also has a separate distribution check in `grade` using TV distance below 0.001. The adapter requires Boolean support. It rejects out-of-range Direct values even near 0 or 1.

## WebPPL repair policy

Original and Enhanced WebPPL share one limit of three attempts per case. The first generation can be followed by at most two repairs in total, even when the error changes between attempts. Direct receives no program feedback.

| Grader status | Action |
|---|---|
| `no_code`, `no_model`, `syntax_error`, `runtime_error`, `timeout` | Request a complete corrected program if attempts remain. The execution limit is 60 seconds. |
| `format_mismatch` | Request a Boolean return on every execution path. Numbers, strings and mixed Boolean/non-Boolean distributions fail this check. |
| `pass`, `wrong_distribution` | Stop and score the probability. An incorrect Boolean prediction, including a constant opposite to a deterministic target, receives no repair. |

The runner supplies the previous response and a diagnostic. Format feedback gives the required type without the reference probability, grading distance or answer key. Code extraction tolerates extra prose when it can recover a program. If the last response still fails the format or execution check, the final probability is missing and the case fails. A provider timeout surfaced as `TimeoutError` repeats the conversation unchanged within the attempt cap. A CLI failure can interrupt the run and require resuming from cache.

### Recorded outcomes

- `attempts[0]` holds the first response and grade. `attempts[-1]` holds the last. Each attempt records the input, raw response, extracted code, usage, timing, stop reason, program grade and probability grade when available.
- Report `first_attempt_correct` and `final_correct` separately over the same questions. Use `key` for the final WebPPL probability score. A successful repair preserves the original failure.
- `n_attempts` and `n_calls` count attempts. `max_retries` is two. Sum usage across all attempts, including failed attempts. Thinking tokens are already included in output.
- The game metrics include strict accuracy at 1e-6, absolute error, action accuracy and regret. Missing values count as failures for accuracy. Report valid counts for continuous errors.

Pair methods by problem, model setting and zero-based sample. Only shared_01 through shared_08 support three-way policy comparisons. Across V2, difficulty labels vary with policy. Treat policy and difficulty as confounded. Extra samples for hard cases would also give the private-hand policy more weight in a pooled average. Average within each case first.

## Historical sensitivity check

These figures use [saved V2 predictions](../../results/cross_model/README.md) with the existing unified extraction. Only the numerical tolerance changed. Each cell counts passes out of 48.

| Pilot model | Direct strict | Direct textbook | WebPPL strict | WebPPL textbook |
|---|---:|---:|---:|---:|
| Haiku 4.5 | 0 | 2 | 46 | 46 |
| Sonnet 4.6 | 16 | 48 | 48 | 48 |
| DeepSeek V3.2 | 0 | 0 | 31 | 32 |

Sonnet 4.6 reached the ceiling under the textbook criterion in both methods. Keep absolute errors and strict scores visible. These historical responses used different prompts and settings and had no repair rounds. Keep them separate from future four-model results.
