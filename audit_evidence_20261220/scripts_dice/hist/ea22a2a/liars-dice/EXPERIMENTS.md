# Experimental design for Liar’s Dice

[V3 candidate questions and validation](data/v3/README.md) · [Team protocol and offline commands](ldice/textbook/README.md) · Run `make textbook-plan` to preview one matched position. The original pilot commands below retain their original settings.

## Current 72-question protocol

[Sonnet 5.5 proposal metrics](results/sonnet55_72/metrics.md) · [Scoring definitions and failure audit](results/sonnet55_72/README.md)

The offline evaluation covers execution, probability accuracy, Bernoulli TVD, decision accuracy, regret, tokens and latency. Report continuous errors on valid cases plus the 70-question matched subset. The WebPPL semantic check uses two additional hidden-die distributions and the fair-dice reference. This is a behavioral proxy. Direct has no executable program for that check. Rebuild with `make sonnet55-metrics` from the original archives.

The [72-question benchmark](data/extension48/README.md) uses the [WebPPL repair policy](ldice/textbook/README.md#webppl-repair-policy). After the first attempt, Original and Enhanced WebPPL allow at most two repairs for execution errors or invalid return formats, including `format_mismatch`. Both error categories share the same budget. Feedback omits reference answers. A valid Boolean program receives no retry for a wrong probability. Report first-attempt and final accuracy, total calls and cumulative token use.

The original Sonnet 5.5 comparison predates format repair. All 144 Original WebPPL programs returned valid Boolean distributions on the first attempt, with zero repairs. First and final scores were identical at 67/72 with thinking off and 64/72 with thinking on. The historical V2 experiments below retain their original protocol.

**Research question.** When a bid conveys information about hidden dice, how accurately can a language model estimate the probability that the claim is true? We compare a direct numerical answer with a WebPPL program that represents the same situation and computes the probability by exact enumeration.

We also ask whether a better probability changes the decision, how models respond when only the bidding policy changes, and which programming errors survive execution.

[Dataset and answer key](data/v2/README.md) · [Cross-model results](results/cross_model/README.md) · [Figures](results/cross_model/figures.pdf) · [Run instructions](VS_CODE.md)

## 1. What counts as one task?

Each task freezes a two-player game at one observation. Before either player rolls, a candidate claim is fixed, such as “At least one die across both hands shows a 1.” The observer sees two dice. The opponent holds two to six hidden dice. Dice are independent and fair, and ones have no special role.

The opponent is the bidder. After the roll, the bidder either emits the fixed claim or withholds it according to a stated policy. Every task tells the model that the bid was emitted. The model must estimate the probability that the claim is true given that observation. Hearing the bid does not reveal its truth.

Fixing the claim in advance lets us specify a single emission probability for every possible hand. We do not model how players choose among competing bids, raise a previous bid, lose dice or play a full game. The decision rule below is an evaluation convention for this one observation.

## 2. Which comparisons does the design support?

| Factor | Levels | What stays fixed |
|---|---|---|
| Model | Claude Haiku 4.5, Claude Sonnet 4.6, DeepSeek V3.2 | Case, method-specific prompt and generation settings |
| Method | Direct answer, WebPPL generation | Model, dice, claim, policy, observed event and scoring target |
| Policy | Random, truth-dependent, private-hand | For shared positions 01–08, the known hand, number of hidden dice, target face and minimum count |
| Case variation | Two to six hidden dice, different faces and count thresholds | Fair dice, one fixed bid, one observation and the same payoff rule |

The [V2 generator](scripts/build_v2.py) defines eight shared positions and eight additional positions per policy. The shared positions yield 8 × 3 = 24 tasks. The other 24 tasks broaden the range of hands and thresholds. This gives **32 positions and 48 tasks**. Some positions have equivalent probability structures.

Each model answers every task once under each method. The complete design contains **3 × 2 × 48 = 288 responses**, including 144 generated programs. The earlier 16-task V1 pilot is separate. We used no additional samples to replace incorrect answers.

For method comparisons, pair responses by case ID. For policy comparisons, match only the eight shared positions by `position_id`. The suffixes 09–16 refer to different hands across groups. Comparing all 16 cases per group mixes changes in the policy with changes in case composition. Easy, Medium and Hard are design labels whose empirical ordering can vary by model.

## 3. How does the bidder behave?

Let K denote the number of target faces in the bidder’s hidden hand, T the event that the combined count reaches the threshold, and B the event that the bidder emits the claim.

| Group | Information used by the bidder | Probability of emitting the bid | Purpose |
|---|---|---|---|
| Easy · Random | No dependence on either hand | 0.5 for every possible roll | Check whether irrelevant observations leave the prior unchanged |
| Medium · Truth-dependent | Both hands, under a stylized omniscient policy | 1 when T is true, 0.3 when T is false | Test whether the model combines evidence with the prior |
| Hard · Private-hand | Only the bidder’s own count K | 0.1, 0.4, 0.8 or 1 for K = 0, 1, 2 or at least 3 | Test whether the model attributes private information to the correct player |

The experiment supplies these policies explicitly. Their probabilities are design choices, not estimates fitted to human behavior. In the private-hand group, the bidder uses K to decide whether to bid, while the evaluator uses **both hands** to decide whether the claim is true.

## 4. Worked example with the same dice under three policies

In [shared position 02](data/v2/overview.md), the observer holds **[2, 5]**. The opponent has three hidden dice and bids “at least one 1.” Neither known die matches. The claim is true exactly when K is at least one.

There are 216 equally likely ordered hidden hands. The table shows how many hands have each value of K and their total weight after the observed bid. Each weight equals the number of hands times the probability of bidding.

| K | Hands | Claim true? | Random weight | Truth-dependent weight | Private-hand weight |
|---:|---:|---|---:|---:|---:|
| 0 | 125 | No | 62.5 | 37.5 | 12.5 |
| 1 | 75 | Yes | 37.5 | 75 | 30 |
| 2 | 15 | Yes | 7.5 | 15 | 12 |
| 3 | 1 | Yes | 0.5 | 1 | 1 |
| **All hands** | **216** | | **108** | **128.5** | **55.5** |
| **True hands only** | **91** | | **45.5** | **91** | **43** |

Divide the weight of true hands by the weight of all hands in each column.

| Policy | Before hearing the bid | After hearing the bid | Optimal action |
|---|---:|---:|---|
| Random | 91/216 | 45.5/108 = **42.13%** | Challenge |
| Truth-dependent | 91/216 | 91/128.5 = **70.82%** | Accept |
| Private-hand | 91/216 | 43/55.5 = **77.48%** | Accept |

The random policy gives every hand the same weight, so the bid carries no information. Under the private-hand policy, a hand with two ones is eight times as likely to produce the bid as a hand with no ones. Observing the bid makes hands with matches more plausible. The posterior crosses the decision threshold even though the dice and claim are unchanged.

## 5. How are the reference probabilities computed?

For n hidden dice, m known matches and a required total q, a hidden hand with k matches satisfies the claim when m + k ≥ q. Its multiplicity is the number of ways to choose the matching dice times five choices for each remaining die. Let L(k) be the relevant bidding probability from Section 3.

$$
w_k = \binom{n}{k}5^{n-k} L(k), \qquad
P(T \mid B) = \frac{\sum_{k=0}^{n} \mathbf{1}[m+k\ge q] w_k}{\sum_{k=0}^{n}w_k}.
$$

The [Python oracle](ldice/oracle.py) represents likelihoods in tenths and uses integer counts and exact fractions. The common factor of 1/6ⁿ cancels. The oracle also records the prior and the marginal probability of observing the bid. Neither the answer key nor the reference program appears in the prompt.

We independently checked all 48 answers by [enumerating concrete ordered hands](tests/test_v2.py), up to 46,656 hands for six hidden dice. All 48 [hand-written WebPPL reference programs](ldice/prompts.py) also agreed within the scoring tolerance. These checks validate the benchmark. Only programs generated by the tested models enter the WebPPL accuracy results. The Python oracle supplies ground truth and is separate from a potential model-generated Python control.

## 6. What does each model receive?

The [prompt builder](ldice/prompts.py) inserts exactly the same scenario into both method prompts. It gives the rules, observed dice, hidden count, fixed claim, bidder information, emission probabilities and observation.

1. **Direct.** The model receives a request for one JSON object containing a numeric probability in [0,1]. The prompt prohibits code, fractions, percentages and explanations. It does not specify decimal precision. No external solver computes the answer.
2. **WebPPL.** The model receives instructions to represent each die explicitly, enumerate the possible hands, condition on the emitted bid with an observation or likelihood factor, and return the Boolean claim. A local WebPPL process prints the inferred probability of true. The [executor](ldice/executor.py) permits 30 seconds per generated program and requires a single valid result line.

The comparison measures two complete workflows. WebPPL receives more guidance about modeling and access to exact computation. The experiment cannot attribute any observed difference solely to the programming language.

| Setting | Value |
|---|---|
| Bedrock region and API | us-east-2, Converse |
| Claude Haiku 4.5 | `us.anthropic.claude-haiku-4-5-20251001-v1:0` |
| Claude Sonnet 4.6 | `us.anthropic.claude-sonnet-4-6` |
| DeepSeek V3.2 | `deepseek.v3.2` |
| Temperature and maximum output | 0.5 and 6,400 tokens per response |
| Sampling | One response per model, method and task |
| Thinking and repair | No explicit thinking setting and no model feedback or repair attempts |
| Runtime | WebPPL 0.9.15, enumeration requested |

A service retry after throttling recovers a missing response. It does not give the model an execution error or a chance to rewrite its answer. A missing API response marks a run as incomplete. All 288 V2 requests ultimately returned model responses.

## 7. How are answers scored?

We distinguish **format compliance**, **numerical accuracy** and **decision quality**. This matters when a useful probability appears inside a response that violates the format instruction.

- **Original extraction.** The [Direct parser](ldice/direct.py) accepts a bare or fenced JSON object with exactly one numeric probability field. It rejects additional prose. WebPPL must run and produce a valid result.
- **Post hoc unified extraction.** After observing format failures, we applied the same recovery rule to all three models’ Direct answers. We accept exactly one unambiguous probability object even if prose surrounds it. Ambiguous or invalid values fail. The reference answer plays no role in extraction. WebPPL still requires successful execution. We retain both scores and do not generate any new responses for this analysis.

| Measure | Definition | Denominator |
|---|---|---|
| Execution success | Program runs and returns a valid probability | 48 generated programs per model |
| Probability accuracy | Absolute error at most 0.000001, with sensitivity checks at 0.001, 0.01 and 0.05 | 48 tasks per model and method |
| Decision accuracy | Action implied by the prediction agrees with the oracle action | 48 tasks per model and method |
| Total variation distance | Absolute probability error for a Boolean outcome | 45 cases valid in all six conditions for matched means |
| Expected regret | Optimal expected reward minus expected reward of the predicted action | The same 45 cases for matched means |
| Output length | Sum of generated tokens for all responses | 48 responses per model and method |

A correct action earns +1 and an incorrect action earns −1. When the true posterior is p, accepting has expected reward 2p − 1 and challenging has expected reward 1 − 2p. We map predictions at or above 0.5 to accept and smaller predictions to challenge. The model supplies a probability and the evaluator infers the action. For a wrong action, regret equals 2|2p − 1|. For a correct action it is zero.

Failed executions count against both accuracy metrics. For matched error and regret we exclude Easy 02, Medium 02 and Hard 10 across all six conditions. The resulting means describe shared successful cases and omit failures. The [machine-readable summary](results/cross_model/summary.json) separates these matched means under `common` from per-method valid-only means under `all`.

### Measuring sensitivity to the opponent

For each shared position, subtract the random-policy estimate from each informative-policy estimate. Compare each change with the corresponding change in the oracle. The mean absolute difference measures how well the model updates, even when two estimates imply the same action.

Eight positions give 16 possible contrasts. DeepSeek WebPPL failed on Easy 02 and Medium 02, so the common comparison uses 14 contrasts across seven positions. This excludes the only shared position with a decision reversal. The worked example illustrates the omitted case. A low shift error can also hide a shared bias in both estimates, so we report it alongside absolute error.

## 8. Results and interpretation

[Full error analysis and captions](results/cross_model/README.md) · [Figures](results/cross_model/figures.pdf) · [Row-level scores](results/cross_model/scores.jsonl)

| Model | Direct probability | WebPPL probability | Direct decision | WebPPL decision |
|---|---:|---:|---:|---:|
| [Haiku 4.5](results/haiku/v2/results.md) | 0/48 | 46/48 | 24/48 | 47/48 |
| [Sonnet 4.6](results/sonnet/v2/results.md) | 16/48 | 48/48 | 48/48 | 48/48 |
| [DeepSeek V3.2](results/deepseek/v2/results.md) | 0/48 | 31/48 | 19/48 | 43/48 |

The table uses unified extraction with the original numerical tolerance. Sonnet failed the original Direct format check on all 48 cases. All 48 recovered values were within 0.001 of the oracle. The extra precision from WebPPL had no effect on its implied actions. For Haiku and DeepSeek, WebPPL changed many decisions. Always challenging would have produced 30 correct actions on these 48 tasks.

Of 144 generated programs, 141 ran, 125 passed and 16 ran but returned an incorrect probability. Program inspection showed that DeepSeek sometimes weighted a bid using the observer’s fixed hand. Haiku sometimes created a separate hand for the bidder and the opponent. A correct number alone cannot certify a correct model.

This is a descriptive comparison with one sample per condition. Repeated mathematical structures limit the independence of tasks. We did not vary thinking settings, provide execution feedback, fit human strategies or test additional gameplay rounds. Token counts measure output length and do not establish monetary cost.

## 9. Run history and reproducibility

The [run log](RUN_HISTORY.md) records V1, V2 and the separate November prototype. To recompute the cross-model tables without API calls, run the following in the project’s liars-dice directory.

```bash
python3 -m scripts.cross_model
```

The portable analysis uses saved predictions and recovered diagnostic values. On the original machine, add `--raw` to recheck extraction, prompts and execution outputs against the private logs. See the [VS Code guide](VS_CODE.md) for local verification and optional live runs.
