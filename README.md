# Formalize or Answer Directly?

**When Writing Probabilistic Programs Helps LLMs Reason Under Uncertainty**

Final project for EN.601.727 Machine Programming, Johns Hopkins University.
Yibo Yu, Xingyu Lan, Fengyu Jiang and Huazhu Su.

A language model can answer a probability question directly, or translate it into a program in WebPPL, a probabilistic
programming language, and let exact inference compute the answer. We give the same questions to the same models both
ways and compare accuracy, token use and the kinds of mistakes they make.

## Where everything is

The `main` branch holds the paper. The questions, evaluation code and results for each task are on that task's own branch.

| Part | Location | Start with |
| --- | --- | --- |
| Paper (LaTeX source and figures) | [`Report/`](Report/) | `Report/main.tex` |
| Textbook problems (154) | [`Yibo-task1-textbook`](https://github.com/JamesSu3217/Machine-Programming-Final-Project/tree/Yibo-task1-textbook/task1-textbook) | [`task1-textbook/README.md`](https://github.com/JamesSu3217/Machine-Programming-Final-Project/blob/Yibo-task1-textbook/task1-textbook/README.md) |
| Liar's Dice questions (72) | [`liars-dice/initial-baseline`](https://github.com/JamesSu3217/Machine-Programming-Final-Project/tree/liars-dice/initial-baseline/liars-dice) | [`liars-dice/README.md`](https://github.com/JamesSu3217/Machine-Programming-Final-Project/blob/liars-dice/initial-baseline/liars-dice/README.md) |
| Texas Hold'em questions (45 river, 16 two-street) | [`fengyu/poker-baseline`](https://github.com/JamesSu3217/Machine-Programming-Final-Project/tree/fengyu/poker-baseline/poker) | [`poker/README.md`](https://github.com/JamesSu3217/Machine-Programming-Final-Project/blob/fengyu/poker-baseline/poker/README.md) |

## What we compared

- **Direct**: the model may reason step by step, but writes no code and states the answer.
- **WebPPL**: the model writes a program, which we run by exact enumeration. If the program fails to run, the model sees
  the error and may repair it, at most twice.

We test Claude Sonnet 5.5, GPT-6.1 Terra, DeepSeek V4.1 Flash and GLM-5.2, each with thinking off and on.

## Main results

Accuracy in percent, pooled over the four models. "First" counts only the first program; "Final" includes repairs.

| Question set | Direct, off | First, off | Final, off | Direct, on | First, on | Final, on |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Textbook | 50.3 | 59.4 | 72.0 | 83.7 | 78.7 | 93.4 |
| Liar's Dice | 31.2 | 53.1 | 60.1 | 89.9 | 85.1 | 91.0 |
| Hold'em river | 91.7 | 70.6 | 82.8 | 100.0 | 87.8 | 98.9 |
| Hold'em two-street | 56.2 | 53.1 | 70.3 | 95.3 | 79.7 | 95.3 |
| All | 51.5 | 59.3 | 71.2 | 86.5 | 80.5 | 93.6 |

- With thinking off, WebPPL is more accurate than Direct on every set except Hold'em river.
- With thinking on, the first program is less accurate than Direct on every set. After repair, WebPPL leads on the
  textbook problems, and the two methods are within about one point of each other on the games.
- Repair catches programs that fail to run. It does not catch programs that run but encode the wrong model.

## Checking the results

Check out the task's branch first. None of these commands calls a paid API.

| Task | Folder | Command |
| --- | --- | --- |
| Textbook | `task1-textbook/schemeB-pilot` | `python3 summarize_b.py results/e1` |
| Liar's Dice | `liars-dice` | `make check` |
| Hold'em | repository root | `python poker/results/summarize.py` |

The raw model responses for the two game tasks are not published; their branches contain the graded answers. The code for
the full games of Liar's Dice (Section 5.5 of the paper) is not in the repository yet.

## How the textbook problems were made

Claude, working in Claude Code, wrote the fact list, the WebPPL reference program and the Python solution for every
textbook problem, and reviewed the candidate problems against criteria the team had fixed. Six model families wrote the
problem texts. Claude is also one of the models we test. Appendix A of the paper describes the procedure.

## Changes from the proposal

We did not include Japanese Mahjong, a Python control or approximate inference, and the textbook sources changed. The
paper covers what we ran.

## License

See [`LICENSE`](LICENSE) for this repository. Third-party sources and their licenses are listed in the last appendix of the paper.
