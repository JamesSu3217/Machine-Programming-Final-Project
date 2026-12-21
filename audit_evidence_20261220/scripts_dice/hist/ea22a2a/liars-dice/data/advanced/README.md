# T3 and T4 candidate bank

[Questions](questions.md) · [Cases](cases.jsonl) · [Exact answers and shortcut predictions](answers.jsonl) · [Generator and reference models](../../ldice/advanced.py)

The 15 cases cover six matched positions. Use position 01 in each tier for calibration (five questions) and positions 02 and 03 for subsequent evaluation (ten questions). Keep each matched group together. The labels describe the reasoning required. Empirical difficulty awaits model trials.

## T3 · Sequential bidding

The same hand persists across all offers. A fixed schedule exposes every emission and withholding, including those following a withheld bid. This simplified observation protocol makes the selection of offers explicit. For each possible ordered hand, multiply the action likelihoods across offers. Sum those weights for hands satisfying the final claim and divide by the weight of all hands.

| Position | Reasoning demand | Random | Bluffing | Private hand |
|---|---|---:|---:|---:|
| 01 | Two different faces compete for four dice | .517747 | .751522 | .798876 |
| 02 | A repeated face, a higher threshold and an intervening withheld offer | .131944 | .477596 | .602352 |
| 03 | Three different faces and mixed positive and negative observations | .196245 | .475462 | .407107 |

Random bidding uses a constant probability of 0.5. The bluffing bidder knows the truth and bids with probability 1 on true claims and 0.3 on false ones. The private-hand bidder uses the count in its own hand alone. Each row changes only the policy. The last-offer-only calculation agrees with all three random controls and fails the team tolerance for all six informative cases. In position 02, private-hand evidence changes the answer from .3494 to .6024 and reverses the decision.

## T4 · Persistent hidden strategy

One type persists while hands change across rounds. For each past round with truth probability q, the emission likelihood for type z is q times its true-bid rate plus (1−q) times its false-bid rate. Use the complement for withholding. Multiply these likelihoods by the type prior, then include the current bid before normalizing over types and current hands.

Each pair changes only the first historical action on a known false claim. The suffix 0 means withheld and 1 means emitted. Other rounds include known truths and uncertain truths with supplied probabilities.

| Position | Uncertain historical rounds | First withheld | First emitted |
|---|---:|---:|---:|
| 01 | 0 | .479029 | .254578 |
| 02 | 1 | .616038 | .336031 |
| 03 | 2 | .515134 | .299258 |

Both diagnostic shortcuts fail all six questions. One ignores history. The other averages type-specific answers using weights calculated before observing the current bid. The current bid provides information about both hand and type. Positions 02 and 03 cross the 0.5 decision threshold. T4 varies history within a shared mixture of types, so estimate policy contrasts using T3.

## Offline verification

Run these commands from the liars-dice folder.

| Command | Purpose |
|---|---|
| `make advanced-check` | Check saved files, matched groups, shortcuts and every reference program. |
| `make advanced-build` | Regenerate the files after validating the cases. |
| `make advanced-plan` | Preview five pilot cases across eight model settings and two methods. |
| `.venv/bin/python -m ldice.textbook mock --bank advanced` | Exercise Direct and repair with synthetic answers. |

The CLI also accepts `t3`, `t4`, `advanced-pilot` and `advanced-reserve`. Python uses exact fractions. WebPPL enumerates individual dice and explicitly samples historical unknown truths and the persistent type. The check allows an absolute discrepancy of 1e-9. Shortcut checks use the team tolerance of max(0.0005, 0.02 × target). Six answers favor accepting and nine favor challenging.

During offline design we adjusted T3 position 01 for decision coverage and T4 position 03 to distinguish the history shortcuts. The small number of positions supports descriptive comparisons. Mock scores measure pipeline behavior only.
