# When did WebPPL help in Texas Hold’em?

**Direct gave more accurate probabilities on the original river questions. WebPPL pulled ahead on the two-street supplement only after execution feedback.** Every net gain on the supplement came with thinking off. Direct still gave more correct betting decisions in both evaluations when failed programs counted as misses.

[Six figures for slides and print](figures/figures.pdf) · [Integration guide](INTEGRATION.md) · [Team comparison](team_comparison.csv) · [Poker settings](summary.csv) · [Paired results](panels.csv)

![Probability accuracy for Direct, first WebPPL and final WebPPL in the two evaluations](figures/01-accuracy.png)

## Design and interpretation

Each question supplies the possible opponent hands, prior weights, hand categories and hero outcomes. The model infers win, tie and loss probabilities after observing betting. Direct returns numbers. Original WebPPL generates a program for exact enumeration. A valid distribution passes if its total variation distance (TVD) from the exact reference is at most 0.001. Invalid answers count as misses. The scorer derives the action from the probabilities and pot odds. This tests conditional inference with hand rankings supplied.

- **Original, P02–P16.** Fifteen boards each have three opponent policies and one observed river bet. The primary evaluation has 45 questions × four models × two thinking settings × two methods, or 720 trials.
- **Exploratory supplement, S01–S08.** Eight fresh boards each have a pair of questions with two observed actions. A single sentence changes whether the hidden style persists or is independently redrawn. The follow-up has 16 questions and 256 trials. It was designed after seeing the original ceiling and selects substantial reference shifts, including four boards requiring an action change.
- **Scope.** One response per condition before any repairs. P01 and S00 are excluded. Each pair shares the question and sample. The two datasets use different boards, ranges and evidence. We can compare methods within either dataset, but the change between them cannot isolate a causal effect of complexity.

## How the methods compare

The gap is final WebPPL accuracy minus Direct accuracy in percentage points. All columns use the denominators in the second column.

| Dataset and thinking | Pairs | Direct | WebPPL first | WebPPL final | Gap [95% interval] |
|---|---:|---:|---:|---:|---:|
| Original, all | 360 | 345 | 285 | 327 | −5.0 [−8.6, −1.4] |
| Original, off | 180 | 165 | 127 | 149 | −8.9 [−15.6, −2.2] |
| Original, on | 180 | 180 | 158 | 178 | −1.1 [−2.8, 0.0] |
| Supplement, all | 128 | 97 | 85 | 106 | +7.0 [+0.8, +13.3] |
| Supplement, off | 64 | 36 | 34 | 45 | +14.1 [+6.3, +21.9] |
| Supplement, on | 64 | 61 | 51 | 61 | 0.0 [−6.3, +6.3] |

The per-setting analysis follows the frozen paired bootstrap. The additional all-model and thinking-group summaries use the same seed 72 and 10,000 percentile draws, resampling whole boards with **all** their variants, models and included settings together. The independent sampling units for these intervals are the 15 or eight boards. With selected boards and one response per condition, treat intervals as descriptive of variation across these boards. They do not measure run-to-run variability. No correction for multiple comparisons was applied.

![Paired method differences by model and thinking setting with board-level intervals](figures/02-models.png)

**One model can change the headline.** In the original, DeepSeek with thinking off lost 19 answers going from Direct to final WebPPL (45 to 26). The overall gap was 18 answers. In the supplement, GPT with thinking off gained 13 (1 to 14), GLM gained six (3 to 9), DeepSeek lost ten (16 to 6) and Claude tied (16 to 16). With thinking on, GPT gained two, Claude and DeepSeek each lost one, and GLM tied. The net nine-answer supplement advantage masks opposing effects.

**Claude’s ceiling eased only slightly.** Claude was correct on all 180 original trials. It missed three of 64 supplementary distributions, all with thinking on, yet made every betting decision correctly. On S02 one Direct answer stated the correct fraction but converted it incorrectly. On S01 and S06 the generated programs used a literal “trips or better” lookup without handling flushes. Treating those unrecognized hands as 50% bets reproduces both errors.

### Does the model track the change in opponent behavior?

| Question group | Pairs | Direct | WebPPL first | WebPPL final |
|---|---:|---:|---:|---:|
| Original · random | 120 | 118 | 103 | 115 |
| Original · private | 120 | 114 | 96 | 110 |
| Original · omniscient | 120 | 113 | 86 | 102 |
| Supplement · redraw | 64 | 49 | 40 | 51 |
| Supplement · persistent | 64 | 48 | 45 | 55 |

On the original, Direct passed all three variants in 107 of 120 board-by-setting comparisons and final WebPPL in 95. On the supplement the nine extra individual passes translated into **one more fully correct style pair** (46/64 versus 45/64). Where the optimal action switched, both decisions were correct on 26/32 pairs for Direct and 25/32 for WebPPL. Where it stayed the same, these counts were 26/32 and 24/32. The data offer limited evidence for a general improvement in recognizing style persistence.

The [breakdowns](breakdown.csv) also show range sizes, turn actions and switch status. Original range size and weighting vary together. Turn action is fixed within each supplementary board. Comparisons of these groups can reflect board composition.

## What feedback bought

![WebPPL answers correct initially, recovered, numerically wrong and invalid](figures/03-repairs.png)

Execution feedback is available only for an invalid WebPPL result, at most twice. Valid wrong programs stop. Direct gets one answer. The first score compares one generation per method. The final score evaluates the entire workflow, including unequal opportunities for feedback.

| WebPPL metric | Original | Supplement |
|---|---:|---:|
| First accuracy | 285/360 (79.2%) | 85/128 (66.4%) |
| Final accuracy | 327/360 (90.8%) | 106/128 (82.8%) |
| First execution success | 298/360 (82.8%) | 91/128 (71.1%) |
| Repair recovery | 42/62 (67.7%) | 21/37 (56.8%) |
| Repair token overhead | 173,668 | 115,414 |
| Feedback calls | 90 | 56 |
| Final valid but wrong | 20 | 7 |
| Final invalid | 13 | 15 |

The first programs trailed Direct in both datasets. Feedback recovered 42 original answers, leaving an 18-answer deficit. In the supplement, feedback recovered 21 and erased a 12-answer deficit. Eight of the 15 invalid final programs on the supplement were from DeepSeek with thinking off. Recovery is an observed change after feedback. There was no independent retry-without-feedback control.

## Can a bettor use the result?

![Decision accuracy on all trials and jointly valid pairs](figures/04-decisions.png)

WebPPL had fewer usable results. On the supplement it missed 18 decisions, comprising 15 invalid outputs and three valid wrong actions. Direct missed 12, comprising three invalid outputs and nine valid wrong actions. Restricting the analysis to the 111 pairs where both methods succeeded reverses the decision ordering. This diagnostic removes many WebPPL failures, so it cannot replace the full comparison.

| Metric | Original Direct | Original WebPPL | Supplement Direct | Supplement WebPPL |
|---|---:|---:|---:|---:|
| Decisions, full denominator | 358/360 | 336/360 | 116/128 | 110/128 |
| Decisions, jointly valid | 345/346 | 336/346 | 105/111 | 108/111 |
| Mean TVD, jointly valid | 0.00559 | 0.02426 | 0.01390 | 0.00872 |
| Mean regret, jointly valid (chips) | 0.120 | 1.296 | 0.577 | 0.313 |

Regret is the expected chip loss relative to the reference-optimal action. Errors far from the call threshold may leave the action unchanged. Invalid outputs have no defined regret.

**Sensitivity to precision.** Under the secondary per-component absolute tolerance of 0.000001, supplementary Direct falls to 75/128 while final WebPPL stays at 106/128. Applying the textbook tolerance to every component gives 100/128 and 106/128. The original final counts are unchanged under both alternatives. Poker’s primary result always uses TVD.

**Reuse checks.** We reversed the input order and separately tripled the first prior weight, recomputing the oracle each time. Of the originally correct WebPPL programs, 326/327 original and 102/106 supplementary passed both checks. One original GLM program used uniform weights. Three supplementary DeepSeek programs embedded the weights by index and a GLM program copied the entire table. These checks diagnose sensitivity to the input and leave all original scores intact.

## Resource use

![Token usage per trial by model, method and thinking setting](figures/05-tokens.png)

WebPPL used 1,003,934 tokens versus 709,872 for Direct on the original (+41.4%). On the supplement it used 445,091 versus 726,019 (−38.7%). The latter saving depends on one setting. GLM with thinking on used 409,440 Direct tokens and 125,472 WebPPL tokens. Removing that setting makes WebPPL slightly more expensive in tokens (+1.0%). Provider tokenizers differ, and feedback is already included. For a budget comparison, price each model separately.

## Team comparison

![Within-task accuracy gaps for Textbook, Liar’s Dice and both poker panels](figures/06-team.png)

GPT with thinking off gained from final WebPPL in every available panel. DeepSeek with thinking off gained on Dice but lost on Textbook and both poker datasets. Thinking-on Textbook scores improved across all four families, while the thinking-on supplementary poker total was tied. These differences argue for reporting method effects by model and task.

The [team table](team_comparison.csv) retains each task’s own accuracy check, sample count and repair policy. Textbook E1 includes repeated harder problems. Dice includes the authors’ 72 matched cases for three models. GLM’s Dice pilot and Mahjong are omitted because the pinned sources lack corresponding full evaluations. Use separate panels and avoid an overall cross-task accuracy.

See the [integration guide](INTEGRATION.md) for data provenance, exact denominators, validation and regeneration.
