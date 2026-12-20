# Hold’em follow-up | Does the opponent keep the same style?

**Collection complete.** The 64 S00 pilot trials and 256 S01–S08 evaluation trials finished. See the [comparative report](results/README.md) and [integration guide](results/INTEGRATION.md). The cost estimates and launch instructions below are retained as historical planning notes.

Exploratory supplement to the completed [v3 baseline](PROTOCOL_V3.md). After 180/180 correct Claude trials on P02–P16, we selected a second dataset to test inference across two streets. This document records the pre-pilot design.

| Split | Boards | Questions | Initial generations | Maximum including repairs before transport retries |
| --- | --- | ---: | ---: | ---: |
| Pilot | S00 | 4 | 64 | 128 |
| Evaluation | S01–S08 | 16 | 256 | 512 |

The [generator](styles.py) uses dataset `holdem-styles-v1`, prompt variant `styles-original-v1` and table schema `turn-river-v1`. The [plan](plan.py) inherits [protocol.json](protocol.json) and changes only those identifiers. Every variant has its own request identity and conversation. The pilot and evaluation share a new run directory. Keep the original `runs/full-v3` archive separate.

## Question

Can Direct and WebPPL distinguish a persistent hidden opponent style from an independent redraw on each street? For any hand the two mechanisms give the same single-street bet probabilities before observing actions. Only persistence lets the first action inform the style on the river.

Use two fresh conversations per board and observed history for each model, thinking setting and method. Change only the sentence defining when the style is drawn. Opponent cards stay fixed throughout both versions. Supply 12 possible hands, unequal prior weights, opponent categories on the turn and river, and hero showdown outcomes. Give WebPPL the identical public table through the supplied array. The turn category uses only the first four board cards.

The opponent acts first. On the turn they either check and hero checks back, or bet and hero calls. Hero’s response is fixed by the experiment and conveys no new evidence. On the river the opponent bets 75 into 100. The hand prior accounts for all revealed cards and precedes both action observations. Bet sizes carry no extra evidence. Calling ends betting. No rake.

| Category on that street | Tight | Aggressive |
| --- | ---: | ---: |
| High card | 5% | 52% |
| Pair | 19% | 66% |
| Two pair | 55% | 76% |
| Trips or better | 88% | 93% |

These synthetic bet probabilities apply on both streets. The alternative is check. Each style draw is independent of cards, with probabilities 2/3 tight and 1/3 aggressive. Action draws are independent given the hand and corresponding styles. For the oracle, let T and R be the likelihoods of the observed actions for hand h and style s. For a check use one minus the bet probability. With hand weight w and style prior p, use the following unnormalized weights.

- Independent redraw — w × (Σ p(s) T(h,s)) × (Σ p(s) R(h,s)).
- Persistent style — w × Σ p(s) T(h,s) R(h,s).

Normalize over hands and aggregate by hero outcome. Exclude the formulas, selection information and reference answers from prompts. The offline checker validates both streets’ hand categories and compares [exact answers](data/holdem-styles-v1/answers.jsonl) against an [independent WebPPL model](styles-reference.wppl) that samples hands, style draws and observed actions. Only the public fields `cards`, `weight`, `turnCategory`, `category` (river) and `outcome` enter the harness. See the [positions](data/holdem-styles-v1/positions.jsonl) and [paired cases](data/holdem-styles-v1/cases.jsonl).

## Reproducible candidate selection

The [PokerBench input described in the README](README.md#rebuild-from-source) has SHA-256 `234bc185ef20dafd62f1c751c935588f7b0efed2f6d85cb711ac7000d28e035e`. Use zero-based data rows. Reuse only hero and board cards. Exclude all P01–P16 unordered boards. Sort river rows by the SHA-256 hex digest of `probe-hard:{row}` and keep the first occurrence of each unordered board. This leaves 72 fresh boards.

Take the 12 lowest SHA-256 digests of `probe:{row}:{pair}` over legal opponent pairs. Use Python tuple representation for combinations of the lexicographically sorted remaining cards as in the [generator](benchmark.py). Weight the hand at zero-based index j by `1 + (7*j + row) % 11`. Require at least two hero wins and two losses, leaving 47 boards. Require TVD ≥ 0.02 between the two oracle distributions. For bet then bet, 43 boards qualify and 11 change optimal action. For check then bet, 33 qualify and three change optimal action. These pools overlap.

Reserve row 5936 for four pilot questions covering both histories and both style rules. For two bets, call EV is −9.14 chips under redraw and +4.21 under persistence. For check then bet the figures are +7.41 and −1.01. Values are rounded to two decimals.

For evaluation take checks first, then bets, with no board reuse. For each history take the first two switches, first unchanged fold and first unchanged call in hash order, excluding zero EV. This deliberately enriches for decision changes.

| Opponent actions | Switch rows | Fold in both | Call in both |
| --- | --- | --- | --- |
| Check then bet | 5591, 982 | 2165 | 8614 |
| Bet then bet | 8398, 2058 | 1159 | 6605 |

## Collection and reporting

Keep v3 model settings, one sample, Direct and Original WebPPL, the extraction and isolation rules, two repairs, TVD threshold and action grading. Version the dataset, prompts and public table schema separately. Use new IDs and a new run directory. If the pilot reveals ambiguous rules, document any fixes and revalidate the pool. Freeze questions, answers and analysis before evaluation. Never choose test boards based on model failures. Exclude pilot rows from evaluation.

Present the original and supplementary results in separate panels. Within the supplement compare paired accuracy on 16 questions per setting. Report first and final scores, execution, recovery, overhead, decision accuracy and regret. Count boards where both variants were correct out of eight. Count both decisions correct on the four switch boards and separately on the four unchanged boards. Keep invalid predictions in accuracy denominators. If using intervals, resample whole boards with both variants. The supplement uses 10,000 paired resamples of eight whole boards with seed 72. The small, selected sample limits generalization. Only a complete evaluation receives an interval. The original bootstrap still uses 15 positions and three policies.

The new boards are deliberately selected after observing baseline results. Only the within-board comparison isolates style persistence. A joint export can use dataset and split identifiers. Preserve the original headline result, report this follow-up as exploratory and avoid pooling the scores.

## Cost checkpoint

Four pilot and 16 evaluation questions across four models, two thinking settings and two methods give 64 pilot and 256 evaluation trials before repairs. The original planning estimates scaled the single-street costs by 20/45. For a new run, estimate costs from a representative two-street pilot, including feedback calls and outstanding reservations. See the [observed token usage](results/README.md#resource-use).

## Reproduction and pilot handoff

Run from the repository root. The prepared local plan is `poker/runs/styles-v1`. Its request manifest SHA-256 is `a52aba3e31075d01c6ee56186fc26554592290a7fae26d002880f6b800d475c6`. Reuse that plan. To create it on a clean checkout, run `python -m poker plan poker/runs/styles-v1 --styles` once. A plan requires a new directory. Rebuilding data via `python -m poker build --styles` writes only the supplement snapshots and requires the pinned CSV.

Offline checks and previews in Ubuntu WSL

```powershell
wsl.exe -d Ubuntu -- python3 -m unittest discover -s poker -t . -b
wsl.exe -d Ubuntu -- python3 -m poker.check_styles --source --synthetic
wsl.exe -d Ubuntu -- python3 -m poker.run poker/runs/styles-v1 --model all --position pilot
wsl.exe -d Ubuntu -- python3 -m poker.run poker/runs/styles-v1 --model all --position evaluation
```

The checker uses the existing local Docker image `poker-webppl:0.9.15-v2`. Omit `--source` to check the snapshots without the original CSV. The synthetic option runs the full pilot in a temporary directory using fake credentials and replies, blocked HTTP and real Docker. All 20 reference distributions agreed within 3.34 × 10⁻¹⁶. The mock pilot used 72 replies including eight forced feedback calls, two resumes, a no-op rerun and 64 offline replays. The unit suite separately exercises all 256 evaluation trials with mocked execution.

### Paid pilot only after authorization

The next command is billable. Use it only for an authorized S00 pilot. The selector `--position pilot` is equivalent to `--position S00`. A live supplement run requires an explicit selector. Each provider has 16 initial requests and at most 16 feedback calls before transport retries.

```powershell
wsl.exe -d Ubuntu -- python3 -m poker.run poker/runs/styles-v1 --model all --position pilot --live --max-calls 128 --per-provider 32
```

These are per-invocation HTTP caps including failures. They are separate from optional [currency limits](README.md#currency-estimates). Use a fresh supplement budget file if needed. Baseline limits included historical reservations, so they do not apply here. Before any resume reconcile used calls and outstanding reservations. After the pilot, verify 64 completed pilot trials and 256 untouched evaluation trials. For each provider divide `estimate_nano` and `held_nano` in `spending.jsonl` by 10⁹. Compare with the dashboard, then multiply the completed pilot's reply cost by four for a first evaluation projection. Treat uncertain charges and other users' Claude spending separately. Stop for review before the evaluation.

### Reading the exports

Use `dataset=holdem-styles-v1` and the intended `split`. The [v3 metric definitions](PROTOCOL_V3.md#repair-policy-and-five-shared-metrics) still apply. In `team.jsonl`, select completed rows. In `summary.jsonl`, use `breakdown=all` for each of eight model/thinking settings. The `policy` and `turn_action` breakdowns describe those same trials.

For evaluation, each method's `boards` object gives planned and evaluated boards, `both_correct`, `switch_both_decisions` and `unchanged_both_decisions`. Full denominators are 8, 4 and 4. A board with a missing variant is incomplete. Exhausted failures count as incorrect. In `contrasts.jsonl` examine complete pairs by stage, board and turn action. Probability shifts are persistent minus independent. The extra turn-action key keeps the pilot's two histories separate. To replay eligible programs offline after collection, use `python3 -m poker.semantic poker/runs/styles-v1 --split pilot` in Ubuntu.
