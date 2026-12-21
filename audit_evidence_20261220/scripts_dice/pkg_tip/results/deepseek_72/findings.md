# DeepSeek V4.1 Flash · Interpretation

[Full comparison](comparison.md) · [Interactive results](dashboard.html) · [Attempt audit](attempts.csv)

The API returned the alias deepseek-flash. Sampling was once per case. In the original WebPPL condition the first program and the final program are scored separately. All 339 responses were matched to their requests or the pre-existing single Direct test. No additional sample was taken for a numerically wrong Boolean program. No case triggered format_mismatch. WebPPL execution had a 60-second limit per attempt.

## How much did repair contribute?

With thinking off, Direct passed 28/72. WebPPL passed 37/72 initially and 47/72 after repairs. The 25 initially non-executable programs had 20 runtime errors, three syntax errors and two timeouts. Six cases recovered on the first repair and four on the second. Four more produced a valid but inaccurate probability after one repair. Eleven remained non-executable. Q33 was the sole missing Direct answer. The 40 repairs accounted for 92,959 of 186,667 WebPPL tokens.

With thinking on, Direct and WebPPL both passed 71/72. First-attempt WebPPL passed 60/72. All nine runtime and two syntax errors recovered after one repair. Full WebPPL usage was 385,132 tokens, including 40,674 repair tokens, compared with 970,402 for Direct. The 60.3% reduction is in tokens and excludes local execution time.

## Which cases separate the methods?

On the 36 Nested, Sensor and Dual questions, Off Direct passed 2/36 and Off WebPPL 23/36. On T1–T4 the ranking reversed (26/30 and 19/30). Off Direct predicted the direction of 14/18 paired changes but passed both numerical answers in zero pairs. With thinking on, the same three advanced families had 36/36 for Direct and 35/36 for WebPPL. Sensor required the most Direct tokens with thinking on, averaging 27,173 per question.

The two On methods missed different cases. Direct missed Q6, a private-hand question with a noisy signal. WebPPL missed Q42, a nested case. The program computed the probability of the observed action and then treated it as the probability of emitting an offer. This complemented withheld-offer likelihoods twice. In an offline diagnostic, passing the emission probability to Bernoulli recovered the reference probability of 0.817492. The original result of 0.569434 remains in the scores.

These are single-run observations on 34 shared positions. Evaluate conclusions by question family. The On and Off output caps differed, though no response reached either cap. No Enhanced WebPPL responses are included.
