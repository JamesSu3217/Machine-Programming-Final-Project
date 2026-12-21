# Joint inference test set

[English questions](questions.md) · [Frozen case data](cases.jsonl) · [Answer key and diagnostic predictions](answers.jsonl) · [Verification](../../scripts/check_joint.py)

Can a solver update its belief about the bidder and the current hand simultaneously? The 12 positions use fresh action sequences and histories. The earlier 15 cases informed the enhanced prompt. These new cases share the same three type definitions and offer protocol, so they test transfer to new instances within that family.

## Design

Each item uses one persistent hidden bidder type, independent historical claims with supplied truth probabilities, and a sequence of observations on a single current roll. The bidder knows the truth. The false-claim emission probabilities are 5%, 30% and 75%. Withholding is evidence too. Every scheduled offer is considered. The target is the truth of the final claim conditional on every action.

For a type with true and false emission rates a and b, the likelihood of a historical emission is q a + (1−q) b, where q is the pre-action truth probability. Use the complement for withholding. Multiply the type prior by the historical likelihoods. For each possible current hand, apply all current action likelihoods under that same type. Normalize over both hand and type before reading out the final probability.

## Difficulty and selection

The [textbook construction rules](https://github.com/JamesSu3217/Machine-Programming-Final-Project/blob/ad6db0cad20890794772633adef00b3856d765f1/task1-textbook/docs/PROBLEM_CONSTRUCTION.md) estimate computation from hidden combinations and evidence. Here hands with identical truth values for every offer form one pattern. The workload score counts likelihood factors in a direct evaluation of the compressed current-round table.

    W = 3 bidder types × feasible joint truth patterns × current offers

Historical likelihoods can be computed once per type. The score omits that work and the cost of constructing the patterns. For J01, 1,296 ordered hands collapse to 27 patterns, giving 3 × 27 × 5 = 405. This proxy supports comparisons within this bank. It cannot establish model accuracy or a common difficulty scale across domains.

| IDs | Historical rounds | Current offers | Distinct faces queried | W | Added demand |
|---|---:|---:|---:|---:|---|
| J01–J04 | 5 | 5 | 5 | 375–420 | Competing face counts |
| J05–J08 | 6 | 6 | 6 | 666–1,026 | All faces compete for the same dice |
| J09–J12 | 7 | 7 | 6 | 1,197–1,596 | The final offer raises the threshold for the first face |

The fixed inputs in cases.jsonl are the source of truth. Candidate draws used Python random seed 17491, four or five hidden dice, both emitted and withheld actions, and a final emission. We selected four cases per group with two accept and two challenge decisions under the 0.5 rule. Selection used exact probabilities between 0.08 and 0.92, W at least 300, and separation from each shortcut by at least twice the team tolerance. These are targeted stress cases. They share templates, and the number of offers and history length vary together.

## Offline checks

Run `make joint-check` in the liars-dice directory. The verifier recomputes the answer key and checks both WebPPL prompt versions and the Direct prompt. Python groups unordered rolls by multiplicity and computes exact fractions. WebPPL enumerates individual dice and bidder types. The allowed absolute difference is 1e-9. The three shortcut predictions in answers.jsonl are:

- `ignore_history` uses the original type prior with all current offers.
- `last_only` retains history but drops all earlier current offers.
- `stale_weights` averages type-specific posterior answers with the history-only weights, missing the update to type probabilities from the current actions.

Use `make joint-plan` to preview Direct and standard WebPPL prompts offline. For the prompt ablation, keep the five existing enhanced guidelines fixed and evaluate all 12 positions with the same scoring rules. Each position contributes one paired observation per setting.
