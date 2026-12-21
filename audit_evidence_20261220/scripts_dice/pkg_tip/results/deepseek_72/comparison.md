# DeepSeek V4.1 Flash · Liar’s Dice · 72 questions

Official DeepSeek API, model alias deepseek-flash. One sample per condition, with the same original prompts and question order across conditions. The off and on settings used disabled and enabled thinking with output limits of 16,000 and 64,000 tokens. Correct probabilities fall within max(0.0005, 0.02 × target). Missing predictions fail. Original WebPPL permits two repairs in total for execution errors or invalid return types, including format_mismatch. Valid Boolean answers receive no probability feedback.

## Results

| Setting | Method | First | Final | Accuracy | Input | Output | Reasoning | Total | Repairs |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Off | Direct | 28/72 | 28/72 | 38.9% | 29,211 | 280,377 | 0 | 309,588 | 0 |
| Off | Original WebPPL | 37/72 | 47/72 | 65.3% | 122,555 | 64,112 | 0 | 186,667 | 40 |
| On | Direct | 71/72 | 71/72 | 98.6% | 31,011 | 939,391 | 916,747 | 970,402 | 0 |
| On | Original WebPPL | 60/72 | 71/72 | 98.6% | 69,926 | 315,206 | 273,073 | 385,132 | 11 |

All 339 calls used 1,851,789 tokens. This includes 31 earlier calls (79,434 tokens). The new run accounted for 308 calls and 1,772,355 tokens. Reasoning tokens are part of output. For disabled thinking, missing reasoning counts with no reasoning block are recorded as zero. Local execution time is excluded.

## Cohort results

Correct answers and mean total tokens per question, including repairs.

| Group | Off Direct | Off WebPPL | On Direct | On WebPPL |
|---|---:|---:|---:|---:|
| Final 24 | 15/24 · 3,646 | 17/24 · 1,655 | 23/24 · 7,166 | 24/24 · 4,637 |
| Pilot 12 | 5/12 · 4,446 | 8/12 · 2,082 | 12/12 · 12,200 | 12/12 · 4,184 |
| Remaining 36 | 8/36 · 4,687 | 22/36 · 3,388 | 36/36 · 18,112 | 35/36 · 6,212 |

## Tier results

Correct answers and mean total tokens per question, including repairs.

| Group | Off Direct | Off WebPPL | On Direct | On WebPPL |
|---|---:|---:|---:|---:|
| T1 | 3/3 · 1,315 | 2/3 · 722 | 3/3 · 1,900 | 3/3 · 2,151 |
| T2 | 14/15 · 3,073 | 10/15 · 1,771 | 14/15 · 3,364 | 15/15 · 3,104 |
| T3 | 4/6 · 3,539 | 3/6 · 1,388 | 6/6 · 5,169 | 6/6 · 4,686 |
| T4 | 5/6 · 3,084 | 4/6 · 2,736 | 6/6 · 5,958 | 6/6 · 4,887 |
| joint | 0/6 · 5,398 | 5/6 · 1,711 | 6/6 · 14,492 | 6/6 · 5,974 |
| nested | 1/12 · 5,190 | 8/12 · 2,797 | 12/12 · 16,286 | 11/12 · 6,339 |
| sensor | 0/12 · 5,077 | 7/12 · 3,132 | 12/12 · 27,173 | 12/12 · 5,593 |
| dual | 1/12 · 5,351 | 8/12 · 4,316 | 12/12 · 19,918 | 12/12 · 7,970 |

## Block results

Correct answers and mean total tokens per question, including repairs.

| Group | Off Direct | Off WebPPL | On Direct | On WebPPL |
|---|---:|---:|---:|---:|
| T1–T4 | 26/30 · 2,993 | 19/30 · 1,782 | 29/30 · 4,097 | 30/30 · 3,682 |
| Joint | 0/6 · 5,398 | 5/6 · 1,711 | 6/6 · 14,492 | 6/6 · 5,974 |
| New advanced | 2/36 · 5,206 | 23/36 · 3,415 | 36/36 · 21,126 | 35/36 · 6,634 |

## Repairs and evidence pairs

- Off: WebPPL minus Direct was +26.4 percentage points. Total token use changed by -39.7%. 25 programs received repairs and 10 were recovered. Repairs used 92,959 tokens.
- On: WebPPL minus Direct was +0.0 percentage points. Total token use changed by -60.3%. 11 programs received repairs and 11 were recovered. Repairs used 40,674 tokens.

| Setting | Method | Both answers correct | Shift direction correct | Missing answers | Truncated calls |
|---|---|---:|---:|---:|---:|
| Off | Direct | 0/18 | 14/18 | 1 | 0 |
| Off | Original WebPPL | 7/18 | 10/18 | 11 | 0 |
| On | Direct | 18/18 | 18/18 | 0 | 0 |
| On | Original WebPPL | 17/18 | 17/18 | 0 | 0 |

The paired analysis uses the 18 matched pairs in Nested, Sensor and Dual. Missing results fail both checks. All 72 questions come from 34 positions and share some evidence. The extension deliberately selects evidence-sensitive problems. Scores are descriptive and token counts are model-specific.
