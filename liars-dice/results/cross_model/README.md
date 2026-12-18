# Liar’s Dice V2 | Cross-model evaluation

[Four figures (PDF)](figures.pdf) · [Aggregate metrics](summary.json) · [288 scored responses](scores.jsonl)

## Methods

We compared direct probability estimates with model-generated WebPPL on 48 single-bid tasks. Each model produced one response per task and method (288 responses). The three policies were random bidding, bidding conditional on the truth of the claim, and bidding conditional on the bidder’s private dice. Each policy had 16 cases. Only positions 01–08 were matched across all three policies. We used the same prompts within each method, temperature 0.5, an output limit of 6,400 tokens, and no explicit thinking or feedback repair. A Python oracle supplied exact reference probabilities.

We retained the original format check and conducted a separate post hoc analysis of numerical content. For every Direct response, the latter accepted a single unambiguous JSON object containing only a finite numeric probability in [0,1], even if surrounded by explanatory text. Multiple candidate objects were rejected. We never selected an answer based on proximity to the reference. WebPPL required successful execution and one valid machine-readable output. We used the same probability and decision rules for both methods. The original Direct parser accepted bare or fenced JSON without extra explanation.

A probability passed if its absolute error was at most 0.000001. The implied action was accept at or above 0.5 and challenge otherwise, with symmetric rewards of +1 and −1. A missing result counted as a failure for both accuracy metrics. For Bernoulli outcomes, total variation distance equals absolute probability error. To compare mean absolute error (MAE) and expected regret on identical tasks, we used the 45 cases with valid predictions in all six conditions. This excludes Easy 02, Medium 02 and Hard 10, so the means omit execution failures. In summary.json, “common” contains these matched means and “all” averages errors over each method’s own valid outputs.

## Results

| Model | Method | Original passes /48 | Unified passes /48 | Correct actions /48 | Matched MAE | Matched regret |
|---|---|---:|---:|---:|---:|---:|
| Haiku 4.5 | Direct | 0 | 0 | 24 | 0.345698 | 0.699554 |
| Haiku 4.5 | WebPPL | 46 | 46 | 47 | 0.000601 | 0 |
| Sonnet 4.6 | Direct | 0 | 16 | 48 | 0.000026 | 0 |
| Sonnet 4.6 | WebPPL | 48 | 48 | 48 | <0.000001 | 0 |
| DeepSeek V3.2 | Direct | 0 | 0 | 19 | 0.401588 | 0.921925 |
| DeepSeek V3.2 | WebPPL | 31 | 31 | 43 | 0.069363 | 0.068800 |

WebPPL increased correct decisions from 24 to 47 for Haiku and from 19 to 43 for DeepSeek. Sonnet made all 48 decisions correctly with either method after unified extraction. A policy of always challenging would make 30 correct decisions. In the random-bid group, both Haiku and DeepSeek returned 0.5 for all 16 Direct tasks. The tie rule therefore assigned them the same action on every case, yielding 5/16 correct decisions each.

Sonnet’s original Direct failures were all format violations. Extracting the single probability from each answer recovered all 48 values. Only 16 met the original tolerance, but all 48 were within 0.001 of the oracle, with a maximum absolute error of 0.000258. At that same relaxed tolerance Haiku and DeepSeek both scored 0/48 on Direct. Thus, the numerical advantage of WebPPL for Sonnet depended on the required precision. It did not yield additional correct decisions.

## Error analysis

Of 144 WebPPL programs, 141 ran successfully. Of those, 125 passed and 16 produced a wrong probability. The remaining three programs failed to execute. A pass only verifies the probability for that case. The categories below are based on inspection of the failed programs and describe the observed code, not inferred model intent.

| Model and cases | Count | Failure mechanism |
|---|---:|---|
| Haiku Hard 02, 10 | 2 | The program sampled separate hands for the bidder and opponent. Hard 02 returned 0.801814 instead of 0.774775. Hard 10 enumerated ten hidden dice instead of five and timed out after 30 seconds. |
| DeepSeek Easy 02, Medium 02 | 2 | Calls to WebPPL’s any function omitted an argument or swapped its arguments. Both programs failed at runtime. |
| DeepSeek Easy 03, 04, 10, 14, 16 and Medium 13 | 6 | The reduce callback interpreted the current die as the accumulator and the accumulator as the die. Counts were incorrect even though the programs ran. |
| DeepSeek Hard 02–06, 14, 16 | 7 | The program used the observer’s known dice to weight the bid. The likelihood was constant across hidden hands, leaving the posterior equal to the prior. |
| DeepSeek Hard 10, 12 | 2 | Both a hand assignment error and reversed reduce arguments appeared in the same program. Each case is counted once. |

For example, in Hard 02 the observer holds [2,5] and the opponent has three dice. The claim requires at least one 1. The prior is 42.13%. A bidder who is more likely to bid when holding ones raises the posterior to 77.48%. DeepSeek WebPPL returned 42.13%, reversing the optimal action. Sonnet returned the correct posterior. Haiku overestimated it but selected the correct action.

## Matched policy analysis

For each shared position we measured the change in estimated probability from random bidding to each informative policy, then took the absolute difference from the oracle’s change. Each of the eight positions supplies two contrasts. DeepSeek WebPPL failed on Easy 02, making both contrasts for position 02 unavailable. The 14 contrasts common to all methods therefore omit the only shared position whose optimal action reverses. We report the missing comparisons explicitly. A small shift error can coexist with large probability errors when both endpoints share a bias.

| Mean absolute error in the probability change | Direct | WebPPL |
|---|---:|---:|
| Haiku 4.5 | 0.211658 | <0.000001 |
| Sonnet 4.6 | 0.000046 | <0.000001 |
| DeepSeek V3.2 | 0.122607 | 0.120208 |

These are descriptive results for one sample per case. The tasks share mathematical structures. The WebPPL prompt also supplies explicit modeling instructions and an execution engine. The experiment cannot separate the contributions of prompting, program synthesis and exact computation. Policy groups differ in case mix outside the matched positions. Token counts are not monetary cost.

## Figure captions

1. [Accuracy](figures/01_accuracy.pdf) — Correct probabilities and implied decisions across 48 tasks per method. Unified extraction separates Sonnet’s formatting violations from probability errors. Unsuccessful executions contribute zero correct answers.
2. [WebPPL errors](figures/02_webppl_errors.pdf) — Program outcomes by model, bidding policy and position. DeepSeek executed every private-hand program, but nine returned incorrect probabilities. Only columns 01–08 represent matched positions across policies.
3. [Tolerance sensitivity](figures/03_tolerance.pdf) — The first column applies the original parser and tolerance. Subsequent columns vary tolerance under unified extraction. Sonnet Direct rises from 16/48 to 48/48 when tolerance changes from 0.000001 to 0.001.
4. [Output tokens](figures/04_tokens.pdf) — Generated tokens across 48 responses per model and method. Sonnet generated 1,231 fewer tokens with WebPPL, while Haiku and DeepSeek generated more. Counts exclude inputs and local execution.

## Reproduction

Run from the liars-dice directory. No model requests are needed.

- `python3 -m scripts.cross_model` recomputes all metrics from the portable exports, including the saved Sonnet diagnostic values.
- `python3 -m scripts.cross_model --raw` additionally checks extraction against all original local logs and verifies that the portable results agree. The raw runs are ignored by Git.
- `python3 -m scripts.report_figures` regenerates the figures using ReportLab 4.4.10 and Poppler’s pdftoppm.
