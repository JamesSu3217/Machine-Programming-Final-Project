# Poker and Mahjong benchmark feasibility

Prepared for Fengyu Jiang and the Machine Programming project team on December 2, 2026.

**Recommendation: proceed with a small poker benchmark built from bounded river decisions and explicitly stated opponent policies. Keep Mahjong as a secondary probability task until the group has a defensible opponent model and a validated rules pipeline.** The local data are sufficient to start; collecting more games is not the immediate bottleneck.

The project asks whether an LLM should answer directly or generate a WebPPL model. A usable benchmark item therefore needs an observable state, explicit assumptions about hidden information, a precise question, and a reference distribution or expected utility. A recorded move or solver action label alone does not supply all of these.

## What the local data support

The measurements below come from [the reproducible audit](results/dataset_audit.json), covering all downloaded PokerBench CSVs, both test JSONs, all local PHH files, and all collected Tenhou replays. PokerBench training JSONs were not audited.

| Source | Verified local contents | Best use | Missing ingredient |
| --- | --- | --- | --- |
| PokerBench | 1,000 preflop and 10,000 postflop test rows; 63,200 preflop and 500,000 postflop training CSV rows | Quickly obtain structured card situations and a separate action-label baseline | Explicit opponent range and policy, reference probabilities, and per-action expected utilities |
| PHH | 10,088 parseable hands across 11 variants; 10,012 are no-limit Hold'em | Reconstruct natural decision points from game histories | A state replay adapter and a stipulated or estimated opponent model |
| PHH Pluribus subset | 10,000 hands; all include both hole cards for all seats; 2,748 reach a five-card board | A manageable source for future Hold'em scenarios | Player-view masking; recorded actions are not optimality labels |
| Tenhou | 13 replays, 126 rounds, 111 win events and 16 drawn-round events; all file hashes and initial deals checked | Extract visible tile counts and constrained decision states | Strategic assumptions, full rules handling, and publication-use review |

Tenhou win events plus draw events can exceed round count because a round may have multiple winners. The 13-game sample comes from one hour of Phoenix-table play and is not a population sample. No extra data were downloaded during this study.

## Data handling issues to fix before evaluation

1. **Hide future board cards.** All 4,732 non-river postflop test rows have a populated river field. Use `evaluation_at` to exclude the turn at the flop, and exclude the river at both earlier streets. Do not pass the full CSV row to a model.
2. **Do not join CSV and JSON by row number.** Their initial scenarios differ. For example, the first postflop CSV row is an 8h8c river situation, while the first JSON prompt is a Kh3h turn situation. Use one representation consistently or establish a verified state-based join. Positional label differences do not establish label errors.
3. **Deduplicate after masking future fields.** With future board fields removed, the postflop test set has two repeated input rows, with no conflicting labels in those groups. There are 10 preflop training rows and 227 postflop training rows matching test inputs under the audit's exact field comparison. These counts are matching training rows, not necessarily distinct overlapping scenarios. This comparison does not normalize suit permutations or equivalent action wording.
4. **Normalize actions explicitly.** Some preflop CSV raise labels are amounts such as `3.0bb`; JSON labels can use different wording. Keep action type and size separate. Do not interpret every numeric label as a distinct action category.
5. **Mask replay information by seat and time.** PHH and Tenhou contain private information for multiple players. Opponents' hole cards, later draws, future actions, and Tenhou shuffle seeds must stay out of player-facing prompts. PHH parsing here verifies TOML and inventories events; it is not a full legal-state replay check.

The audit found no malformed or duplicate visible cards in the PokerBench test positions. That check does not establish that every original solver label is strategically correct.

## Candidate questions and scope decisions

| Task family | Input and question | Reference method | Decision |
| --- | --- | --- | --- |
| Poker river posterior | Hero cards, board, finite opponent range, prior and bet likelihoods; infer win/tie/loss after observing a bet | Enumerate compatible hands, condition on the action, normalize | Implement first |
| Poker call or fold | Same posterior plus pot and call cost; select maximum expected utility | Exact weighted payoff calculation | Implement with the posterior task |
| Poker turn uncertainty | Add one unknown river card to the finite opponent range | Enumerate range × remaining cards without replacement | Next difficulty tier after the river pilot |
| Poker unrestricted play | Arbitrary multiway state, unrestricted betting and implicit opponent strategy | Requires substantially more game solving or carefully defined approximations | Defer |
| Mahjong discard efficiency | Closed hand and visible tiles; choose a discard maximizing next-draw shape-completion probability | Enumerate legal discard types and remaining tile copies | Feasible as a simplified probability task |
| Mahjong defensive discard | Explicit finite hypotheses for an opponent's hidden hand and policy; minimize deal-in risk or expected loss | Weighted enumeration with legal waits, furiten and payoff handling | Design next if Mahjong stays in scope |
| Mahjong unrestricted best move | Full riichi position with calls, scoring, defense and unknown strategies | Large state space and an underspecified target without an opponent model | Defer |

For the finite poker task, a river state has at most `C(45, 2) = 990` opponent hole-card combinations once hero's two cards and the five board cards are excluded. A finite range of eight hands is an especially cheap first probe. With a complete turn board and eight compatible opponent hands, there are at most `8 × 44 = 352` hand–river combinations before additional restrictions. These counts describe a single opponent and a specified model, not the complexity of solving unrestricted poker.

## Executed pilot results

The study generated **six poker questions and three Mahjong questions**, with source locations and assumptions in [pilot_tasks.json](results/pilot_tasks.json). Separate [model inputs](results/model_inputs.jsonl) omit aggregate gold answers. These nine questions are development probes, not a final test set.

### Poker belief and decision probes

Three different PokerBench river card configurations were reused in new synthetic heads-up decisions. The original betting histories and original action labels were not reused. Each new question stipulates eight equally likely opponent hands, four beating hero and four losing to hero, together with a bet probability for each hand.

For the first configuration, hero holds **8h 8c** on **Ks 7h 2d Jc 7c**. The pot is 100 before the opponent bets 50. Strong hypotheses bet with probability 4/5; weak hypotheses bet with probability 1/20 or 3/5 depending on the policy condition.

| Opponent policy | Posterior probability hero wins | Incremental expected value of calling | Best action |
| --- | --- | --- | --- |
| Rare bluff | 1/17, about 5.88% | −650/17, about −38.24 chips | Fold |
| Frequent bluff | 3/7, about 42.86% | 250/7, about +35.71 chips | Call |

For a pre-bet pot `P` and bet/call amount `B`, the reference uses `EV(call) = p(win) × (P+B) + p(tie) × P/2 − p(lose) × B`, with `EV(fold)=0`. Previous contributions are sunk. This is the crucial modeling test: a change in action likelihood changes the posterior and can change the decision.

All three card configurations show this flip. Their bet amounts are 50, 40 and 60. They share the same prior and likelihood pattern, so they are three paired scenario instances rather than six independent reasoning patterns. A real benchmark should vary priors, range size, ties, bet size, and action likelihoods, including cases near the call/fold boundary.

### Mahjong structural probes

The parser extracted three closed, non-riichi player states before any meld in their respective rounds. For each discard it enumerates remaining tile types that complete a hand shape. Under the stated uniform model over unseen physical tiles:

| Probe | Optimal discard types | Exact best probability |
| --- | --- | --- |
| Mahjong 1 | 5s | 4/107, about 3.74% |
| Mahjong 2 | 4m or 6m | 7/82, about 8.54% |
| Mahjong 3 | Red dragon | 1/9, about 11.11% |

Here `m`, `p` and `s` mean characters, dots and bamboo. The shape checker handles four melds plus a pair, seven distinct pairs, and thirteen orphans. It ignores yaku, scoring, furiten, opponent behavior, and calls or observations before the next personal draw. Red fives are ordinary fives for this shape calculation.

These are **shape-completion probabilities, not legal winning probabilities or optimal full-game decisions**. They establish a tractable data-to-question route, but do not yet fulfill the proposal's strategic-opponent requirement for Mahjong.

### Validation and its limits

All nine WebPPL references executed successfully using **WebPPL 0.9.15** and agreed with the Python references at absolute tolerance `1e-10`. The largest observed numerical discrepancy was below `3e-14`. See [execution results](results/webppl_verification.json).

Python uses rational arithmetic for probability and utility labels. Two poker evaluation routes—best of all five-card subsets and direct seven-card evaluation—agreed on 2,970 opponent holdings. Posterior probabilities were also checked by enumerating equally likely microstates. Mahjong probabilities were checked both by physical-tile enumeration and remaining-copy counts; hand-shape checks have a small set of known fixtures.

The WebPPL probes receive showdown outcomes or structural wait sets as helper data. Agreement therefore validates the probabilistic calculations, not an independent WebPPL implementation of poker ranking or Mahjong rules. The Mahjong shape checker still merits comparison with an established library before producing a larger benchmark. All experimental conditions must receive the same helper information.

The Python pilot completed in under one second on this machine; that excludes the full dataset audit. WebPPL reference timings, including Node startup, are recorded separately. **No LLMs were evaluated**, so these results establish executable references, not that formalization improves model accuracy or that the questions are sufficiently difficult.

## The next experiment

1. **Agree on the bounded task.** Propose “infer hidden hands and choose call/fold under an explicit opponent policy” as the first poker deliverable. Treat the existing Mahjong probes as secondary until a finite defensive-discard model is specified.
2. **Expand to 12 poker scenarios with two policy variants each.** Vary priors, range sizes and pot odds; include ties and near-boundary choices. Keep every variant of one underlying scenario in the same split. Use eight scenarios for development and four held out for the pilot. Twenty-four questions are enough to test the pipeline, not to make strong statistical claims.
3. **Run a small controlled comparison.** Choose one model, then compare direct JSON answers, generated WebPPL, and generated Python on identical inputs and helper tables. First run without repair; record a separate condition with one execution-error repair if desired. Fix model version, sampling settings and budgets. Capture prompts, outputs, errors, tokens and latency.
4. **Score the actual research question.** Report execution success separately from probability accuracy. Use total variation distance on win/tie/loss, decision accuracy, and regret computed from the exact utilities. Report invalid distributions separately. For the simplified Mahjong task, score per-discard completion probability and optimal-discard agreement; do not call probability regret a full-game score regret.
5. **Use a feasibility gate before scaling.** Require every gold program to terminate within a chosen bound, pass cross-checks, and have an unambiguous input specification. If all model conditions solve everything, add modeling difficulty; if they all fail, inspect whether the cause is the task wording, rule implementation, or probabilistic reasoning. Reserve evaluation examples before tuning prompts.

The immediate group update can be: “The data are usable, and nine simplified references run in both Python and WebPPL. Poker supports a concrete hidden-hand/bluffing pilot. Mahjong supports exact tile-probability probes, but strategic evaluation needs further modeling. The next deliverable is a small controlled model comparison, not more bulk data collection.”

## Sources and reproducibility

- Local proposal: [final_proposal.md](../final_proposal.md).
- Dataset schema and files: [PokerBench](https://huggingface.co/datasets/RZ412/PokerBench).
- Hand-history source: [PHH dataset](https://github.com/uoftcprg/phh-dataset) and [required format fields](https://phh.readthedocs.io/en/stable/required.html).
- Replay source and restrictions: [Tenhou official archive](https://tenhou.net/sc/raw/). Its rules prohibit redistributing replay files and indexes and request contact for general Mahjong applications; do not assume the local pilot establishes permission to publish a derived dataset.
- Exact finite-program inference: [WebPPL enumeration documentation](https://webppl.readthedocs.io/en/master/inference/methods.html).
- Reproduction commands and artifact descriptions: [README.md](README.md).
