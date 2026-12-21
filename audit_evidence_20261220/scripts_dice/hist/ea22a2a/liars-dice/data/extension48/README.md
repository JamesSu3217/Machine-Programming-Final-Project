# Liar’s Dice · 72 questions

[Sonnet 5.5 proposal metrics](../../results/sonnet55_72/metrics.md) · [Scoring definitions and failure audit](../../results/sonnet55_72/README.md)

Original and Enhanced WebPPL allow up to two repairs per case for execution or return-format errors, including `format_mismatch`. The runner records the first and final results and each attempt’s token usage. See the [repair policy](../../ldice/textbook/README.md#webppl-repair-policy).

[Question booklet](questions72.md) · [Answer key](key72.md) · [New cases](cases.jsonl) · [New exact answers and diagnostic predictions](answers.jsonl) · [Original 24](../final24/README.md)

The first 24 questions preserve the original IDs, wording and answer keys. The 48 additions use 22 new positions. Report the old and new groups separately alongside any pooled score. The original results informed this design. The extension deliberately emphasizes diagnostic problems and does not estimate performance in naturally occurring games.

## What each block measures

| Questions | Family | Comparison |
|---|---|---|
| 01–24 | Original | Single bids, sensor reports, shared hands, persistent types and joint inference |
| 25–36 | T2 extension | Four three-policy comparisons. The sensor tests distinct faces, another face’s count, adjacent matches or a high sum. |
| 37–48 | Nested | Six pairs. Two claims use different thresholds for the same face on a shared roll. Only the first bid decision changes. |
| 49–60 | Sensor | Six pairs. Combine type history, nested claims and a noisy hidden-hand sum. Only the report changes. |
| 61–72 | Dual | Six pairs. A and B have independent persistent types, separate histories and a common pool of dice. B changes the first action. A makes the final claim. |

Each new block has six probabilities on either side of 0.5. The decision threshold describes a symmetric payoff and does not replace probability scoring. Each tier of the last three blocks has four questions at each of four, five and six offers, split evenly across the decision boundary. Families indicate reasoning requirements. Actual difficulty is an empirical question.

## Validation and scoring

The [generator](../../ldice/extension48.py) uses fixed seeds and exact probabilities without model responses. The [verifier](../../scripts/build_extension48.py) checks for repeated question text across six older banks. Related mathematical structures can still recur. Direct and both WebPPL prompts include all observations and omit answer keys and case IDs. Each stored key is checked against WebPPL enumeration with an absolute tolerance of 1e-9. The benchmark accepts absolute error up to max(0.0005, 0.02 × target).

For the sensor triplets, ignoring the report must fail scoring. In each advanced pair, changing one observation shifts the probability by at least 0.065. Removing history or retaining only the final current action must miss by more than twice the scoring tolerance. The sensor block also checks removal of the report. The dual block checks removal of all B evidence and omission of B’s history alone. The Python oracle groups hands by face counts and sums over types separately given each hand. WebPPL enumerates ordered dice and type combinations.

Compare accuracy, absolute error, repair count and total tokens per case. For paired cases, also report how often both variants pass and whether the predicted change has the correct sign. Keep each position together when estimating uncertainty. Each item has a single probability target.

## Reproduce and run

From the liars-dice directory, the following commands use no model API.

```bash
make final24-check
make extension48-check
make extension48-plan
make combined72-plan
```

The combined plan is an offline matrix using the team's models.json. Run the new bank separately to preserve all existing Final 24 caches. The next command uses the paid Anthropic API and the default ant profile.

```bash
.venv/bin/python -m ldice.textbook.sonnet_pilot run --provider anthropic --sonnet 5.5 --split extension48 --screen12 --thinking off --jobs 3
```

The screen covers questions 28–33, 39–40, 55–56 and 65–66. It preserves two complete policy triplets and one pair per advanced family. It includes six targets above 0.5 and six below. Direct and Original WebPPL require 24 initial requests. Remove `--screen12` to complete all 48 new questions using the same cache. With the screen complete, that leaves 72 initial requests for the same setting. Replacing `off` with `on` selects a separate setting. Adding `--enhanced` runs only the enhanced WebPPL condition. Results are stored in `runs/textbook/extension48/`.

If the screen informs further prompt or question changes, report the screen separately from the remaining 36 questions.
