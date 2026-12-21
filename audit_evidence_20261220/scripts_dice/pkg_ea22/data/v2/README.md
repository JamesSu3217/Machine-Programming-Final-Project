# V2 task design and data dictionary

[All 48 cases and answers](overview.md) · [Model inputs](cases.jsonl) · [Answer key](answers.jsonl) · [Worked example and scoring](../../EXPERIMENTS.md)

The observer sees two dice and hears one preselected claim about both hands. The opponent is the bidder. Each task asks how likely the claim is to be true after the bid. Hidden dice are independent fair six-sided dice. Ones are ordinary faces.

| Group | Condition in JSON | Hidden dice | Emission probability | Optimal accept / challenge |
|---|---|---:|---|---:|
| Easy | `nonadversarial` | 2–4 | 0.5 for every hand | 5 / 11 |
| Medium | `adversarial` | 3–5 | 1 for true claims and 0.3 for false claims | 7 / 9 |
| Hard | `private_hand` | 3–6 | 0.1, 0.4, 0.8, 1 for 0, 1, 2, 3+ matches in the bidder’s hand | 6 / 10 |

Only Medium uses the truth of the combined claim to determine the likelihood of bidding. In Hard, a target die in the observer’s hand contributes to the claim but cannot affect the bidder’s behavior. The same fixed likelihood table applies to every Hard task. These are simulated policies.

## Reading a case

| Field | Meaning |
|---|---|
| `id` | Unique task ID. Join the prediction and answer on this field. |
| `position_id` | Shared position or unique case. Only shared positions support a paired policy comparison. |
| `difficulty`, `condition` | Design label and policy identifier |
| `own_dice`, `hidden_dice` | Observer’s known faces and the number of dice held by the opponent |
| `face`, `quantity` | Target face and minimum count across both hands |
| `bid_observed` | Always true. The observed event is emission of the bid. |

The answer key supplies prior and posterior probabilities as floats and exact fractions, the probability of bid emission, and the optimal action. Keep it separate from the prompts. The reference calculation multiplies each hidden hand’s probability by its emission likelihood and normalizes over all hands.

## Pairing and coverage

Positions 01–08 repeat under all three policies. Position 02 changes the optimal action from challenge to accept. Positions 01 and 08 test certainty and impossibility. Positions 09–16 vary independently within each group. There are 32 positions and 48 cases, with some repeated probability structures. If splitting the data later, keep shared positions and mathematically equivalent cases together to prevent leakage.

## Offline validation

From the liars-dice directory, use `make v2-check` to verify answers by exhaustive enumeration and prepare both sets of prompts. Use `make v2-reference` to run all 48 hand-written reference programs. The tolerance is 0.000001. Use `make v2-build` only when intentionally rebuilding the case file, answer key and overview from [the generator](../../scripts/build_v2.py).

The default runner still uses V1. See the [VS Code guide](../../VS_CODE.md) for V2 options and the [three-model report](../../results/cross_model/README.md) for live results.
