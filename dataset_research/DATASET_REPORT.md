# Poker and Riichi Mahjong Data for “Formalize or Answer Directly?”

## Recommendation

Use poker as the first strategic Bayesian task family, with PHH positions and PokerBench as complementary sources. Build exact answers independently under explicitly supplied finite opponent ranges and action likelihoods. For Japanese mahjong, start with newly generated, valid positions and short-horizon tile uncertainty; treat Tenhou-derived public releases as conditional sources rather than unrestricted benchmark material. Full-game optimal play in either game is outside the scope of a small exact-inference benchmark.

The research contribution should be translating observations and stated behavioral assumptions into correct distributions and decisions. Agreement with a professional player's move or a solver's unexplained action label is a different target.

## 1. Candidate inventory and access decisions

| Source | Contents and format | Access and rights evidence | Project decision |
|---|---|---|---|
| [PokerBench dataset](https://huggingface.co/datasets/RZ412/PokerBench), [authors' repository](https://github.com/pokerllm/pokerbench) | NL decision prompts and action answers; structured pre/post-flop CSV fields documented by authors | Public viewer; card labels dataset Apache-2.0. No account gate observed on card. File downloading not verified in this run | High-priority source of scenarios; labels are auxiliary strategic references, not probability distributions |
| [PHH dataset](https://github.com/uoftcprg/phh-dataset), [specification](https://phh.readthedocs.io/en/stable/) | Machine-readable TOML hand histories across several poker variants | Repository displays MIT. Public repository readable. Original constituent sources retain provenance considerations | Preferred replayable poker position source; select small individual files rather than archives |
| [Tenhou official log page](https://tenhou.net/sc/raw/) | Indexes of games and links to replays; not a ready-made decision/answer table | Official page prohibits redistribution of logs and indexes and restricts applications; general-mahjong application requests should be directed to operator | Not an unconditional download-and-redistribute benchmark source; do not scrape for this project now |
| [Tenhou MJAI processed release](https://huggingface.co/datasets/1nfrared218/tenhou-mjai-riichi-training), [upstream converter](https://github.com/NikkeTryHard/tenhou-to-mjai) | Per-match NPZ samples inside TAR shards, public histories, private hand counts, legal and observed actions | Card claims CC BY 4.0 through upstream but explicitly assigns users responsibility for source terms. Viewer currently reports processing error | Potential engineering reference; upstream permission unresolved, no shards downloaded |
| [MahjongLM](https://huggingface.co/datasets/mitsutani/mahjonglm-dataset) | Tokenized game views, viewer seat and token IDs | Access requires login and acceptance/sharing of HF information; custom source-data terms | Excluded under user's no-login/no-conditions requirement |
| [MahjongRepository/mahjong](https://github.com/MahjongRepository/mahjong) | Riichi scoring, winning-hand validation, shanten library | MIT code; public | Useful oracle component and generator helper, not a released corpus of its validation replays |
| [Mortal](https://github.com/Equim-chan/Mortal) | Riichi engine/agent implementation | Public code; inspect component and checkpoint licenses before adoption | Optional approximate baseline; policy outputs are not exact posterior or optimality certificates |
| [RLCard game definitions](https://rlcard.org/games.html) | Poker and mahjong simulation environments; Leduc documented | Public documentation | Useful small poker control. Do not assume its mahjong environment implements Japanese riichi |

### PokerBench: what is actually usable

The authors document both language prompts and structured columns, including hero cards, position, previous actions, board, pot and available decisions. The HF card shows train size around 563k rows and an action-valued `output`. These are suitable for selecting decision states and consistent language templates. Prefer structured fields over reverse-parsing the prose.

A single action answer does not provide an opponent range, strategy likelihood, action-value vector or equilibrium mixed strategy. Verify actual CSV completeness before implementing extraction; this survey inspected documentation and viewer, not the full files. Published test items may be contaminated for contemporary LLMs. Construct new parameterized problems and keep original labels out of prompts. Source: [authors' schema](https://github.com/pokerllm/pokerbench), [HF card](https://huggingface.co/datasets/RZ412/PokerBench).

### PHH: what is actually usable

The repository includes Pluribus histories and mixed-variant historical/tournament material; large ACPC portions are explicitly excluded from GitHub and linked elsewhere. Select Texas Hold'em only: the specification identifies `NT` and `FT`; `NS` is short-deck and must not be silently mixed in. PHH provides starting configuration and ordered actions; reconstruct each decision prefix rather than exposing the entire hand. Unknown private cards must remain unknown.

Logs record outcomes and actions, not counterfactual action utilities. Neither one observed action nor the final winner determines the best decision. Source: [dataset](https://github.com/uoftcprg/phh-dataset), [required fields and variant codes](https://phh.readthedocs.io/en/stable/required.html).

### Mahjong sources: access is not permission

Tenhou's official page explicitly disallows redistribution of replay files and replay indexes. It also limits uses outside services requiring Tenhou play and directs general-mahjong applications to its operator. This matters to publishing a dataset, independently of whether an individual URL works. The processed MJAI release advertises a permissive license but itself calls for checking original-source terms. This report does not establish that the uploader received additional authorization. Avoid redistributing either raw or derived Tenhou positions until that is clarified; this is an evidence boundary, not a legal determination. Sources: [official restrictions](https://tenhou.net/sc/raw/), [derived release license section](https://huggingface.co/datasets/1nfrared218/tenhou-mjai-riichi-training#license-and-attribution).

The MJAI card describes per-match metadata, 34-type private hand counts and red-five counts, public action histories, current trigger, legal actions and an observed expert action. It currently has training data only. If eventually authorized, split by whole match, not by adjacent decisions. The observed action supports imitation evaluation; it is not an exact strategic gold label. Source: [schema and processing](https://huggingface.co/datasets/1nfrared218/tenhou-mjai-riichi-training).

## 2. Poker questions that fit the proposal

### P1. Card removal and showdown distribution

Input: a valid turn position, hero cards, board, and a small explicit weighted opponent range. Ask for win/tie/loss probabilities after the river. Enumerate every legal opponent combination and remaining river, with no replacement. With both hands fixed at turn there are 44 possible river cards. Count ties separately; equity is P(win) + P(tie)/2 for heads-up split pots.

This tests conditional sampling, duplicate-card exclusion, weighting and marginalization. Use PHH/PokerBench as position seeds, but recompute gold independently. Increase difficulty using more opponent combinations, earlier streets and multiple opponents. For a fixed pair of hands on the flop, there are C(45,2)=990 unordered turn/river completions when no intervening action depends on order. Multiway and ordered-action problems require their own accounting.

### P2. Infer a bluff after a bet

Provide a prior over explicit opponent hands and a bet likelihood for each. Example: bluff prior 1/4, bet likelihood 4/5 for a bluff and 2/5 for value. After observing a bet:

`P(bluff | bet) = (1/4 × 4/5) / (1/4 × 4/5 + 3/4 × 2/5) = 2/5`.

Ask for the posterior and a river call/fold decision. If pot P excludes the opponent's current bet B, calling costs B, and ties are impossible, incremental call EV relative to folding is `p(P+B) − (1−p)B`. Threshold: `p > B/(P+2B)`. Define the pot convention in every item.

The quoted fractions are an authored example, not an estimate of a real player's strategy. This family directly measures strategic conditioning and admits exact rational gold. Change only the likelihoods to create paired non-adversarial and bluffing opponents.

### P3. Infer opponent type from a short history

Give two or three policy types, type priors, and explicit likelihoods of a short observed sequence. Infer type and hidden-card posteriors, then the best current action. State whether hands are redealt independently and whether type persists. Avoid claiming that actions alone reveal bluff frequency without a model of private cards and selection.

### P4. Bounded bet/check planning

Use a fixed river board, finite opponent range, two candidate bet sizes and supplied fold/call response probabilities. Calculate each action's expected payoff and regret. A one-step response tree is feasible for WebPPL exact enumeration. This evaluates bounded decision-making under a specified policy, not unrestricted GTO poker.

### Poker implementation boundary

A hand-ranking library can be shared infrastructure across Python and WebPPL conditions, but must not expose precomputed equity or decisions to only one arm. If the goal includes implementing hand evaluation, score that separately: otherwise evaluator bugs can dominate probabilistic-modeling errors.

## 3. Mahjong questions that fit the proposal

Use four-player Japanese riichi with an explicit rules configuration: red fives, open tanyao, furiten, scoring options and wall conventions. Distinguish 34 tile types from 136 physical copies.

### M1. Next-draw and short-horizon improvement

Create a valid concealed hand, public exposed tiles and a declared exchangeable unseen-pool model. Supply or independently determine winning/improving types. If N unseen physical tiles contain K eligible copies, next-draw probability is K/N. Under a simplified process taking two draws without replacement and no intervening observations, at-least-one probability is `1 − C(N−K,2)/C(N,2)`.

Example: N=40 and K=6 yields 3/20 for one draw and 73/260 for two. This is a simplified specified process; ordinary play includes opponents drawing and discarding, calls and changing information. Do not describe a two-draw toy as exact full-game winning probability.

### M2. Compare discards by bounded utility

Generate a valid 14-tile position. For each legal discard, compute a distribution over the next one or two own draws under the declared model. Utility might be reaching tenpai or completing a legal winning hand. Report all maximizers and regret, not one arbitrarily chosen tied discard. Shanten or ukeire alone is not full-game expected score.

Use the MIT mahjong library to check hand structure/shanten and an independently implemented combinatorial draw calculation for probabilities. Its stated validation history does not mean that the corresponding Tenhou corpus is included or freely licensed. Source: [library](https://github.com/MahjongRepository/mahjong).

### M3. Defense with a finite hidden-hand hypothesis set

Supply a small collection of physically valid opponent hands, prior weights and explicit probabilities of the observed riichi/discard history under each. Ask for the posterior probability that candidate tile x deals in, with furiten and yaku rules enforced. This is a tractable Bayesian defense task.

An observed riichi declaration alone does not supply the prior over tenpai hands. Discard frequencies from logs do not automatically establish a calibrated likelihood model. A full hidden-hand enumeration is much larger than this finite-hypothesis benchmark.

### M4. Push/fold under specified terminal outcomes

Provide a posterior over opponent states and exact bounded outcome utilities for pushing versus folding. Ask for expected score and best action. If rank utility rather than points is used, specify it explicitly. A score calculator validates terminal payments; it cannot by itself calculate action values.

## 4. Dataset-to-benchmark construction contract

Each item should contain: source identifier and revision; rule configuration; decision prefix; hero observation; hidden-state support; prior; opponent policy; available actions; horizon; payoff convention; requested probability bins; exact Python answer; and provenance category (original synthetic, permission-cleared transformed source, or restricted internal-only).

The reference computes `P(h | o) ∝ P(o | h)P(h)` and `Q(a)=Σ_h P(h | o)Σ_z P(z | h,a)u(a,h,z)`. Normalize after excluding impossible states. Publicly specify the model; never use the hidden true continuation to define an unfair posterior.

For poker, remove future board cards and opponent private cards unavailable at the decision. For mahjong, remove opponents' hands, future draws, dead-wall contents and unrevealed indicators. Remove expert moves, solver labels and realized rewards from the prompt. Keep full logs only in an authorized offline reconstruction layer.

Gold checks: probability mass sums to one; exact fractions for small cases; illegal card/tile combinations rejected; suit permutation invariance in poker; tile-copy conservation in mahjong; independently enumerated tiny states; fixed terminal payoff tests. Suit permutations and parameter variants of one seed remain in one split. Divide by source hand/match and scenario family to prevent leakage.

Report TV distance on aligned outcome distributions, decision regret under the stated model, execution failures, and inference timeout separately. A scalar win probability alone is not a full-distribution TV evaluation. Exact inference needs complete finite enumeration, not a silently truncated run. Approximate answers need a separate error estimate. Match information and output requirements across direct, WebPPL and Python arms; include repair calls and inference runtime in cost.

## 5. Practical selection

Primary set: poker river posterior/EV and turn equity tasks. Secondary set: synthetic mahjong next-draw/discard and finite-hypothesis defense tasks. These expose without-replacement sampling, observation conditioning, opponent behavior and utility selection while keeping gold enumerable.

Use PokerBench action agreement only as an additional external metric. Use PHH for realistic observation prefixes. Defer unrestricted six-player preflop strategy and full four-player mahjong planning: neither a public log nor an agent checkpoint provides the exact answer required by this proposal.

This approach can produce several dozen carefully reviewed items without downloading massive corpora or training a policy. Original synthetic items also make publication and contamination control easier, provided their realism and rule validity are reviewed.

## 6. Download and inspection record

Public source pages above were inspected through web browsing. Shell HTTP transfer failed in the sandbox (curl exit 6); a subsequent permitted GitHub API attempt produced a non-JSON response. Therefore **no successfully validated raw dataset sample is claimed or included**. No login, purchase, credential use or large archive download was attempted. The `samples/` directory is reserved for later verified samples; empty/failed transfer artifacts should not be treated as data.

Consequently this is a documentation-grounded feasibility report, not an empirical dataset-quality audit. Still pending: file-level schemas, byte sizes, checksums, missing-field rates, fraction of replayable Hold'em positions and independent rule verification. These limitations do not change the distinction between action labels and model-based probability gold.
