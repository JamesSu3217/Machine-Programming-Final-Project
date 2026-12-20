# Texas Hold’em experiment

How well does a model update its belief about an opponent's hidden cards after observing a bet? We compare direct numerical answers with generated WebPPL on the same river positions. The scorer converts the estimated distribution to a call or fold decision. Planning, verification, tests and scoring run offline. Only the separate native runner with `--live` can send model requests.

**Both evaluations are complete.** See the [comparative report](results/README.md), [six figures](results/figures/figures.pdf), [team comparison](results/team_comparison.csv) and [integration guide](results/INTEGRATION.md). The 720 original trials and 256 [style supplement](STYLES.md) trials are separate panels. Both exclude pilots. The P01 and P02–P16 commands below describe the original baseline.

Verify the shareable data offline from the repository root with `python poker/results/summarize.py` and `python poker/results/integrate.py`. Rebuilding from the private archives uses `python -m poker.export_results`. Only figure generation requires extra Python packages.

## Run from the repository root

Python 3.11+ uses only the standard library. The pinned WebPPL reference needs Node and pnpm. Install dependencies once with `pnpm --dir poker install --frozen-lockfile --ignore-scripts --node-linker=hoisted` if they are missing. The local checkout already has the packages. The tests and planner work without Node.

```powershell
python -m unittest discover -s poker -t . -v
python -m poker verify
python -m poker plan poker/runs/first-look --position P01
python -m poker plan poker/runs/full-review
```

Each plan creates a new directory containing a protocol snapshot and a request manifest. Choose a new name for another plan. Open the first row's prompt with this PowerShell command.

```powershell
(Get-Content poker/runs/first-look/requests.jsonl -TotalCount 1 | ConvertFrom-Json).prompt
```

## Protocol v3

[Team alignment and metric mapping](PROTOCOL_V3.md#final-alignment-check) · [Pilot handoff](PROTOCOL_V3.md#pilot-handoff) · [Frozen configuration](protocol.json) · [Native providers](PROVIDERS.md)

P01 is development data. Its three policy questions yield 48 initial trials across four providers, two thinking settings, two methods and one sample. Evaluate P02–P16 separately (720 trials). A full plan contains 768 initial generations and allows at most 768 feedback generations. Transport retries also consume the HTTP allowance. Do not reuse v1/v2 runs for v3 collection.

- Direct may reason without code. Request at least eight decimals and a final line such as `FINAL ANSWER: {"win":0.25000000,"tie":0.15000000,"lose":0.60000000}`. Grade the last valid marked object, accepting variants such as `**FINAL ANSWER:**`, `**FINAL ANSWER**:`, `final answer ：` and bold JSON. Only unmarked replies can fall back to one unambiguous object. Duplicate keys fail. A correct Markdown answer earns numerical credit. The separate `format_compliant` flag tracks the requested plain-text final line and precision.
- WebPPL gets the standard Liar’s Dice primer and a read-only-by-convention `hands` array with exactly the public table fields. Ask for a zero-argument `var model = function() { ... };` sampling the hidden hand, conditioning on the observed bet and returning one of `"win"`, `"tie"` or `"lose"`. Take the last fenced definition, then the last complete block, then raw code when unfenced. Preserve helpers. The isolated harness enumerates once, exponentiates support log scores and fills absent labels with zero. Extra output or unexpected labels fail.
- Both methods require three finite numbers in [0,1] summing to one within 0.000001. Grade extractable truncated replies normally and record truncation separately. The primary check is total variation distance ≤ 0.001. Secondary checks require all three components within 0.000001 absolute error or within `max(0.0005, 0.02 × target)` respectively.
- Only a failed WebPPL execution or format failure can receive feedback. Return the previous reply and a short sanitized diagnostic, up to twice. Stop on the first valid distribution, even if wrong. Direct gets one generation. No targets, grades or raw traces enter feedback.

## Docker and offline verification

Run Python and Docker together inside Ubuntu WSL from the checkout root. Build once if the image is missing. The v2 image remains compatible because v3 supplies its harness on stdin. The narrow Docker build context contains only dependency files. Each execution runs in a fresh non-root container with no host mounts, network disabled, a read-only root, dropped capabilities, bounded CPU, memory, PIDs, temporary storage and output. The program limit is 60 seconds. A separate Docker client timeout signals an infrastructure failure. Never run model source on the host.

```powershell
wsl.exe -d Ubuntu -- docker build -t poker-webppl:0.9.15-v2 poker
wsl.exe -d Ubuntu -- python3 -m unittest discover -s poker -t . -b
wsl.exe -d Ubuntu -- python3 -m poker.isolated
wsl.exe -d Ubuntu -- python3 -m poker.check_docker
wsl.exe -d Ubuntu -- python3 -m poker.check_docker --timeout-test
wsl.exe -d Ubuntu -- python3 -m poker.check_docker --synthetic
```

The synthetic test runs a temporary P01 plan with mocked providers, real Docker, four forced repairs, two resumes and 48 counterfactual replays. If both original local archives are present, `python3 -m poker.check_docker --archives poker/runs` compares all saved v1/v2 grades, checks Direct extraction, replays the six initial Claude programs with their original output contract and checks the nine original DeepSeek errors. The historical scorer keeps the old prompts, strict/recovered extraction and one-based team sample numbering. Keep the archives unchanged.

## Planning and collection

Create a fresh plan once. The following commands are offline. Skip the first line when resuming an existing plan.

```powershell
wsl.exe -d Ubuntu -- python3 -m poker plan poker/runs/full-v3
wsl.exe -d Ubuntu -- python3 -m poker.run poker/runs/full-v3 --model all --position P01
```

After approval, supply native credentials from [.env.example](.env.example) in the process or ignored `poker/.env`. Process variables win. GLM needs the native base URL corresponding to its key. No redirects or gateway fallback. The next example is **billable** and scoped to P01. The four pools start at Claude 2, GPT 2, DeepSeek 4 and GLM 3, shared across thinking settings. Each trial processes its feedback sequentially. Use `--workers 1` for serial collection per provider or lower `--docker-jobs` from two.

```powershell
wsl.exe -d Ubuntu -- python3 -m poker.run poker/runs/full-v3 --model all --position P01 --live --max-calls 96 --per-provider 24
```

Choose `--model claude,gpt` or another subset to restrict providers. `--position evaluation` selects P02–P16. Omitting the position selects the entire manifest. HTTP caps are per invocation and include in-flight, feedback and failed requests. A cap can interrupt a trial. Resume with the same plan and a newly approved allowance. A rate limit reduces that provider's concurrency. Transient errors and rate limits get up to two unchanged retries per invocation with backoff. Funds, authentication and non-retryable request errors pause that provider. Transport events never consume a program attempt. Check provider billing after ambiguous failures.

### Currency estimates

Optionally pass `--budgets poker/budgets.local.json`. A file can contain e.g. `{"claude":{"account":"shared","limit":2},"glm":{"account":"personal","limit":10}}`. These illustrative values use USD and CNY respectively. Use nonsecret account labels. Omitted providers have no currency limit. Repeat limits on resume. The runner checks cumulative estimates within this directory and reserves a conservative input estimate (serialized request bytes plus 256) and the full output allowance before dispatch. A large thinking request can therefore be skipped even when its typical cost would fit. Provider charges and balances remain authoritative. No balance is queried.

[Rate assumptions](accounting.py) use the saved P01 estimates, with peak DeepSeek CNY rates and the higher Claude cache write tier. Update `currency` and `rates` in the provider entry for other billing schedules. Rates are per million tokens in the order uncached input, cache read, cache write, output. International GLM requires explicit currency and rates. One provider uses one account label and currency per plan. Rates and limits accompany each reservation. `spending.jsonl` reports estimated and unresolved amounts in billionths of that currency. Missing usage and possibly billed transport failures retain their allowance separately. Estimates do not account for other users, other runs or pricing changes.

### Recovery

Use one writer per plan. `reservations.jsonl` records the request identity and allowance before sending. `calls.jsonl` records the raw reply before execution. `responses.jsonl` stores extracted source, local bounded traces, timings and sanitized feedback. `failures.jsonl` records transport events separately. Only resume after verifying a stale `writer.lock` has no active owner. A reservation with no reply or failure may have been billed. Check the dashboard before using `--retry-uncertain` to allow another request. The original uncertain allowance stays recorded. Saved replies are reused without another generation. Incompatible manifests, altered journals and mismatched endpoints are rejected. Keep `runs/`, credentials, traces and raw replies local.

## Cases and reference answers

[Positions](data/positions.jsonl) record the hero cards, board, weighted candidate hands, pot, bet and zero-based PokerBench row. [Cases](data/cases.jsonl) add policy and case IDs. [Answers](data/answers.jsonl) store exact fractions keyed by ID. Matching uses position_id across policies, and case ID plus sample within a model and thinking setting across methods.

Each of 16 distinct boards yields three cases. We hold the visible state, candidate hands and priors fixed and observe the specified bet. All other action is collapsed into checking. The likelihoods are experimental choices.

| Policy | Probability of betting |
| --- | --- |
| Random | 1/2 for every hand |
| Omniscient | 4/5 if the opponent wins, 2/5 on a tie, 1/10 if the opponent loses. This hypothetical opponent sees both hands. |
| Private | The opponent uses their category on the public board. High card gives 1/10, one pair 3/10, two pair 3/5, trips or better 9/10. |

The candidate tables supply the opponent's category and hero's showdown result for each hypothetical hand to every method. These are deliberate helpers for testing conditional probability. There is no realized opponent hand in the prompt. These tasks do not measure unaided card ranking, full-game strategy or imitation of PokerBench's action labels.

The [generator](benchmark.py) orders river rows and legal hands by deterministic SHA-256 keys, selects distinct boards and constructs ranges with 6, 8, 10 or 12 alternatives. It varies the win/loss mix, includes ties in six positions, alternates uniform and unequal weights, and cycles the bet size. Range size and weighting are coupled in this pilot. Avoid interpreting their effects independently. P01 is the development position. P02–P16 form the held-out split, with all policy variants kept together.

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

## Scoring and supplementary analysis

```powershell
wsl.exe -d Ubuntu -- python3 -m poker score poker/runs/full-v3 poker/runs/full-v3/responses.jsonl
wsl.exe -d Ubuntu -- python3 -m poker.semantic poker/runs/full-v3 --split pilot
```

The scorer never executes programs. For external attempts, use a separate fresh plan and a different input filename with JSONL fields `request_id`, `attempt` (one-based), `status` and `text`. Supply Direct text or a single `RESULT_JSON:` distribution from a trusted isolated harness. External records without usage produce unknown token totals.

- `team.jsonl` contains one row per planned trial with identity, split, controls, grade history, usage, actual reasoning tokens where available, transport events, API latency, queue delays and Docker timing. Team sample equals the manifest sample minus one. `scores.jsonl` contains first and final grades. `contrasts.jsonl` compares policy shifts within positions.
- `summary.jsonl` pairs the methods within question and sample by split, provider and thinking mode. Use `breakdown=all` for overall results. Policy and range-size rows reuse the same trials. Report coverage first. Missing, pending and unresolved trials are excluded from rates. Exhausted failures count against accuracy. Continuous errors and regret are averaged over valid outputs and separately over matched valid pairs. Null rates mean N/A.
- First and final accuracy and WebPPL first execution success use evaluated trials. Recovery uses trials that received feedback. Repair overhead includes every feedback generation in evaluated trials, even unsuccessful ones. No repairs gives zero overhead and undefined recovery. Missing usage yields unknown totals and a count. Direct repair and execution metrics are N/A. For partial runs consult the spending ledger for all charges, including unfinished trials.
- Complete held-out pairs get a 95% percentile interval for final WebPPL minus Direct accuracy in percentage points. The 10,000 bootstrap draws use seed 72 and resample all 15 positions with replacement, retaining each position's three policies.
- The separate semantic command executes valid WebPPL programs mentioning `hands` in Docker. It reverses the hand order and separately triples the first weight, recomputing the oracle for each edit. `diagnostics-*.jsonl` reports coverage, execution failures and numerical mismatches separately. Mentioning the variable is a heuristic. A mismatch suggests a modeling or indexing issue and warrants inspection. Passing these checks cannot prove the program followed the required algorithm. Official scores are never edited.
