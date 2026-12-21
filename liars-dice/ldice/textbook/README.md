# Liar’s Dice evaluation protocol

[Dataset](../../dataset/README.md) · [Offline commands](../../VS_CODE.md) · [Repair metrics](../../REPAIR_METRICS.md)

## Shared protocol

The prompts, parsing, feedback and grading are adapted from [Yibo's textbook implementation](https://github.com/JamesSu3217/Machine-Programming-Final-Project/tree/ad6db0cad20890794772633adef00b3856d765f1/task1-textbook). The [settings](models.json) preserve the selected model IDs, thinking options, default sampling without an explicit temperature, and output caps of 16,000 tokens with thinking off and 64,000 with thinking on.

The published runs used Anthropic, OpenAI, DeepSeek and BigModel. The model settings include alternative Bedrock profiles. The offline CLI only prepares prompts and simulates grading. The internal split names refer to question ranges 01–24 and 25–72 in the same dataset.

Both methods see the same dice, claim, observation and policy. Direct allows reasoning without code and ends in `FINAL ANSWER: <number>`. WebPPL defines a Boolean model. The grader runs exact enumeration in WebPPL 0.9.15 with a 60-second limit. It reads the unrounded probability of true from that distribution. Only run trusted code locally. The WebPPL subprocess provides no security isolation.

Use `grade.status` for Direct and `key.status` for WebPPL probability accuracy. A valid probability passes when its absolute error is at most `max(0.0005, 0.02 * abs(target))`. Invalid probabilities and missing predictions fail. WebPPL also has a separate distribution check in `grade` using TV distance below 0.001. The adapter requires Boolean support. It rejects out-of-range Direct values even near 0 or 1.

## WebPPL repair policy

Original WebPPL uses one limit of three attempts per case. The first generation can be followed by at most two repairs in total, even when the error changes between attempts. Direct receives no program feedback.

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
