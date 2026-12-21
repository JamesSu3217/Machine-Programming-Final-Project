# Liar’s Dice · Final 24

Original and Enhanced WebPPL allow up to two repairs per case for execution or return-format errors, including `format_mismatch`. The runner records the first and final results and each attempt’s token usage. See the [repair policy](../../ldice/textbook/README.md#webppl-repair-policy).

[Read the questions](questions.md) · [Read the key](key.md) · [Case data](cases.jsonl) · [Exact answers and diagnostics](answers.jsonl)

Each question asks for one posterior probability. The observer accepts at 0.5 or higher under symmetric payoffs. Twelve targets imply accept and twelve imply challenge. All questions are in English. For model runs, the runner presents one scenario at a time with the selected method instructions.

| Questions | Group | Design | Comparison |
|---|---|---|---|
| 01–03 | T1 | Single bid with five hidden dice | Random, truth-dependent bluffing and private-hand policies |
| 04–06 | T2 | Same hand and claim plus a noisy sum report | Pair 01 with 04, 02 with 05 and 03 with 06 |
| 07–12 | T3 | Three or four offers on a shared roll | Two triplets in the same policy order as T1 |
| 13–18 | T4 | One persistent hidden type and fresh rolls | Three pairs, varying the first historical action on a known false claim |
| 19–24 | Joint | Hidden type and multiple actions on a shared roll | Two cases each with three, four and five current offers |

## Interpretation

The 24 questions represent 12 position IDs. Keep paired variants together during analysis. The three policies for T1–T3 are random emission at 0.5, truth-dependent emission at 1 or 0.3, and private-hand emission based on the bidder's count. T4 and Joint infer a persistent type from a common prior. These groups test different mechanisms. Their order is a design choice and empirical difficulty remains to be measured.

The bank uses new scenarios within existing task families. The verifier checks for verbatim scenario overlap with the five earlier banks. Mathematical structures can recur. Questions 01 and 10 deliberately retain the random-bid control. Both need two hidden matches among five dice, so their correct probabilities coincide.

Joint cases vary the number of offers to cover intermediate workloads. The compressed workload is the number of types times the number of feasible joint truth patterns times the number of current offers. Questions 19–24 score 63, 72, 156, 168, 345 and 465 respectively. This proxy applies to Joint cases only. The fixed seed is 241219. Each length includes one case on either side of the decision boundary. The three shortcut predictions must miss by at least twice the team tolerance. These design filters favor diagnostic cases.

## Reproduction

From the liars-dice directory, run `make final24-check` to regenerate the cases in memory, compare saved files, check prompt coverage and run all 24 WebPPL references against exact Python fractions. The maximum allowed absolute discrepancy is 1e-9. The benchmark scoring tolerance is max(0.0005, 0.02 × target).

Run `make final24-plan` to preview the standard Direct and Original WebPPL matrix offline. Four model configurations with two thinking settings each produce 384 initial tasks at one sample per question. The Sonnet runner accepts `--split final24` and an optional `--enhanced` switch for the additional WebPPL condition. The intended reporting unit is one matched method comparison per question and setting.

[Generator](../../ldice/final24.py) · [Verification and export](../../scripts/build_final24.py)
