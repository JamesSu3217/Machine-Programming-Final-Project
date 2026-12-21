# Liar’s Dice · 72 questions

Start with the [question booklet](questions.md). Each question asks for the probability that the final claim is true given all observations. Dice are fair, faces run from 1 to 6 and ones are ordinary faces. In the first question the observer already has one six, so the hidden hand needs at least two more. The bid is random and provides no extra evidence.

| Use | Questions | Answers |
|---|---|---|
| Read on GitHub | [Booklet](questions.md) | [Answer key](answers.md) |
| Load in Python | [cases.jsonl](cases.jsonl) | [answers.jsonl](answers.jsonl) |

Each JSONL file has 72 rows in booklet order. Join by `id`. In the [published results](../results/four_models_72/matched.csv), `case` holds that ID and `number` is the one-based booklet number. Use only the case for prompt construction. The answer file contains the reference probability (`posterior`), its exact fraction (`posterior_exact`) and a decision under symmetric payoffs.

## Question map

| Numbers | Family | Count | Evidence to reason about |
|---|---|---:|---|
| [01–03](questions.md#question-01) | T1 | 3 | One bid under three opponent policies |
| [04–06](questions.md#question-04) and [25–36](questions.md#question-25) | T2 | 15 | A bid and a noisy observation about the hidden hand |
| [07–12](questions.md#question-07) | T3 | 6 | Multiple actions on the same roll |
| [13–18](questions.md#question-13) | T4 | 6 | Past actions reveal a persistent hidden strategy |
| [19–24](questions.md#question-19) | Joint | 6 | Strategy history and multiple claims on a shared hand |
| [37–48](questions.md#question-37) | Nested | 12 | Different thresholds for the same face |
| [49–60](questions.md#question-49) | Sensor | 12 | Nested claims, history and a noisy sum report |
| [61–72](questions.md#question-61) | Dual | 12 | Two bidders with separate histories and a shared pool of dice |

The 34 distinct `position_id` values identify related questions. Keep a position together when resampling. The `bank` field and ID prefixes retain collection provenance for matching saved responses. Both batches belong to one benchmark. The questions were selected for diagnostic value, so their difficulty mix need not match ordinary games.

## Load one case

Run from the `liars-dice` directory.

```python
from ldice.dataset import load_cases
from ldice.prompts import scenario

cases = load_cases()
print(scenario(cases[0]))
```

Use `make check` to verify the published scores or `make dataset-check` to regenerate the questions in memory and compare exact Python and WebPPL probabilities. Both run offline. See the [experiment design](../EXPERIMENTS.md).
