# Experiment history and audit trail

[Experimental design](EXPERIMENTS.md) · [V2 comparison](results/cross_model/README.md)

## November 7, 2026 · Prototype

The [earlier Haiku prototype](PROTOTYPE.md) ran 16 WebPPL programs. All executed and 15 met the numerical tolerance. Its P02 failure and manual diagnosis belong to that run. The December comparisons use their own responses and do not count the November run.

## December 16, 2026 · V1 paired pilot

[Cases](data/cases.jsonl) · [Direct records](results/haiku/v1/direct.jsonl) · [WebPPL records](results/haiku/v1/webppl.jsonl) · [Summary](results/haiku/v1/comparison.json)

Haiku 4.5 answered eight positions under both random and truth-dependent bidding. Both methods used the same settings described in the [V2 design](EXPERIMENTS.md). V1 had no private-hand condition.

| Metric | Direct | WebPPL |
|---|---:|---:|
| Valid responses | 16/16 | 16/16 |
| Random policy passes | 0/8 | 8/8 |
| Truth-dependent policy passes | 0/8 | 8/8 |
| Correct actions | 5/16 | 16/16 |
| Mean total variation distance | 0.343635 | 8.52 × 10⁻¹⁷ |
| Mean regret | 0.871072 | 0 |
| Input tokens | 3,760 | 5,952 |
| Output tokens | 264 | 6,733 |

The initial run `full_20261216T125152.070797Z` retained 11 Direct answers and one WebPPL answer. Throttling prevented 20 responses. The final run `full_resume_20261216T130722.303600Z` kept all 12 original responses, including incorrect answers, and recovered only the missing five Direct and 15 WebPPL responses. Each recovery request succeeded on its first attempt. Local records preserve request attempts and links to previous records. Totals count the adopted responses and exclude smoke tests. Run `make audit` with the original local logs to verify this history.

### V1 case review

The second column gives the number of additional matches needed among the hidden dice. WebPPL agreed with the oracle for every case. Actions are listed in policy order, random first.

| Position | Needed / hidden | Random oracle | Direct | Truth-dependent oracle | Direct | Optimal actions |
|---|---:|---:|---:|---:|---:|---|
| P01 | 2 / 3 | 0.074074 | 0.5 | 0.210526 | 0.7857 | Challenge → Challenge |
| P02 | 1 / 3 | 0.421296 | 0.5 | 0.708171 | 0.7692 | Challenge → Accept |
| P03 | 1 / 2 | 0.305556 | 0.5 | 0.594595 | 0.7692 | Challenge → Accept |
| P04 | 2 / 4 | 0.131944 | 0.5 | 0.336283 | 0.7857 | Challenge → Challenge |
| P05 | 1 / 3 | 0.421296 | 0.5 | 0.708171 | 0.7692 | Challenge → Accept |
| P06 | 2 / 2 | 0.027778 | 0.5 | 0.086957 | 0.7692 | Challenge → Challenge |
| P07 | 0 / 2 | 1 | 0.5 | 1 | 0.9091 | Accept → Accept |
| P08 | 5 / 2 | 0 | 0.5 | 0 | 0.7857 | Challenge → Challenge |

P02 and P05 share a probability structure despite different faces. P07 is certain and P08 impossible under either policy. Direct missed all four boundary probabilities and implied acceptance on every task. P06 needs two matching hidden dice, giving a prior of 1/36 and a truth-dependent posterior of 2/23. The Direct prediction of 0.7692 coincides with applying the likelihoods to a prior of 0.5. Four responses match that pattern, but the answers alone cannot establish the model’s reasoning.

At tolerances of 0.000001, 0.01, 0.05 and 0.10, Direct passed 0, 0, 0 and 5 cases. Breaking ties in favor of challenge would raise Direct decision accuracy from 5/16 to 11/16. The official rule still accepts ties. WebPPL captured all three decision reversals. Direct captured none.

The prompt explicitly says that the bid was observed. The phrase “Do not treat the claim itself as true evidence” could still be misread. A follow-up could clarify that the observer heard the bid but did not see the outcome. Other proposed controls would add a Bayesian calculation hint or permit a written calculation before the Direct answer, varying one instruction at a time. These experiments have not been run.

## December 16–17, 2026 · V2

The following directories are local to the original machine under `runs/`. The linked exports omit raw generations and account details. Each row represents 48 Direct and 48 WebPPL responses.

| Date | Model and case results | Run directory | Direct input / output tokens | WebPPL input / output tokens |
|---|---|---|---:|---:|
| Dec 16 | [Haiku 4.5](results/haiku/v2/results.md) | `v2_full_20261216T134011.079383Z` | 11,808 / 809 | 18,384 / 20,310 |
| Dec 17 | [Sonnet 4.6](results/sonnet/v2/results.md) | `v2_sonnet_20261217T181756367711Z` | 11,808 / 21,633 | 18,384 / 20,402 |
| Dec 17 | [DeepSeek V3.2](results/deepseek/v2/results.md) | `v2_full_20261217T184451.360355Z` | 10,512 / 516 | 15,984 / 12,316 |

- **Haiku.** Direct produced valid JSON on all cases. WebPPL passed 16, 16 and 14 cases by group. Hard 02 sampled an extra hand. Hard 10 timed out after 30 seconds. Mean model request times were 0.65 seconds for Direct and 2.02 seconds for WebPPL, excluding local execution and pacing.
- **Sonnet.** We retained both Hard 02 trial responses after verifying the scenario, prompt and settings, then collected 94 more responses. All 48 Direct answers failed the original format check. Unified extraction recovered 8, 5 and 3 numerical passes by group. The largest absolute error was 0.000258. All 48 generated programs passed.
- **DeepSeek.** The separate Easy 01 smoke test was excluded. WebPPL passed 10, 14 and 7 cases by group. Easy 02 and Medium 02 failed at runtime. Of nine private-hand errors, seven returned the prior unchanged. All 16 random-policy Direct answers were 0.5.

See the [cross-model report](results/cross_model/README.md) for the error categories, matched comparisons and sensitivity checks. The [strict Sonnet summary](results/sonnet/v2/comparison.json) preserves format failures. Its zero scored Direct predictions explain why the original summary cannot estimate paired probability error.
