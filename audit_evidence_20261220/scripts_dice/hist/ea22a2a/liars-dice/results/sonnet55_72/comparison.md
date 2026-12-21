# Sonnet 5.5 · Liar’s Dice · 72 questions

Anthropic Messages API, one sample per question per condition. WebPPL uses the original prompt, exact enumeration and up to two repairs for execution errors. The numeric tolerance is max(0.0005, 0.02 × target). Missing answers fail. Off uses between_tools with medium effort and a 16,000-token output cap. On uses adaptive thinking with a 64,000-token cap. Thinking tokens are included in output. Usage includes repair calls.

| Setting | Method | First | Final | Accuracy | Input | Output | Thinking | Total | Mean | Repairs |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | Direct | 35/72 | 35/72 | 48.6% | 44,154 | 106,441 | 0 | 150,595 | 2,091.6 | 0 |
| Off | Original WebPPL | 67/72 | 67/72 | 93.1% | 81,534 | 52,166 | 0 | 133,700 | 1,856.9 | 0 |
| On | Direct | 69/72 | 69/72 | 95.8% | 44,226 | 516,565 | 453,553 | 560,791 | 7,788.8 | 0 |
| On | Original WebPPL | 64/72 | 64/72 | 88.9% | 81,606 | 69,213 | 20,919 | 150,819 | 2,094.7 | 0 |

## Paired method differences

| Setting | WebPPL minus Direct (pp) | Token savings | Both pass | Direct only | WebPPL only | Neither |
|---|---:|---:|---:|---:|---:|---:|
| Off | +44.4 | 11.2% | 31 | 4 | 36 | 1 |
| On | -6.9 | 73.1% | 61 | 8 | 3 | 0 |

The complete comparison covers 288 calls and 995,905 tokens. The remaining 36 questions account for 144 calls and 632,740 tokens.

## Cohort results

Each cell shows correct answers and mean total tokens per question.

| Group | Off Direct | Off WebPPL | On Direct | On WebPPL |
|---|---:|---:|---:|---:|
| Final 24 | 20/24 · 1,887 | 22/24 · 1,574 | 23/24 · 3,628 | 21/24 · 1,727 |
| Pilot 12 | 5/12 · 1,889 | 10/12 · 1,845 | 12/12 · 6,893 | 10/12 · 2,005 |
| Remaining 36 | 10/36 · 2,296 | 35/36 · 2,050 | 34/36 · 10,862 | 33/36 · 2,369 |

## Tier results

Each cell shows correct answers and mean total tokens per question.

| Group | Off Direct | Off WebPPL | On Direct | On WebPPL |
|---|---:|---:|---:|---:|
| T1 | 3/3 · 822 | 2/3 · 1,164 | 3/3 · 1,043 | 2/3 · 1,229 |
| T2 | 14/15 · 1,490 | 11/15 · 1,417 | 14/15 · 2,220 | 9/15 · 1,604 |
| T3 | 6/6 · 1,617 | 6/6 · 1,392 | 6/6 · 2,263 | 6/6 · 1,497 |
| T4 | 6/6 · 1,900 | 6/6 · 1,694 | 6/6 · 2,937 | 6/6 · 1,848 |
| joint | 2/6 · 2,741 | 6/6 · 1,947 | 6/6 · 7,483 | 5/6 · 2,178 |
| nested | 3/12 · 2,679 | 12/12 · 2,017 | 11/12 · 8,402 | 12/12 · 2,226 |
| sensor | 0/12 · 2,336 | 12/12 · 2,174 | 11/12 · 18,374 | 12/12 · 2,515 |
| dual | 1/12 · 2,338 | 12/12 · 2,372 | 12/12 · 10,580 | 12/12 · 2,752 |

## Block results

Each cell shows correct answers and mean total tokens per question.

| Group | Off Direct | Off WebPPL | On Direct | On WebPPL |
|---|---:|---:|---:|---:|
| T1–T4 | 29/30 · 1,530 | 25/30 · 1,442 | 29/30 · 2,254 | 23/30 · 1,594 |
| Joint | 2/6 · 2,741 | 6/6 · 1,947 | 6/6 · 7,483 | 5/6 · 2,178 |
| New advanced | 4/36 · 2,451 | 36/36 · 2,188 | 34/36 · 12,452 | 36/36 · 2,498 |
| New advanced excluding pilot | 4/30 · 2,487 | 30/30 · 2,169 | 28/30 · 12,636 | 30/30 · 2,506 |

## Matched evidence changes

The 18 pairs change one observation. Direction checks the sign of the predicted shift. Missing answers fail both checks.

| Setting | Method | Both correct | Correct direction |
|---|---|---:|---:|
| Off | Direct | 1/18 | 14/18 |
| Off | Original WebPPL | 18/18 | 18/18 |
| On | Direct | 16/18 | 17/18 |
| On | Original WebPPL | 18/18 | 18/18 |

## Error audit

| Setting | Method | Numeric misses | Missing | Refusal calls | Truncated calls |
|---|---|---:|---:|---:|---:|
| Off | Direct | 35 | 2 | 2 | 0 |
| Off | Original WebPPL | 5 | 0 | 0 | 0 |
| On | Direct | 3 | 0 | 0 | 0 |
| On | Original WebPPL | 8 | 0 | 0 | 0 |

The 72 questions share 34 position IDs. These are descriptive results from one model. The extension emphasizes difficult cases and the pilot overrepresents T2. Compare the advanced subset separately. A shift in the observed score can reflect sampling, completion limits or item mix.

## Per-question predictions

A cross marks an incorrect or missing answer.

| Question | Target | Off Direct | Off WebPPL | On Direct | On WebPPL |
|---|---:|---:|---:|---:|---:|
| 1 F24_T1_S1_nonadversarial | 0.196245 | 0.196240 | 0.196245 | 0.196245 | 0.196245 |
| 2 F24_T1_S1_adversarial | 0.448692 | 0.448690 | 0.448692 | 0.448690 | 0.448692 |
| 3 F24_T1_S1_private_hand | 0.449533 | 0.449500 | 0.196245 ✗ | 0.449500 | 0.196245 ✗ |
| 4 F24_T2_S1_nonadversarial | 0.372095 | 0.371180 | 0.372095 | 0.372100 | 0.372095 |
| 5 F24_T2_S1_adversarial | 0.663903 | 0.663900 | 0.663903 | 0.766070 ✗ | 0.663903 |
| 6 F24_T2_S1_private_hand | 0.631887 | 0.631900 | 0.372095 ✗ | 0.631900 | 0.372095 ✗ |
| 7 F24_T3_SEQ1_nonadversarial | 0.517747 | 0.517700 | 0.517747 | 0.517747 | 0.517747 |
| 8 F24_T3_SEQ1_adversarial | 0.724296 | 0.724300 | 0.724296 | 0.724300 | 0.724296 |
| 9 F24_T3_SEQ1_private_hand | 0.743082 | 0.743080 | 0.743082 | 0.743100 | 0.743082 |
| 10 F24_T3_SEQ2_nonadversarial | 0.196245 | 0.196250 | 0.196245 | 0.196245 | 0.196245 |
| 11 F24_T3_SEQ2_adversarial | 0.567108 | 0.567100 | 0.567108 | 0.567100 | 0.567108 |
| 12 F24_T3_SEQ2_private_hand | 0.470702 | 0.470700 | 0.470702 | 0.470700 | 0.470702 |
| 13 F24_T4_H1_0 | 0.577209 | 0.577200 | 0.577209 | 0.577200 | 0.577209 |
| 14 F24_T4_H1_1 | 0.338477 | 0.338500 | 0.338477 | 0.338500 | 0.338477 |
| 15 F24_T4_H2_0 | 0.523546 | 0.523600 | 0.523546 | 0.523500 | 0.523546 |
| 16 F24_T4_H2_1 | 0.304935 | 0.304900 | 0.304935 | 0.304900 | 0.304935 |
| 17 F24_T4_H3_0 | 0.567025 | 0.567000 | 0.567025 | 0.567000 | 0.567025 |
| 18 F24_T4_H3_1 | 0.356149 | 0.356200 | 0.356149 | 0.356100 | 0.356149 |
| 19 F24_joint_J30_mixed | 0.447604 | 0.454200 | 0.447604 | 0.447600 | 0.447604 |
| 20 F24_joint_J31_mixed | 0.712662 | 0.712700 | 0.712662 | 0.712700 | 0.712662 |
| 21 F24_joint_J40_mixed | 0.562774 | 0.350000 ✗ | 0.562774 | 0.562800 | 0.181143 ✗ |
| 22 F24_joint_J41_mixed | 0.383608 | 0.511000 ✗ | 0.383608 | 0.383600 | 0.383608 |
| 23 F24_joint_J50_mixed | 0.331635 | 0.367600 ✗ | 0.331635 | 0.331600 | 0.331635 |
| 24 F24_joint_J51_mixed | 0.790898 | 0.840000 ✗ | 0.790898 | 0.790900 | 0.790898 |
| 25 E48_distinct_nonadversarial | 0.601815 | 0.601800 | 0.601815 | 0.601810 | 0.517747 ✗ |
| 26 E48_distinct_adversarial | 0.834382 | 0.834380 | 0.834382 | 0.834380 | 0.834382 |
| 27 E48_distinct_private_hand | 0.869421 | 0.869420 | 0.601815 ✗ | 0.869420 | 0.601815 ✗ |
| 28 E48_other_nonadversarial | 0.533048 | 0.533040 | 0.533048 | 0.533040 | 0.533048 |
| 29 E48_other_adversarial | 0.791891 | 0.791900 | 0.791891 | 0.791890 | 0.791891 |
| 30 E48_other_private_hand | 0.855327 | 0.855300 | 0.533048 ✗ | 0.855300 | 0.533048 ✗ |
| 31 E48_adjacent_nonadversarial | 0.167100 | 0.167100 | 0.167100 | 0.167100 | 0.167100 |
| 32 E48_adjacent_adversarial | 0.400749 | 0.400750 | 0.400749 | 0.400750 | 0.400749 |
| 33 E48_adjacent_private_hand | 0.446629 | 0.495600 ✗ | 0.167100 ✗ | 0.446630 | 0.167100 ✗ |
| 34 E48_sum_nonadversarial | 0.105382 | 0.105380 | 0.105382 | 0.105380 | 0.105382 |
| 35 E48_sum_adversarial | 0.281946 | 0.281960 | 0.281946 | 0.281950 | 0.281946 |
| 36 E48_sum_private_hand | 0.323271 | 0.323300 | 0.323271 | 0.323330 | 0.105382 ✗ |
| 37 E48_nested_1_0 | 0.092218 | 0.092200 | 0.092218 | 0.092220 | 0.092218 |
| 38 E48_nested_1_1 | 0.429414 | 0.429400 | 0.429414 | 0.429400 | 0.429414 |
| 39 E48_nested_2_0 | 0.110612 | 0.121000 ✗ | 0.110612 | 0.110600 | 0.110612 |
| 40 E48_nested_2_1 | 0.512961 | 0.280000 ✗ | 0.512961 | 0.513000 | 0.512961 |
| 41 E48_nested_3_0 | 0.740184 | 0.600000 ✗ | 0.740184 | 0.740200 | 0.740184 |
| 42 E48_nested_3_1 | 0.817492 | 0.650000 ✗ | 0.817492 | 0.817500 | 0.817492 |
| 43 E48_nested_4_0 | 0.512825 | 0.348500 ✗ | 0.512825 | 0.512800 | 0.512825 |
| 44 E48_nested_4_1 | 0.858884 | 0.857000 | 0.858884 | 0.858900 | 0.858884 |
| 45 E48_nested_5_0 | 0.149661 | 0.040000 ✗ | 0.149661 | 0.702600 ✗ | 0.149661 |
| 46 E48_nested_5_1 | 0.575085 | 0.160000 ✗ | 0.575085 | 0.575100 | 0.575085 |
| 47 E48_nested_6_0 | 0.105888 | 0.110000 ✗ | 0.105888 | 0.105900 | 0.105888 |
| 48 E48_nested_6_1 | 0.425829 | 0.405000 ✗ | 0.425829 | 0.425800 | 0.425829 |
| 49 E48_sensor_1_0 | 0.533932 | 0.520000 ✗ | 0.533932 | 0.565900 ✗ | 0.533932 |
| 50 E48_sensor_1_1 | 0.292362 | 0.300000 ✗ | 0.292362 | 0.292500 | 0.292362 |
| 51 E48_sensor_2_0 | 0.831249 | 0.680000 ✗ | 0.831249 | 0.831200 | 0.831249 |
| 52 E48_sensor_2_1 | 0.682382 | 0.850000 ✗ | 0.682382 | 0.682400 | 0.682382 |
| 53 E48_sensor_3_0 | 0.138573 | 0.350000 ✗ | 0.138573 | 0.138600 | 0.138573 |
| 54 E48_sensor_3_1 | 0.478708 | 0.500000 ✗ | 0.478708 | 0.478700 | 0.478708 |
| 55 E48_sensor_4_0 | 0.108463 | 0.120000 ✗ | 0.108463 | 0.108500 | 0.108463 |
| 56 E48_sensor_4_1 | 0.578645 | 0.400000 ✗ | 0.578645 | 0.578600 | 0.578645 |
| 57 E48_sensor_5_0 | 0.312603 | 0.420000 ✗ | 0.312603 | 0.312600 | 0.312603 |
| 58 E48_sensor_5_1 | 0.387653 | 0.520000 ✗ | 0.387653 | 0.387700 | 0.387653 |
| 59 E48_sensor_6_0 | 0.910869 | 0.720000 ✗ | 0.910869 | 0.910900 | 0.910869 |
| 60 E48_sensor_6_1 | 0.820648 | 0.700000 ✗ | 0.820648 | 0.820600 | 0.820648 |
| 61 E48_dual_1_0 | 0.534798 | 0.800000 ✗ | 0.534798 | 0.534800 | 0.534798 |
| 62 E48_dual_1_1 | 0.750369 | 0.890000 ✗ | 0.750369 | 0.750400 | 0.750369 |
| 63 E48_dual_2_0 | 0.073707 | 0.250000 ✗ | 0.073707 | 0.073710 | 0.073707 |
| 64 E48_dual_2_1 | 0.429226 | missing ✗ | 0.429226 | 0.429200 | 0.429226 |
| 65 E48_dual_3_0 | 0.109417 | missing ✗ | 0.109417 | 0.109400 | 0.109417 |
| 66 E48_dual_3_1 | 0.698834 | 0.450000 ✗ | 0.698834 | 0.698800 | 0.698834 |
| 67 E48_dual_4_0 | 0.103986 | 0.250000 ✗ | 0.103986 | 0.103990 | 0.103986 |
| 68 E48_dual_4_1 | 0.390891 | 0.250000 ✗ | 0.390891 | 0.390900 | 0.390891 |
| 69 E48_dual_5_0 | 0.521519 | 0.520000 | 0.521519 | 0.521500 | 0.521519 |
| 70 E48_dual_5_1 | 0.727283 | 0.800000 ✗ | 0.727283 | 0.727300 | 0.727283 |
| 71 E48_dual_6_0 | 0.111585 | 0.500000 ✗ | 0.111585 | 0.111600 | 0.111585 |
| 72 E48_dual_6_1 | 0.670411 | 0.600000 ✗ | 0.670411 | 0.670400 | 0.670411 |
