# V3 candidate bank for Liar’s Dice

[Read all 12 questions](questions.md) · [Case records](cases.jsonl) · [Answer key and diagnostic predictions](answers.jsonl) · [Team protocol](../../ldice/textbook/README.md)

**Research question.** Does writing an executable model help a language model combine two observations about the same hidden hand? V2 conditions on a bid. V3 adds a noisy public report while retaining the fixed claim, fair dice, three bidder policies, scoring rules and paired Direct and WebPPL methods. This extension changes the evidence available to the observer. Report it separately from V2. A performance difference across banks alone cannot isolate the effect of adding evidence.

## Four matched positions

Each row fixes the known hand, the hidden dice, the claim and the sensor. Only the policy changes across its three questions. The numbers are exact-oracle probabilities rounded to six decimal places. They describe the game, not model accuracy.

| Split | Sensor test | Random | Truth-dependent | Private-hand | Reason for inclusion |
|---|---|---:|---:|---:|---|
| Pilot | Sum at least 20 | 0.287922 | 0.574070 | 0.559283 | A high sum favors the target face. An informative bid changes the decision. |
| Pilot | All faces distinct | 0.057460 | 0.168889 | 0.155372 | A perfectly reliable positive would rule out a repeated face. A noisy positive leaves a nonzero chance. |
| Reserve | At least two threes | 0.449698 | 0.731467 | 0.799838 | Threes compete with the target twos for the same four dice. |
| Reserve | Adjacent equal faces | 0.214852 | 0.477029 | 0.501714 | Order matters. The two informative policies imply opposite decisions near 0.5. |

The last private-hand answer is close enough to 0.5 that a numerically passing answer can imply the wrong action. Score both outcomes separately. These positions were chosen for specific reasoning demands and do not estimate typical game frequency.

## Answer construction and checks

For an ordered hidden hand h, let T(h) indicate claim truth, b(h) denote the probability of the bid, and s(h) denote the probability of a positive sensor report. The report and bid are independent given the dice. The observer sees both. The equal prior weight of each hand cancels in the ratio.

    P(T | bid, positive) = sum_h T(h) b(h) s(h) / sum_h b(h) s(h)

The Python oracle enumerates all 1,296 or 7,776 ordered hands and uses integer weights with exact fractions. A separate WebPPL program samples individual dice, observes the bid and weights by the report likelihood. Tests compare their numerical outputs to nine decimal places.

For example, the first observer has [5, 3] and needs at least two hidden fives out of five dice. A random bid cancels. The positive sum report raises the probability from 0.196245 to 8141/28275, about 0.287922. Treating the report as certain gives 0.352297. Only the correct update passes the team tolerance among these three predictions.

Before any model calls, we checked three plausible mistakes against the team tolerance. Ignoring the report fails on all 12 cases. Treating a positive report as proof also fails on all 12. Ignoring the bid fails on all eight informative cases and succeeds on all four random controls as expected. A preliminary 90% sensor allowed one perfect-sensor shortcut to pass. We fixed sensitivity and specificity at 85% throughout the bank before testing models. These checks establish that the questions distinguish the specified shortcuts. Actual model difficulty remains unknown. A nearby wrong answer alone cannot identify a model's reasoning.

## Budget and selection

Start with the six pilot cases, one model, one thinking setting and both methods for 12 initial tasks. This is a suggested subset. The offline plan lists all eight model settings for those cases, or 96 tasks before retries. Record first and final accuracy, absolute error, decisions and execution failures. Inspect wrong answers from both methods. Keep complete policy triplets even when both methods succeed. If both methods saturate, report that finding before revising the design. Avoid selecting only cases where WebPPL wins.

Keep the six reserve cases out of model pilots until the protocol is fixed. The reserve has different sensor tests and measures transfer to new evidence types. Two positions per split support descriptive comparisons only. The most useful unit of comparison is a matched position.

From the liars-dice directory, run `make v3-check` to verify the keys and reference programs, `make v3-plan` to preview the pilot, or `.venv/bin/python scripts/build_v3.py` to regenerate the case records, keys and questions. All three commands run offline.
