# Liar’s Dice · Sonnet 5.5 evaluation

[Results tables](metrics.md) · [All 288 predictions](cases.csv) · [Group summary](totals.csv) · [Common cases](matched.csv) · [Breakdowns](breakdown.csv) · [Failure audit](failures.csv) · [Behavioral checks](probes.csv)

## Scope

The 72 questions comprise Final 24, the extension pilot of 12 and the remaining 36. One Anthropic API response was recorded per question and condition. The comparison covers Direct and Original WebPPL, each with thinking Off and On. The pilot and the rest of the extension are disjoint. Enhanced WebPPL, other models and the Python generation control are outside this dataset. Python supplies exact reference probabilities here.

The 72 questions share 34 position IDs. Results are descriptive. Repeated variants within a position should stay together in any resampling. The extension deliberately emphasizes evidence-sensitive cases. Off uses between_tools at medium effort with a 16,000-token output limit. On uses adaptive thinking with a 64,000-token output limit.

## Reading the results

Direct On minimized mean probability error. WebPPL Off used the fewest tokens. Both made 71 correct decisions out of 72, but the cost of their one mistaken decision differed. On Q45, Direct On accepted at 0.7026 when the reference was about 0.1497. On Q6, WebPPL Off challenged at 0.3721 when the reference was about 0.6319. The respective losses were approximately 1.4014 and 0.5275 payoff units. A correct decision can coexist with a large probability error.

The two missing Direct Off answers (Q64 and Q65) carry the API stop reason `refusal`. Counting them as failed decisions and failed probability answers preserves the denominator of 72. TVD and regret require a prediction. The matched analysis uses the same 70 questions in every group. Costs include both incomplete responses.

## Definitions

| Measure | Computation |
|---|---|
| Execution success | A WebPPL process returned a distribution within 60 seconds. Direct has no program. The valid-answer rate separately checks for a usable probability. |
| Probability accuracy | The answer is within max(0.0005, 0.02 × reference). The supplementary strict score uses 1e-6. |
| TVD | The target and prediction define Bernoulli distributions. Half the sum of the two absolute mass differences equals the absolute probability error. Use unrounded values. Lower is better. |
| Decision accuracy | Accept at a predicted probability of at least 0.5, otherwise challenge. Compare with the action from the exact reference under the same tie rule. |
| Regret | At reference probability p, accepting pays 2p − 1 in expectation and challenging pays 1 − 2p. Regret equals the larger expected payoff minus the payoff of the chosen action. Range 0 to 2. Lower is better. |
| Tokens | Input plus output, counting thinking once within output. Include all attempts. This measures usage, with no conversion to dollars. |
| Latency | API time is the original recorded client-call duration including CLI and network overhead. WebPPL time is the original local subprocess duration. Their sum estimates serial time per question. It excludes queue delays, offline audits and report generation. The median and linearly interpolated 95th percentile use these per-question sums. |

The 144 programs all executed on the first attempt. First and final accuracy are identical. The offline repair audit found no case eligible for format or execution repair. A failed probability result remains scored even if a later diagnostic edit corrects it.

## Semantic correctness and failure analysis

The proposal leaves the semantic rubric open. The offline measure here is a behavioral proxy for whether a generated program reproduces the reference posterior across related inputs. It is distinct from the benchmark tolerance. For every original program, the predicted probability must agree within 1e-8 on the fair-dice case and two counterfactuals. The counterfactuals replace only the hidden-die distribution, using face weights (1, 2, 3, 4, 5, 7) and (7, 4, 1, 5, 2, 3), each normalized by 22. Each die remains independent. The same transformation is applied to the reference implementation and the archived candidate. Two T4 programs directly draw the match indicator, so its Bernoulli probability is updated instead. The counterfactuals are local diagnostics on instrumented code. The model never received the altered problems.

The benchmark's fair-dice oracle uses exact Python arithmetic. The two perturbation checks use the project's WebPPL references. Agreement on three distributions cannot guarantee equivalence of every latent variable or intermediate step. Direct provides a number without an executable generative model. Its semantic score is left blank. Manual assessment of the full reasoning process would require a separate rubric.

All 13 WebPPL probability misses were reviewed. Eleven programs used the observer’s count to set the bidder’s emission probability (five Off and six On). One On program generated two hidden dice instead of four on Q21. One On program used a JavaScript array callback to check distinct faces on Q25. Replacing only the relevant logic in temporary copies recovered the exact reference within 1e-8 on all 13 cases. The first 12 are classified as modeling errors and Q25 as a WebPPL implementation error. Diagnostic values are separate from scored predictions. Direct misses are labeled numeric misses or missing answers without inferring a cause from the number alone.

## Reproduction

From the liars-dice directory, use `make sonnet55-metrics` with the original local run archives and WebPPL installed. The first step executes archived code and reference programs locally and caches diagnostic outputs by source hash. Run only with trusted archives. The second step cross-checks IDs, prompts, usage, scores and game metrics, then writes CSV tables and the Markdown report here. No provider requests are made. The raw archives remain in the ignored runs directory. The CSV files contain no credentials or raw model messages.

In the CSV files, rates are fractions, per-record flags are 0 or 1, missing or inapplicable values are blank, and time columns ending in `_s` are seconds. The `common` flag identifies the shared 70 cases. The `first`, `correct`, `decision_correct` and `strict_pass` columns in aggregate tables are counts.
