# Poker data handoff

Use [team_comparison.csv](team_comparison.csv) for the group’s side-by-side table. Filter `task=texas-holdem` for the 16 poker settings. The [report](README.md) and [vector figures](figures/figures.pdf) use final WebPPL minus Direct, in percentage points. PNGs are 1920 × 1080. The CSV files are UTF-8 with a header, decimal points and no thousands separators.

## Recommended join

Append rows vertically. Use **task, dataset, source, model, setting, prompt_variant, answer_check, repair_policy** to identify a row of the team table. Do not join questions across tasks. The 30 rows are 16 poker, eight Textbook and six Dice model settings. A missing row is unavailable. Keep future Mahjong results as their own task and specify the evaluation split, version, answer check, model settings and repair policy before appending.

`model` follows the Textbook convention, e.g. `gpt` and `gpt-think`. `family` gives the display name. `setting` is Off or On, the requested thinking setting. The model name already encodes this distinction. To compare off and on use `family` or remove the trailing `-think` once. Poker’s provider IDs are in [summary.csv](summary.csv). The DeepSeek endpoint returned the alias `deepseek-flash`. Token limits were 16,000 off and 64,000 on, with no explicit temperature. The providers have different reasoning controls.

| Column or calculation | Unit and denominator |
|---|---|
| `questions`, `n` | Distinct questions and evaluated question-sample pairs per method |
| `direct_correct / n`, `direct_tokens` | Direct accuracy and full token count |
| `web_first / n` | WebPPL first-attempt accuracy |
| `web_correct / n`, `web_tokens` | WebPPL final accuracy and total tokens, **including** feedback |
| `first_valid / n` | WebPPL first execution success, including numerically wrong valid outputs |
| `recovered / repaired` | Correct after feedback divided by trials receiving feedback. Empty when no trials were repaired |
| `repair_calls`, `repair_tokens` | All actual feedback calls and their input plus output tokens, including unsuccessful repairs |
| `delta_pp` | 100 × (web_correct − direct_correct) / n |
| `*_pct` | Percent, on a 0–100 scale. Use integer counts to recompute rates |

The five shared metrics follow [Xingyu’s proposal](https://github.com/JamesSu3217/Machine-Programming-Final-Project/blob/977d174ed4dd57e2c131f2960a0c4456698e71e9/liars-dice/REPAIR_METRICS.md). Execution and recovery describe WebPPL only. No repair opportunity means zero repair tokens and an undefined recovery rate. The report counts a failed program as an incorrect trial. A provider transport retry would never create another poker sample. Neither held-out poker archive had one.

## Poker files and keys

| File | Rows | Purpose |
|---|---:|---|
| [summary.csv](summary.csv) | 16 | One row per dataset, model, thinking and prompt setting, with both methods paired |
| [panels.csv](panels.csv) | 6 | Each dataset overall and with thinking Off or On. The All row already includes both |
| [breakdown.csv](breakdown.csv) | 104 | Repeated views of the same observations. Filter a single breakdown before summing |
| [cases.csv](cases.csv) | 976 | One held-out trial per method. 720 original and 256 supplementary |
| [attempts.csv](attempts.csv) | 1,122 | One row per model reply, including 90 original and 56 supplementary feedback calls |
| [team_comparison.csv](team_comparison.csv) | 30 | Task-specific rates and raw counts for group comparison |

Poker’s pairing key is `dataset, model, setting, prompt_variant, case, sample` within `task=texas-holdem, split=evaluation, protocol=poker-v3`. Add `method` for the trial and `attempt` for the reply. `case` matches `problem`. Samples start at 0 and attempts at 1. `Direct` maps to mode `direct` and `Original WebPPL` to `repair`. This mode includes programs that worked immediately. Pair within case, then resample entire positions. Dataset IDs prevent accidental merging of P02–P16 (`holdem-v1`, primary) and S01–S08 (`holdem-styles-v1`, exploratory). No pilots, v1/v2 protocol runs, enhanced prompts or Python-generation controls are included.

- **Cases.** `first`, `correct`, `valid`, `repaired`, `recovered` and `decision_correct` are 0/1 indicators. `repairs` is a count from zero to two for WebPPL. Direct repair and execution fields are empty. `first_status` and `final_status` label any valid probability output as `pass` or `wrong_distribution`. Other labels indicate failure. Prediction columns hold the final win, tie and loss probabilities, alongside exact-reference values converted to decimals. Continuous errors are empty for invalid predictions.
- **Grading.** TVD is half the sum of three absolute errors, with a pass at 0.001 or below. The sum of probabilities must be within 0.000001 of one. `strict_pass` uses a maximum absolute component error of 0.000001. `textbook_pass` applies max(0.0005, 2% of the target) **to each component**. Neither secondary test replaces TVD. Either action is correct at zero expected call value. Regret and call EV errors are in chips.
- **Attempts.** `raw_status` records the runner result. `status` also reflects the probability test. `feedback=1` marks an extra model call. Cache reads and writes count once in input. Reasoning is part of output, with a separate reported subset where available. Empty reported reasoning means unknown. Times are per call, excluding queues. Docker seconds include container overhead. Concurrent latencies cannot be summed to obtain elapsed time.
- **Aggregates.** `paired_valid` counts pairs valid under both methods. Means ending in `_paired` use that subset and `_valid` uses each method’s own valid outputs. `both_correct` means both methods passed the same question. `*_all_variants` means one method passed every question on the board (15 or eight boards per setting). Supplement `*_switch_decisions` and `*_stable_decisions` count boards where both decisions are right, each out of four. `switch=1` denotes a reference action change.
- **Replays.** `reversed` and `reweighted` are separate diagnostic pass flags for valid WebPPL programs. `web_correct_both_probes` counts correct programs also passing both. They never change `correct`. The first edit reverses the hand list and the second independently triples the original first hand’s weight. Both use the corresponding modified reference.

## Other tasks and limitations

- [Textbook E1 at ad6db0c](https://github.com/JamesSu3217/Machine-Programming-Final-Project/tree/ad6db0cad20890794772633adef00b3856d765f1/task1-textbook/schemeB-pilot) supplies the four shared families. The adapter pairs 362 samples over 154 questions per setting and method, taking the published one or three samples per problem. First and final correctness use the scalar key. Execution requires program grade `pass` or `wrong_distribution`. Historical Scheme B did not send format mismatches back for repair. Consequently the count of repaired trials can be smaller than the count of first failures. The adapter checks key scores against the published E1 table, reads direct usage from costs.csv and counts WebPPL usage from the recorded attempts.
- [Liar’s Dice at 977d174](https://github.com/JamesSu3217/Machine-Programming-Final-Project/tree/977d174ed4dd57e2c131f2960a0c4456698e71e9/liars-dice/results) contributes the 72 matched cases in sonnet55_72, terra_72 and deepseek_72, including the extension pilot cases per the published comparison. The 12-case GLM pilot is excluded. The adapter uses the published target flags. Sonnet had no repairs, so final validity equals first validity. For DeepSeek, overhead is total minus initial tokens. Terra reports it directly.
- Both references use the task’s scalar key with a 2% relative tolerance and 0.0005 floor. Poker uses three probabilities and a different acceptance region. Standalone task scores and paired percentage point differences remain interpretable. A pooled leaderboard would mix sample weights, difficulty, answer checks and repair rules. No raw teammate outputs are included.

## Reproduce offline

From this directory on Python 3.11 or later, `python summarize.py` verifies the public attempt and case keys, repair invariants, pairing, counts and bootstrap summaries. `python integrate.py` checks the team table and all poker mappings. Neither command needs credentials, a checkout or third-party modules. To regenerate the three poker aggregates use `python summarize.py --write`. For the figures, install reportlab, pypdfium2 and Pillow, then run `python figures.py`. The supplied figures used reportlab 4.4.9, pypdfium2 5.13.0 and Pillow 13.0.0.

From the original repository root, `python -m poker.export_results` additionally checks both pinned request manifests, journal consistency, grades, summaries, contrasts and spending before exporting only the selected poker fields. It requires the ignored local archives `poker/runs/full-v3` and `poker/runs/styles-v1`. The request SHA-256 values are `8b8dc30fba2dd3ab99c32fb7e2e0e912012e2f6dde66c60da9379bb0b637842a` and `a52aba3e31075d01c6ee56186fc26554592290a7fae26d002880f6b800d475c6`.

To rebuild the teammate rows, run `python poker/results/integrate.py --rebuild` with the pinned sibling checkouts Final-Project-LiarsDice and Final-Project-Textbook. Use `--dice PATH --book PATH` for other locations. Both are read-only inputs. The bundled table is a snapshot and will need a fresh comparison when later results are published. Never include API keys, raw journals, prompts or generated code in the handoff.
