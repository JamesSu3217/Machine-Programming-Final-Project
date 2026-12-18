# Texas Hold’em offline experiment

How well does a model update its belief about an opponent's hidden cards after observing a bet? This pilot compares direct numerical answers with generated WebPPL on the same river positions. The scorer converts the estimated distribution to a call or fold decision. The code has no network transport and reads no credentials.

## Run from the repository root

Python 3.11+ uses only the standard library. The pinned WebPPL reference needs Node and pnpm. Install dependencies once with `pnpm --dir poker install --frozen-lockfile --ignore-scripts --node-linker=hoisted` if they are missing. The local checkout already has the packages. The tests and planner work without Node.

```powershell
python -m unittest poker.test_offline -v
python -m poker verify
python -m poker plan poker/runs/first-look --position P01
python -m poker plan poker/runs/full-review
```

Each plan creates a new directory containing a protocol snapshot and a request manifest. Choose a new name for another plan. Open the first row's prompt with this PowerShell command.

```powershell
(Get-Content poker/runs/first-look/requests.jsonl -TotalCount 1 | ConvertFrom-Json).prompt
```

The [protocol](protocol.json) is provisional. Copy it to `poker/protocol.local.json` for changes and pass `--config poker/protocol.local.json` to the planner. Keep secrets out of both files. The checked-in protocol previews four models, two thinking modes and two common methods. A single comparison block has 48 × 4 × 2 × 2 = 768 requests. The first sample is a preview while repetitions remain undecided. No calls are sent.

## Open decisions

| Field | Behavior while pending |
| --- | --- |
| models | Routes and active IDs remain null. For previews choose native for any family or bedrock for Claude and GPT. The native control examples follow Yibo's settings and require provider-specific translation before live use. |
| samples and python_control | Preview one block for Direct and WebPPL. Set a positive integer for repetitions and true to add Python generation. The Python reference is always separate. |
| max_repairs | No repair record is accepted until a limit is specified. Zero means first attempt only. A positive limit retains both first and final scores. |
| temperature and max_tokens | Leave unset until the team selects compatible settings per model and mode. No temperature or token cap is applied here. |
| primary_tolerance and primary_extraction | Both grading rules and both extraction views are reported. No primary metric is selected. |
| team_output_schema and budget_usd | Local record format only. No shared schema, provider budget or spending authorization is implied. |

The protocol records pending choices. Budget, schema, primary metric and primary extraction are annotations. A future live runner must implement provider-specific requests, spending controls, timing and usage logging, checkpointing and isolation for generated code. Never send a full manifest row or the answer key to a model. Use only the prompt field for the task content.

## Cases and reference answers

[Positions](data/positions.jsonl) record the hero cards, board, weighted candidate hands, pot, bet and zero-based PokerBench row. [Cases](data/cases.jsonl) add policy and case IDs. [Answers](data/answers.jsonl) store exact fractions keyed by ID. Matching uses position_id across policies, and case ID plus sample within a model and thinking setting across methods.

Each of 16 distinct boards yields three cases. We hold the visible state, candidate hands and priors fixed and observe the specified bet. All other action is collapsed into checking. The likelihoods are experimental choices.

| Policy | Probability of betting |
| --- | --- |
| Random | 1/2 for every hand |
| Omniscient | 4/5 if the opponent wins, 2/5 on a tie, 1/10 if the opponent loses. This hypothetical opponent sees both hands. |
| Private | The opponent uses their category on the public board. High card gives 1/10, one pair 3/10, two pair 3/5, trips or better 9/10. |

The candidate tables supply the opponent's category and hero's showdown result for each hypothetical hand to every method. These are deliberate helpers for testing conditional probability. There is no realized opponent hand in the prompt. These tasks do not measure unaided card ranking, full-game strategy or imitation of PokerBench's action labels.

The [generator](benchmark.py) orders river rows and legal hands by deterministic SHA-256 keys, selects distinct boards and constructs ranges with 6, 8, 10 or 12 alternatives. It varies the win/loss mix, includes ties in six positions, alternates uniform and unequal weights, and cycles the bet size. Range size and weighting are coupled in this pilot. Avoid interpreting their effects independently. No test split has been frozen. Keep all variants of a position together in any future split.

The Python oracle normalizes prior weight times likelihood using exact fractions. The [WebPPL reference](reference.wppl) independently enumerates prior tickets and conditions on a sampled bet. Both use the same showdown helpers, checked with the two hand evaluators in [the feasibility pilot](../Feasibility/pilot.py). The verification tolerance of 1e-10 checks numerical agreement only.

For pre-bet pot P and bet B, the incremental call value is (P + B) times the win probability, plus P/2 times the tie probability, minus B times the loss probability. Folding has value zero. A predicted exact tie selects call. Both actions earn full decision credit when the oracle is indifferent.

## Worked example and coverage

In P01 hero holds Qd Td on Jc Jh 4s Ts 8c. The bet is 25 into 100. Under the random policy, two of six equal-weight hypotheses win, one ties and three lose. Under the omniscient policy the observed bet gives losing hypotheses much more weight.

| P01 policy | Hero win | Tie | Hero lose | Call value | Optimal |
| --- | ---: | ---: | ---: | ---: | --- |
| Random | 1/3 | 1/6 | 1/2 | 37.5 | Call |
| Omniscient | 1/15 | 2/15 | 4/5 | −5 | Fold |
| Private | 1/4 | 1/6 | 7/12 | 25 | Call |

The snapshot has 39 distinct gold distributions, 27 strict calls, 20 strict folds and one indifferent case. Comparing with random betting, seven positions reverse the optimal action under omniscient betting and one under private betting, excluding indifference. P03's private and random posteriors coincide. Report probability shifts alongside decisions. If the group wants to study decision reversals specifically, design a separate balanced subset before collecting predictions. These counts describe reference labels only.

## Rebuild from source

The snapshot is sufficient to plan, test and verify without raw data. To reproduce selection, put the [PokerBench postflop test CSV](https://huggingface.co/datasets/RZ412/PokerBench/tree/main) at `Datasets/PokerBench/postflop_10k_test_set_game_scenario_information.csv` in the repository root. Its SHA-256 for this snapshot is `234bc185ef20dafd62f1c751c935588f7b0efed2f6d85cb711ac7000d28e035e`. Only river cards and hero holdings are reused. The pot, bet, range, policies and targets are synthetic. Preserve source attribution and review the [dataset license](https://huggingface.co/datasets/RZ412/PokerBench) before redistribution.

```powershell
python -m poker verify --source
python -m poker build
```

The first command compares the CSV extraction to the snapshot. The second intentionally rewrites the three data files. The design follows the [Liar’s Dice experiment](https://github.com/JamesSu3217/Machine-Programming-Final-Project/blob/5caafc7/liars-dice/EXPERIMENTS.md) and draws native parameter previews from the [textbook configurations](https://github.com/JamesSu3217/Machine-Programming-Final-Project/blob/ad6db0c/task1-textbook/pilot/models.json).

## Score offline records

Use a JSONL file with one record per model attempt. The following fabricated example illustrates the format.

```json
{"request_id":"P01-random/GPT-6.1 Terra/off/direct/1","attempt":1,"status":"ok","text":"{\"win\":0.33,\"tie\":0.17,\"lose\":0.5}"}
```

For Direct, text contains the final model answer. For WebPPL or Python, supply captured stdout from an isolated execution environment with one `RESULT_JSON:` line. This scorer never runs submitted code. Record failures as syntax, runtime, timeout, missing_output, invalid_output, api_error or truncated. A missing record is counted separately. Keep transport retries separate from model repair attempts. Execution feedback must exclude the oracle and numerical correctness. The repair helper emits only an error category.

```powershell
python -m poker score poker/runs/first-look poker/runs/first-look/responses.jsonl
```

The command regenerates three local files in that plan directory.

- `scores.jsonl` records validity, total variation distance (half the sum of absolute probability errors), implied action, regret in chips and absolute call-value error. Each numerical rule must pass on all three components. One uses absolute error at most 1e-6. The other uses the larger of 0.0005 and 2% of each target. This componentwise extension is provisional.
- `summary.jsonl` gives counts out of all planned requests, failure categories, valid-only means and matched Direct/WebPPL means. Strict parsing allows bare or fenced JSON. Recovered parsing also permits prose around one unambiguous object. Invalid outputs count against accuracy and are omitted from continuous error means. The two parsing views and first/final views reuse the same responses. Do not add their counts together.
- `contrasts.jsonl` compares posterior shifts from random betting within each position and records missing pairs. The test suite uses temporary synthetic data to exercise the whole scoring path. No simulated scores are experiment results.
