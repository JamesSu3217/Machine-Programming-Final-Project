# Claude Sonnet 5.5 · Final 24 · WebPPL prompt comparison

The same 24 questions across 12 positions were sampled once per condition via the Anthropic Messages API. Off used between_tools with medium effort and a 16,000-token output cap. On used adaptive thinking with a 64,000-token cap. Enhanced adds five WebPPL programming guidelines to Original. Both WebPPL conditions allow two repairs after execution failures. Scores use absolute error ≤ max(0.0005, 0.02 × target). Missing answers fail.

## Accuracy and usage

Thinking tokens are included in output. Totals include all repair calls.

| Setting | Method | First | Final | Accuracy | Input | Output | Thinking | Total | Mean | Repairs |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | Direct | 20/24 | 20/24 | 83.3% | 12,210 | 33,079 | 0 | 45,289 | 1,887.0 | 0 |
| Off | Original WebPPL | 22/24 | 22/24 | 91.7% | 24,666 | 13,115 | 0 | 37,781 | 1,574.2 | 0 |
| Off | Enhanced WebPPL | 22/24 | 22/24 | 91.7% | 28,170 | 14,247 | 0 | 42,417 | 1,767.4 | 0 |
| On | Direct | 23/24 | 23/24 | 95.8% | 12,234 | 74,830 | 55,430 | 87,064 | 3,627.7 | 0 |
| On | Original WebPPL | 21/24 | 21/24 | 87.5% | 24,690 | 16,766 | 919 | 41,456 | 1,727.3 | 0 |
| On | Enhanced WebPPL | 22/24 | 22/24 | 91.7% | 28,194 | 17,514 | 1,970 | 45,708 | 1,904.5 | 0 |

## Enhanced compared with each baseline

| Setting | Baseline | Accuracy change (pp) | Token change | Gained cases | Lost cases |
|---|---|---:|---:|---|---|
| Off | Direct | +8.3 | -6.3% | F24_joint_J40_mixed, F24_joint_J41_mixed, F24_joint_J50_mixed | F24_T2_S1_private_hand |
| Off | Original WebPPL | +0.0 | +12.3% | F24_T1_S1_private_hand | F24_joint_J51_mixed |
| On | Direct | -4.2 | -47.5% | F24_T2_S1_adversarial | F24_T1_S1_private_hand, F24_T2_S1_private_hand |
| On | Original WebPPL | +4.2 | +10.3% | F24_joint_J40_mixed | None |

Enhanced used 88,125 tokens across both settings. All six conditions together used 299,715 tokens.

## Accuracy by tier

| Tier | Off Direct | Off Original | Off Enhanced | On Direct | On Original | On Enhanced |
|---|---:|---:|---:|---:|---:|---:|
| T1 | 3/3 | 2/3 | 3/3 | 3/3 | 2/3 | 2/3 |
| T2 | 3/3 | 2/3 | 2/3 | 2/3 | 2/3 | 2/3 |
| T3 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| T4 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| joint | 2/6 | 6/6 | 5/6 | 6/6 | 5/6 | 6/6 |

## Per-question predictions

Values are rounded for display. A cross marks a failed answer.

| Question | Target | Off Direct | Off Original | Off Enhanced | On Direct | On Original | On Enhanced |
|---|---:|---:|---:|---:|---:|
| F24_T1_S1_nonadversarial | 0.196245 | 0.196240 | 0.196245 | 0.196245 | 0.196245 | 0.196245 | 0.196245 |
| F24_T1_S1_adversarial | 0.448692 | 0.448690 | 0.448692 | 0.448692 | 0.448690 | 0.448692 | 0.448692 |
| F24_T1_S1_private_hand | 0.449533 | 0.449500 | 0.196245 ✗ | 0.449533 | 0.449500 | 0.196245 ✗ | 0.196245 ✗ |
| F24_T2_S1_nonadversarial | 0.372095 | 0.371180 | 0.372095 | 0.372095 | 0.372100 | 0.372095 | 0.372095 |
| F24_T2_S1_adversarial | 0.663903 | 0.663900 | 0.663903 | 0.663903 | 0.766070 ✗ | 0.663903 | 0.663903 |
| F24_T2_S1_private_hand | 0.631887 | 0.631900 | 0.372095 ✗ | 0.372095 ✗ | 0.631900 | 0.372095 ✗ | 0.372095 ✗ |
| F24_T3_SEQ1_nonadversarial | 0.517747 | 0.517700 | 0.517747 | 0.517747 | 0.517747 | 0.517747 | 0.517747 |
| F24_T3_SEQ1_adversarial | 0.724296 | 0.724300 | 0.724296 | 0.724296 | 0.724300 | 0.724296 | 0.724296 |
| F24_T3_SEQ1_private_hand | 0.743082 | 0.743080 | 0.743082 | 0.743082 | 0.743100 | 0.743082 | 0.743082 |
| F24_T3_SEQ2_nonadversarial | 0.196245 | 0.196250 | 0.196245 | 0.196245 | 0.196245 | 0.196245 | 0.196245 |
| F24_T3_SEQ2_adversarial | 0.567108 | 0.567100 | 0.567108 | 0.567108 | 0.567100 | 0.567108 | 0.567108 |
| F24_T3_SEQ2_private_hand | 0.470702 | 0.470700 | 0.470702 | 0.470702 | 0.470700 | 0.470702 | 0.470702 |
| F24_T4_H1_0 | 0.577209 | 0.577200 | 0.577209 | 0.577209 | 0.577200 | 0.577209 | 0.577209 |
| F24_T4_H1_1 | 0.338477 | 0.338500 | 0.338477 | 0.338477 | 0.338500 | 0.338477 | 0.338477 |
| F24_T4_H2_0 | 0.523546 | 0.523600 | 0.523546 | 0.523546 | 0.523500 | 0.523546 | 0.523546 |
| F24_T4_H2_1 | 0.304935 | 0.304900 | 0.304935 | 0.304935 | 0.304900 | 0.304935 | 0.304935 |
| F24_T4_H3_0 | 0.567025 | 0.567000 | 0.567025 | 0.567025 | 0.567000 | 0.567025 | 0.567025 |
| F24_T4_H3_1 | 0.356149 | 0.356200 | 0.356149 | 0.356149 | 0.356100 | 0.356149 | 0.356149 |
| F24_joint_J30_mixed | 0.447604 | 0.454200 | 0.447604 | 0.447604 | 0.447600 | 0.447604 | 0.447604 |
| F24_joint_J31_mixed | 0.712662 | 0.712700 | 0.712662 | 0.712662 | 0.712700 | 0.712662 | 0.712662 |
| F24_joint_J40_mixed | 0.562774 | 0.350000 ✗ | 0.562774 | 0.562774 | 0.562800 | 0.181143 ✗ | 0.562774 |
| F24_joint_J41_mixed | 0.383608 | 0.511000 ✗ | 0.383608 | 0.383608 | 0.383600 | 0.383608 | 0.383608 |
| F24_joint_J50_mixed | 0.331635 | 0.367600 ✗ | 0.331635 | 0.331635 | 0.331600 | 0.331635 | 0.331635 |
| F24_joint_J51_mixed | 0.790898 | 0.840000 ✗ | 0.790898 | 0.587314 ✗ | 0.790900 | 0.790898 | 0.790898 |

The small sample, shared positions, and different output limits constrain interpretation. The observed differences describe this run.

## Interpretation and diagnostics

Enhanced scored 22/24 under both settings. Relative to Original, it exchanged one success for one failure with thinking off and gained one success with thinking on. The extra guidelines added 146 input tokens per question. None of the 96 WebPPL programs required execution repair. The 48 new calls ended normally. Adaptive thinking produced positive thinking-token usage on four Enhanced questions.

Three Enhanced failures involved private-hand cases (T2 in both settings and T1 with thinking on). The programs used the observer’s dice to determine the bidder’s emission probability. The remaining failure, J51 with thinking off, sampled three hidden dice where the problem specified five. In independent offline checks, correcting the hand for bid likelihood while keeping the total count accurate, or fixing the hidden dice count, recovered all four reference values. The reported scores retain the original predictions.

Original WebPPL with thinking off achieved the same accuracy as both Enhanced settings at the lowest total token count. Direct with thinking on achieved the highest observed accuracy. With only one sample per condition, a one-question gain does not establish a consistent prompt benefit.
