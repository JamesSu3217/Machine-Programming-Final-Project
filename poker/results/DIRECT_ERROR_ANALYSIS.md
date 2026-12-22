# Why the Texas Hold’em results reversed between 3a and 3b

**With thinking off, Direct led by 8.9 percentage points on the one-bet task. WebPPL led by 14.1 points on the two-round task after repairs.** Two observations help explain the reversal. Direct accuracy fell more sharply across the two datasets. On the two-round task, repairs also recovered enough failed programs to turn a small first-attempt deficit into a lead.

The retrospective review found evidence that models sometimes stated a sound probability rule and still returned the wrong numbers. The evidence for a specific arithmetic mistake is narrower. **Of 28 Direct misses in 3b with thinking off, three showed a checkable arithmetic error and 14 more described a rule that worked when reapplied to the supplied data.** We cannot tell exactly what went wrong in those 14 cases.

## What changed between the tasks?

In [3a](README.md), the opponent bets once on the river. Each of 15 positions has three possible betting policies. In [3b](../STYLES.md), the model observes two actions on each of eight new boards. The opponent’s hidden style either persists across rounds or is drawn independently each round. Both tasks supply candidate hands, prior weights, hand categories and showdown outcomes.

The score measures the accuracy of the win, tie and loss distribution. A valid answer passes when its total variation distance from the reference is at most 0.001. Invalid outputs count as misses. Each pair below compares the same question, model and thinking setting. The gap is final WebPPL accuracy minus Direct accuracy in percentage points.

| Task | Thinking | Direct | WebPPL first | WebPPL final | Gap |
|---|---|---:|---:|---:|---:|
| 3a · One bet | Off | 165/180 (91.7%) | 127/180 (70.6%) | 149/180 (82.8%) | −8.9 |
| 3b · Two rounds | Off | 36/64 (56.3%) | 34/64 (53.1%) | 45/64 (70.3%) | +14.1 |
| 3a · One bet | On | 180/180 (100%) | 158/180 (87.8%) | 178/180 (98.9%) | −1.1 |
| 3b · Two rounds | On | 61/64 (95.3%) | 51/64 (79.7%) | 61/64 (95.3%) | 0.0 |

With thinking off, Direct accuracy fell by 35.4 points across datasets and final WebPPL accuracy fell by 12.5 points. With thinking on, both methods came close to the ceiling. The 3b tie hides three cases unique to each method. See the [panel totals](panels.csv) and [individual scores](cases.csv).

## How repairs changed the result

The [protocol](../PROTOCOL_V3.md) allowed up to two repairs after invalid WebPPL outputs. A valid but numerically wrong result ended the trial. Direct had one attempt. The first-attempt scores compare one generation per method. The final scores compare the full workflows.

| Thinking off | Only WebPPL correct | Only Direct correct | Net WebPPL advantage |
|---|---:|---:|---:|
| 3a · First attempt | 5 | 43 | −38 |
| 3a · After repairs | 9 | 25 | −16 |
| 3b · First attempt | 17 | 19 | −2 |
| 3b · After repairs | 19 | 10 | +9 |

**In 3b, nine of the 11 recoveries were on questions Direct already answered correctly.** Those repairs turned losses into ties. The other two turned joint failures into WebPPL wins. Most of the questions where WebPPL ultimately beat Direct were already correct on its first try. In 3a, even 22 recoveries left WebPPL 16 answers behind.

The [per-model results](summary.csv) also show why the aggregate needs context. In 3b with thinking off, GPT gained 13 correct answers with final WebPPL, GLM gained six, Claude tied and DeepSeek lost ten. DeepSeek accounted for all ten Direct-only successes in 3b and 19 of 25 in 3a. The direction of the comparison depends on which models are included.

## What the Direct replies showed

The review covered every incorrect or invalid Direct reply across the 488 evaluation pairs. Each received one primary classification. Invalid distributions took precedence. Multiple independently visible mistakes went into the mixed category. Small rounding differences that could not explain a miss did not qualify as material arithmetic errors.

| Primary finding | 3a off | 3a on | 3b off | 3b on |
|---|---:|---:|---:|---:|
| Checkable arithmetic or counting error with a sound setup | 2 | 0 | 3 | 1 |
| Sound rule with missing or ambiguous calculation steps | 2 | 0 | 14 | 0 |
| Wrong derived betting rate with unclear origin | 0 | 0 | 2 | 2 |
| Changed supplied hand data | 5 | 0 | 1 | 0 |
| Applied the wrong probability rule | 2 | 0 | 3 | 0 |
| Multiple identifiable errors | 1 | 0 | 1 | 0 |
| Invalid distribution | 1 | 0 | 3 | 0 |
| Insufficient or conflicting explanation | 2 | 0 | 1 | 0 |
| **Total Direct misses** | **15** | **0** | **28** | **3** |

The first two rows account for **4 of 15 misses in 3a** and **17 of 28 in 3b** with thinking off. On those 17 matched 3b questions, WebPPL passed 13 on the first attempt and 14 after repairs. Among the 14 final passes, two corresponded to checkable arithmetic errors and 12 to explanations with gaps. The 17 selected Direct misses are a different group from the 17 first-attempt WebPPL-only successes in the previous table. They overlap on 13 questions.

### What the reconstruction established

For the 14 incomplete 3b calculations, the reviewer transcribed the stated rules, applied them to the original hands and weights, and recomputed the distribution. All 14 passed. The reconstruction supplied missing table lookups and aggregation steps. One borderline case, GPT on S02 independent, left multiplication of the two action likelihoods implicit. GPT supplied 13 of these 14 replies. GLM supplied all three cases with directly checkable arithmetic errors.

Twelve of the 14 replies gave unnormalized outcome totals. Dividing those totals by their sum reproduced the reported win probability within 0.00005 in all 12, and all 12 distributions still failed. **The discrepancy was already present before the final division.** A dropped hand, a misread weight, an arithmetic slip or a departure from the stated rule could each explain an incorrect total.

### Three examples with thinking off

| Case | Evidence in the Direct reply | What it supports |
|---|---|---|
| GLM · S06 persistent | For the first hand, GLM evaluated `2 × (2 × 0.0095 + 0.3432) / 3` as 0.247467. It equals 0.241467 to six decimals. Similar errors recur across hands. WebPPL passed on its first attempt. | A specific arithmetic mistake is visible despite correct rates and a shared style. |
| GPT · S05 persistent | GPT wrote the shared-style likelihood correctly. Win and loss weights were 8.9702 and 10.4373 in its reply, versus 5.7520 and 8.8106 on recomputation. GPT reported 46.22% to win. WebPPL and the reference gave 39.50%. | The stated rule works. Missing individual terms prevent a more precise diagnosis. |
| GLM · S05 persistent | GLM multiplied two separately averaged betting probabilities and obtained 28.76%, matching the independent-style answer. The shared-style answer is 39.50%. | Executing the wrong dependency assumption exactly would still give the wrong answer. |

For comparison, on P12 random in 3a, GLM correctly recognized that the bet carried no information but summed the ten loss weights to 24 instead of 23. With thinking on in 3b, Claude wrote the correct fraction `200942 / 624547` on S02 independent, then reported 0.32017440 instead of 0.32174040.

## What the team can conclude

The evidence is consistent with external execution helping a model carry out a probability rule it can express. Repair feedback also reduced execution failures. The [prompts](../v3.py) allowed Direct to explain its reasoning and required WebPPL to encode the prior and observations in a program. We observed the replies and program outputs. We cannot establish that both methods formed the same internal model, or separate the effects of explicit modeling, translation, exact enumeration and extra attempts.

The supplement was designed after seeing the original ceiling and deliberately selected boards with substantial changes in the reference probabilities. Boards, hand ranges and evidence all changed. With one initial response per condition, the comparison cannot isolate the effect of complexity or establish run-to-run reliability. A controlled follow-up could hold boards and formulas fixed, vary the number of observations, and match retry budgets.

The advantage is specific to **probability accuracy**. On the same 64 thinking-off 3b trials, Direct yielded 52 correct call-or-fold decisions and final WebPPL yielded 47. Approximate probabilities can still imply the right action, while an invalid program yields no usable decision.

## Audit scope and case index

The audit rechecked the archived prompts and response checksums, rescored recorded outputs under the frozen protocol and independently recomputed the reference distributions. All 488 pairs matched the published pass/fail results. Pilots were excluded. The review used visible explanations of the 46 Direct misses only. A single reviewer classified them retrospectively with prior knowledge of aggregate outcomes and some examples. More detailed explanations make arithmetic mistakes easier to detect. The labels are interpretive, and raw replies remain private.

The index below maps each label to the case identifiers in [cases.csv](cases.csv). Each entry is one Direct miss. The WebPPL column shows whether the matching program passed immediately, passed after feedback, or still missed at the end.

<details>
<summary>All 46 classifications and matched WebPPL outcomes</summary>

| Task | Model | Thinking | Case | Primary finding | WebPPL |
|---|---|---|---|---|---|
| 3a | GLM | Off | P04-omniscient | Changed data | Miss |
| 3a | GPT | Off | P04-private | Sound rule, missing steps | First try |
| 3a | GLM | Off | P06-omniscient | Invalid distribution | Miss |
| 3a | GLM | Off | P07-random | Arithmetic or counting | After repair |
| 3a | GLM | Off | P08-private | Changed data | Miss |
| 3a | GLM | Off | P11-private | Changed data | Miss |
| 3a | GLM | Off | P12-random | Arithmetic or counting | After repair |
| 3a | GLM | Off | P13-omniscient | Wrong rule | First try |
| 3a | GLM | Off | P14-omniscient | Changed data | Miss |
| 3a | GPT | Off | P14-private | Insufficient evidence | First try |
| 3a | GLM | Off | P14-private | Changed data | First try |
| 3a | GLM | Off | P15-omniscient | Multiple errors | Miss |
| 3a | GPT | Off | P16-omniscient | Sound rule, missing steps | First try |
| 3a | GLM | Off | P16-omniscient | Wrong rule | After repair |
| 3a | GPT | Off | P16-private | Insufficient evidence | After repair |
| 3b | GPT | Off | S01-check-independent | Sound rule, missing steps | First try |
| 3b | GPT | On | S01-check-independent | Wrong derived rate | First try |
| 3b | GLM | Off | S01-check-independent | Multiple errors | First try |
| 3b | GPT | Off | S01-check-persistent | Sound rule, missing steps | First try |
| 3b | GLM | Off | S01-check-persistent | Sound rule, missing steps | Miss |
| 3b | Claude | On | S02-check-independent | Arithmetic or counting | First try |
| 3b | GPT | Off | S02-check-independent | Sound rule, missing steps | First try |
| 3b | GLM | Off | S02-check-independent | Changed data | Miss |
| 3b | GPT | Off | S02-check-persistent | Sound rule, missing steps | First try |
| 3b | GLM | Off | S02-check-persistent | Invalid distribution | First try |
| 3b | GPT | Off | S03-check-independent | Wrong derived rate | First try |
| 3b | GPT | Off | S03-check-persistent | Sound rule, missing steps | First try |
| 3b | GLM | Off | S03-check-persistent | Wrong rule | Miss |
| 3b | GPT | Off | S04-check-independent | Sound rule, missing steps | Miss |
| 3b | GLM | Off | S04-check-independent | Invalid distribution | After repair |
| 3b | GPT | Off | S04-check-persistent | Sound rule, missing steps | First try |
| 3b | GLM | Off | S04-check-persistent | Wrong rule | First try |
| 3b | GPT | Off | S05-bet-independent | Sound rule, missing steps | First try |
| 3b | GPT | On | S05-bet-independent | Wrong derived rate | First try |
| 3b | GPT | Off | S05-bet-persistent | Sound rule, missing steps | First try |
| 3b | GLM | Off | S05-bet-persistent | Wrong rule | Miss |
| 3b | GPT | Off | S06-bet-independent | Wrong derived rate | Miss |
| 3b | GLM | Off | S06-bet-independent | Arithmetic or counting | Miss |
| 3b | GPT | Off | S06-bet-persistent | Sound rule, missing steps | After repair |
| 3b | GLM | Off | S06-bet-persistent | Arithmetic or counting | First try |
| 3b | GPT | Off | S07-bet-independent | Sound rule, missing steps | First try |
| 3b | GPT | Off | S07-bet-persistent | Sound rule, missing steps | First try |
| 3b | GLM | Off | S07-bet-persistent | Invalid distribution | Miss |
| 3b | GLM | Off | S08-bet-independent | Arithmetic or counting | First try |
| 3b | GPT | Off | S08-bet-persistent | Sound rule, missing steps | First try |
| 3b | GLM | Off | S08-bet-persistent | Insufficient evidence | Miss |

</details>
