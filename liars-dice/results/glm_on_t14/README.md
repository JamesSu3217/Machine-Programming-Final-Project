# GLM-5.2 · Thinking On · T1–T4

Direct answered all 30 questions correctly. Original WebPPL passed 25 on the first attempt and 26 after one repair. Four questions were correct only with Direct. Neither condition had a truncated response.

| Method | Final | Total tokens | Reasoning tokens | Estimated CNY |
|---|---:|---:|---:|---:|
| Direct | 30/30 | 647,948 | 621,929 | 17.96 |
| Original WebPPL | 26/30 | 178,033 | 144,948 | 4.58 |

[Matched results](matched.csv) include six T2 pilot questions and 24 new Direct calls. All WebPPL results come from the existing 72-question archive. The [new calls](batches.csv) cost an estimated CNY 14.57. Reasoning tokens are included in output, and repairs are included in totals. See [tier results](comparison.csv) and [BigModel prices](https://docs.bigmodel.cn/cn/guide/start/pricing).

## Remaining Direct budget

The [36 remaining calls](remaining_budget.csv) are estimated at CNY 57.91. Nested, Sensor and Dual each use two GLM pilot questions from one position, so these estimates are sensitive to the selected positions. Both Dual pilots hit the output limit. For Joint, multiply mean GLM T1–T4 output by the median Joint to T1–T4 mean output ratio across the other three models, capped at 64,000 output tokens. Input uses the mean of the six advanced GLM pilot requests. This is a conservative scenario, not an observed Joint result.

At 64,000 output tokens and 1,000 uncached input tokens per request, the remaining calls would cost CNY 64.80 before retries. These estimates exclude past expenses.
