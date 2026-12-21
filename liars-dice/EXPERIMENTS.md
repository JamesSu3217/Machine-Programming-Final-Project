# Experimental design

## Research question

Does translating an inference problem into WebPPL change accuracy and token cost relative to answering directly? We compare the methods on the [same 72 questions](dataset/README.md). Four models, two thinking settings and two methods give 1,152 scored trials. Each condition has one sample per question. Repair attempts stay within the original trial.

## Evidence and controls

In T1–T3, matched questions vary the opponent policy while holding the game position fixed.

| Policy | Probability of emitting a bid |
|---|---|
| Non-adversarial | 0.5 whether the claim is true or false. Observing the bid alone leaves the prior unchanged. |
| Adversarial | 1 for a true claim and 0.3 for a false claim. A bluff is possible. |
| Private hand | 0.1, 0.4, 0.8 or 1 for zero, one, two or at least three matches in the bidder’s own hand. |

Later families use hidden bidder types. A type persists across observations. The history updates the type probabilities, while offers on one roll share the same hidden dice. The Nested, Sensor and Dual pairs change one observation at a time. The [question map](dataset/README.md#question-map) gives the exact ranges. The first 24 questions informed the design of the remaining 48. The 12-question screening subset is included once in the 72 questions.

## Methods and scoring

Both prompts contain the same observations. Direct allows written reasoning without code and asks for a decimal probability. Original WebPPL asks for a Boolean model. WebPPL 0.9.15 enumerates its distribution locally with a 60-second execution limit. Missing answers remain in the accuracy denominator. A prediction passes when its absolute error is at most `max(0.0005, 0.02 × target)`.

A program with an execution error or invalid return format can receive two feedback calls. A valid but inaccurate probability receives no feedback. See the [five repair metrics](REPAIR_METRICS.md) and [implementation notes](ldice/textbook/README.md).

## Analysis

Compare the [paired differences](results/four_models_72/paired.csv) within each model and thinking setting. Intervals resample 34 positions with replacement 10,000 times, retaining all questions in each selected position. They measure sensitivity to the sampled positions. A single generation per condition cannot estimate run-to-run variability.

Report input and output across all attempts, including failed repairs. Reasoning is part of output. Tokenizers differ by provider. The [report](results/four_models_72/README.md) preserves the billing currencies and explains the price assumptions. Local execution time is excluded from API cost.
