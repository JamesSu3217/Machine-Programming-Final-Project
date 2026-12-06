# Task 1: textbook problems (Yibo Yu)

Task 1 of *Formalize or Answer Directly? LLMs Writing WebPPL*. It asks whether a language model solves a probability problem better by answering it directly or by writing a WebPPL program, which we then run with exact inference.

The detailed documents in `docs/` are in Chinese. This README is a short English overview.

## What was done

1. **Seeds (`bench/`)**: 77 textbook problems ("seeds") were drawn by fixed rules, without looking at any model's results. Sources:
   - *Probabilistic Models of Cognition*, agentmodels, problang and forestdb;
   - Grinstead & Snell's *Introduction to Probability*;
   - bnlearn Bayesian networks.
2. **Problems (`build_problems/`)**: each seed became two new problems with new numbers and a new story. That gives 154 main problems, plus 11 for a difficulty sweep (E2) and 44 for a contamination check (E4), 209 in all.
   - Claude writes a fact list for every problem. A writer model, rotated over six model families, turns the fact list into the problem text. Two models from other families check the text against the fact list, fact by fact.
   - Every answer comes from a WebPPL reference program and an independent Python solution in exact fractions, and the two must agree.
   - Problems fall into tiers T1–T4 by the amount of hand computation they need: T1 26, T2 24, T3 60, T4 44 main problems.
   - The problem set was frozen on 2026-12-04, before any tested model saw it. On 2026-12-05 one correction changed only the names that 16 reference programs return, so that they match the problem texts; see `build_problems/problem_set/FROZEN.txt`.
3. **Main experiment E1 (`schemeB-pilot/`)**: six model families, each with thinking off and on, and two methods:
   - **Direct**: the model states the asked probability.
   - **WebPPL**: the model writes a program. If it does not run, the error is sent back, and the model gets up to 3 programs in all.

   The asked number counts as correct within 2% (at least 0.0005) of the exact answer. T3/T4 problems are answered 3 times, T1/T2 once: 362 answers per model, setting and method.

## Results (E1)

Accuracy in percent, 362 answers per cell. The difference is WebPPL minus direct, in percentage points, with a 95% interval from resampling seeds.

| Model | Thinking | Direct | WebPPL | Difference | T4: direct / WebPPL |
| --- | --- | --- | --- | --- | --- |
| Claude Sonnet 5.5 | off | 70.2 | 91.2 | +21.0 [+13.0, +29.5] | 50.8 / 85.6 |
| GPT-6.1 Terra | off | 37.0 | 84.5 | +47.5 [+37.4, +57.3] | 22.7 / 74.2 |
| DeepSeek V4.1 Flash | off | 60.8 | 56.6 | −4.1 [−13.6, +5.9] | 37.1 / 48.5 |
| GLM-5.2 | off | 33.4 | 55.8 | +22.4 [+13.0, +32.1] | 23.5 / 43.9 |
| Claude Sonnet 5.5 | on | 90.6 | 96.4 | +5.8 [+1.3, +11.1] | 80.3 / 93.9 |
| GPT-6.1 Terra | on | 89.5 | 98.3 | +8.8 [+3.9, +14.7] | 77.3 / 97.7 |
| DeepSeek V4.1 Flash | on | 82.9 | 92.3 | +9.4 [+3.2, +16.4] | 64.4 / 84.8 |
| GLM-5.2 | on | 71.8 | 86.5 | +14.6 [+7.9, +22.2] | 50.0 / 79.5 |

- **WebPPL is more accurate.** With thinking on, all four families do better with WebPPL. With thinking off, three of the four do; DeepSeek is the exception, because many of its programs never run.
- **The gap is in the hardest tier, T4**, and it is larger for weaker models.
- **With thinking on, direct answers that fail have mostly not finished, rather than come out wrong.** They run into the 64,000-token output limit, or GPT declines to give a number. Direct answers that do give a number are 95–99% correct.
- **With thinking on, WebPPL is also cheaper.** For Claude it costs about a quarter of a direct answer. GPT with thinking on, writing WebPPL, is the most accurate combination (98.3%) at about $0.008 per answer.
- **For the mid-tier models, the main obstacle is programs that never run**, not wrong models of the problem.
- **When both methods give the same number, it is almost always right** (99.4–100% with thinking on).

Gemini 4 Hydrogen and qwen3.8-max finished only with thinking off; they are reported separately in the report.

- Gemini cannot turn thinking off, so its "off" run uses the lowest level: 83.4% direct, 90.6% WebPPL.
- Qwen with thinking off: 59.1% direct, 65.2% WebPPL.
- With thinking on, Gemini was stopped by the budget limit and Qwen by its slow service, which made three in ten answers time out.

## Where to look

| What | Where |
| --- | --- |
| E1 results and analysis: by tier, by problem type, error kinds, cost | `docs/E1_REPORT.md` |
| Every experiment run: settings, commands, cost, problems met | `docs/EXPERIMENTS.md` |
| Generated summary tables and per-answer costs | `schemeB-pilot/results/e1/summary.md`, `costs.csv` |
| Every single answer, with prompt, reply, program and grade | `schemeB-pilot/results/e1/{direct,repair}/<setting>/<problem>__<sample>.json` |
| The problem set: problems, exact answers, reference programs | `build_problems/problem_set/` (`problems.json`, `truth.json`, `reference/`) |
| Plan, models, grading rules, decisions | `docs/PLAN.md` |
| How seeds and problems were built | `docs/SEED_CONSTRUCTION.md`, `docs/PROBLEM_CONSTRUCTION.md`, `docs/CONSTRUCTION_PLAN.md` |

## Folder layout

```
task1-textbook/
├── docs/            all project documents (Chinese)
├── bench/           seed selection: candidate pool, rules, the 77 drawn seeds (bench/seeds/)
├── build_problems/  seeds -> problems: fact lists, stories, checks, reference programs, Python solutions
│   ├── problem_set/       the frozen problem set used by the experiments
│   └── tools/             facts.py, draw_numbers.py, story.py, answers.py, assemble.py, ...
├── schemeB-pilot/   the experiment runner (run_b.py), summaries (summarize_b.py), results/
├── pilot/           the early 16-problem pilot; also the shared grader, model settings and API client
├── survey/          the early survey of textbook code blocks
├── materials/       only README.md (the source list) and bnlearn/; see below
└── prices.json      price table used for all cost figures
```

**Not in this repository** (kept locally; some documents still mention them):

- **Third-party sources** the seeds were drawn from, because several of them state no license. These are `probmods2/` and the clones in `materials/`: agentmodels, webppl-agents, problang, problang-v2, forestdb, probmods-v1, and the Grinstead & Snell PDF. `materials/README.md` lists where each comes from. They are only needed to redo the seed draw.
- **Intermediate results that E1 does not need**:
  - the October pilot runs, the 12/04 trial run and smoke tests;
  - the backup made before the 12/05 grading correction (every corrected answer file keeps its old grade in `regraded_1205`);
  - story checks made obsolete by later fact-list changes;
  - run logs;
  - working notes and progress checkpoints.

  Their outcomes are written up in `docs/EXPERIMENTS.md`.

## Running it

- Install Node.js and Python 3, then install WebPPL 0.9.15 with `pilot/setup.sh`. It installs into `pilot/node_modules` and runs a self-test.
- API keys: copy `.env.example` at the repository root to `.env` there and fill in the keys. Never commit `.env`.
- Run E1 for one setting (inside `schemeB-pilot/`; this calls the paid APIs):

  ```bash
  python3 run_b.py --set bench --models claude --samples-by-tier T1=1,T2=1,T3=3,T4=3 --out results/<folder>
  ```

- Summarize the results (no API calls):

  ```bash
  python3 summarize_b.py results/<folder>
  ```

- Check the runner offline (no API key needed):

  ```bash
  python3 selftest_b.py
  ```

## Possible next experiments

- **E2, difficulty sweep**: 11 problems from 3 seeds, each made step by step larger, to see how both methods fall off with size.
- **E4, contamination check**: 22 seeds in the textbook's original wording and with only the numbers changed, direct answers only, to see whether models remember textbook answers.
- E2 and E4 are planned for Claude, GPT, DeepSeek and GLM, thinking off and on, roughly $30 in all; they have not started.
- **E3, error analysis**: label every failure. Where do direct answers run out of tokens? Which WebPPL constructs keep programs from running? Are programs with a wrong distribution caused by misread problems or by ambiguous texts?
- **Not decided yet**:
  - a Python control: the same problems solved by writing Python, to see how much of the trouble comes from WebPPL being an unfamiliar language;
  - a WebPPL cheat sheet of common mistakes in the prompt;
  - a frontier model as an upper reference.
