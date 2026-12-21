# WebPPL repair metrics

Proposed shared reporting guide for Textbook, Liar’s Dice, and Texas Hold’em.

Use these five metrics to separate three questions. How often does the first program work? How often does execution feedback lead to a correct answer? How many extra tokens does that feedback cost?

## 1. Choose the rows to compare

Create one summary row per **task × dataset version × model × thinking setting × prompt variant**. Keep Original and Enhanced WebPPL separate. Pair Direct and WebPPL by question ID and sample ID. Report Direct accuracy and total tokens alongside WebPPL. Direct receives no repair feedback, so its repair and execution metrics are N/A.

One trial is one question and one sample in a fixed group. A trial with two repairs still counts once. With repeated samples, report both the number of questions and the number of trials. Use the same sample count per question for a question-balanced comparison, or disclose any unequal weighting.

## 2. Decide when to repair

| What happened? | Counts as valid execution? | Next action |
|---|---|---|
| Program runs, returns the required type and passes the task’s answer check | Yes | Stop and score correct |
| Program runs and returns the required type, but its answer fails the check | Yes | Stop and score incorrect |
| Missing code or model, syntax error, runtime error, or WebPPL execution timeout | No | Send execution feedback if a repair remains |
| Program returns an invalid type or structure (`format_mismatch`) | No | Explain the required format if a repair remains |
| API timeout, rate limit, or transport failure | No program to evaluate | Log separately and retry the same request without feedback |

Allow **one initial generation and at most two feedback-based repairs**. Include the previous program and the error or format requirement in the feedback. Never reveal the target probability, numerical error, or solution. Stop at the first valid execution, even when its probability is wrong. If all three programs fail, score the trial incorrect. Keep every attempt in order.

Use the task’s declared answer check consistently for Direct and WebPPL. For example, Liar’s Dice requires a Boolean WebPPL return and accepts a probability when the absolute error is at most `max(0.0005, 0.02 × abs(target))`. Document each task’s return type and tolerance. A full-distribution check and the scored target probability can disagree.

## 3. Calculate the five metrics

Let **N** be all evaluated WebPPL trials in the group, including failed programs and missing code. Flag unresolved API failures and report coverage before publishing a complete comparison.

| Metric | Formula | What it measures |
|---|---|---|
| First-attempt Accuracy | Correct first answers / N | Accuracy without feedback |
| Final Accuracy | Correct last answers / N | Accuracy under the repair policy, including trials that needed no repair |
| Execution Success Rate | First programs that ran and returned the required format / N | Whether the first output was usable, regardless of numerical correctness |
| Repair Recovery Rate | Repaired trials ending correct / trials that received at least one repair | How often feedback recovered a correct answer |
| Repair Token Overhead | Sum of input and output tokens across all repair calls | Extra tokens spent on feedback, including unsuccessful repairs |

Report rates with counts and percentages. Report overhead in **tokens per group**. When no trial receives a repair, report recovery as **N/A** and overhead as **0 tokens**. When repair usage is missing, report overhead as unknown and state how many calls lack usage.

For example, a program fails twice and then runs with a wrong probability. It contributes one repaired trial, two repair calls, zero recoveries and the token usage of both repair calls. Its first execution and both accuracy checks fail.

## 4. Extract the data from existing logs

Group by trial before counting. Retain the question ID, sample ID, model, thinking setting, prompt variant, task, dataset version and repair policy. Save the status, answer check and usage of each attempt. Exclude transport retries from the feedback sequence and account for any billed transport retries separately.

| Field for analysis | How to obtain it |
|---|---|
| `first_valid` | First program ran and met the task’s output contract. In the current Liar’s Dice grader, both `pass` and `wrong_distribution` indicate valid execution. |
| `first`, `correct` | For the first and last attempts respectively, require valid execution and a passing target check. In Scheme B logs use `attempts[0].key.status` and the final `key.status`. An execution failure with no key scores zero. Investigate a missing key on a valid program. |
| `repairs` | Number of actual feedback calls after the initial generation, from 0 to 2 |
| `repaired`, `recovered` | Set repaired to 1 if repairs exceed zero. Set recovered to 1 if repaired and finally correct. |
| `repair_tokens` | Sum usage after the initial generation. Include the full repair prompt, prior context and generated output. |

Use one token convention per attempt. Prefer `usage.total_tokens` or `usage.totalTokens` when available. Otherwise add input and output. For Anthropic raw usage, include separately reported cache creation and cache read tokens in input. Avoid counting cached input or reasoning twice when they are already included. Total WebPPL usage already includes repair overhead.

**Textbook compatibility.** In the [Scheme B snapshot at ad6db0c](https://github.com/JamesSu3217/Machine-Programming-Final-Project/blob/ad6db0cad20890794772633adef00b3856d765f1/task1-textbook/schemeB-pilot/run_b.py#L104-L108), `format_mismatch` did not trigger repair. Label those results with the historical policy. For a strict comparison, review eligible format failures with unused repair attempts. Never count a hypothetical repair as an observed call.

**Texas Hold’em.** Map the task’s own output contract and answer check to the fields above. If only final answers were saved, report unavailable metrics as unknown. Final accuracy alone cannot reconstruct the first attempt or repair cost.

## 5. Worked example and reproducible check

The GLM-5.2 Liar’s Dice benchmark used 72 questions per setting with Original WebPPL.

| Thinking | First-attempt Accuracy | Final Accuracy | Execution Success Rate | Repair Recovery Rate | Repair Token Overhead |
|---|---:|---:|---:|---:|---:|
| Off | 18/72 (25.0%) | 27/72 (37.5%) | 35/72 (48.6%) | 9/37 (24.3%) | 132,327 tokens |
| On | 50/72 (69.4%) | 56/72 (77.8%) | 64/72 (88.9%) | 6/8 (75.0%) | 64,039 tokens |

With thinking off, seven trials used one repair and 30 used two. The recovery denominator is 37 trials, even though the model generated 67 replacement programs.

Run the following Python 3 example from the `liars-dice` directory with the published CSV available. It reads saved scores offline. For another task, supply one filtered group with the same columns and adapt the valid-status mapping to its grader.

```python
import csv

def summarize(rows):
    n = len(rows)
    assert n > 0
    valid = {"pass", "wrong_distribution"}
    first = final = executed = repaired = recovered = tokens = 0
    for row in rows:
        count = int(row["repairs"])
        before, after = int(row["first"]), int(row["correct"])
        ran = row["first_status"] in valid
        assert 0 <= count <= 2
        assert not count or not ran
        assert not before or ran
        assert count or before == after
        first += before
        final += after
        executed += ran
        repaired += count > 0
        recovered += count > 0 and after == 1
        tokens += int(row["repair_tokens"])  # Requires complete usage.
    assert final - first == recovered
    def rate(a, b):
        return f"{a}/{b} ({a/b:.1%})" if b else "N/A"
    return {
        "First-attempt Accuracy": rate(first, n),
        "Final Accuracy": rate(final, n),
        "Execution Success Rate": rate(executed, n),
        "Repair Recovery Rate": rate(recovered, repaired),
        "Repair Token Overhead": tokens,
    }

with open("results/four_models_72/matched.csv", newline="") as f:
    data = list(csv.DictReader(f))
for setting in ("Off", "On"):
    group = [r for r in data if r["model"] == "GLM-5.2" and r["setting"] == setting
             and r["method"] == "Original WebPPL"]
    assert len(group) == len({r["case"] for r in group}) == 72
    print(setting, summarize(group))
```

Before merging results, check that first correct ≤ first valid ≤ N, recovered ≤ repaired, and repair calls ≤ 2 × repaired. Under this policy, final correct minus first correct equals recovered. Calculate pooled percentages from summed counts and keep per-task results visible.
