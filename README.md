# Machine-Programming-Final-Project
Formalize or Answer Directly? LLMs Writing WebPPL

## 1. Motivation

LLMs can generate executable code, but translating a natural-language description into a correct probabilistic
program remains hard, especially with hidden states, conditional observations and strategic behavior. An LLM can
answer **directly** or **formalize** the problem as a WebPPL [1] program and let exact inference compute the answer. We compare the two on textbook problems of growing difficulty and on hidden-information games. For machine
programming, we check not only whether a program runs but whether its output distribution is correct, which catches
programs that run but encode the wrong model. PAL [2] and Logic-LM [3] offload problems to Python or logic solvers,
and BLInD [4] and QUITE [5] formalize Bayesian networks; we add recursion, nested agents and strategic opponents,
while game benchmarks like PokerBench [6] test only direct play.

## 2. Expected Outcomes

We will deliver an automated benchmark and evaluation pipeline with two task families.

**Task 1: textbook problems.** An easy tier from *Probabilistic Models of Cognition* [7] and a hard tier built from
agentmodels [8], problang [9], MacKay [10], Koller & Friedman [11], Grinstead & Snell [12] and Blitzstein & Hwang
[13], covering nested agents, large computations and random processes. Difficulty knobs (number of variables,
recursion depth) show how each approach scales; every reference answer is checked by an independent Python solution.

**Task 2: hidden-information games.** Liar's Dice, Texas Hold'em and Japanese Mahjong offer increasing
probabilistic and strategic complexity. Small pilots will assess difficulty, data availability and whether exact
reference answers are feasible; we then build several dozen tasks on the most promising game(s). Each task is a
decision from a game position, with an exact answer under a stated opponent model, against non-adversarial and
adversarial (bluffing) opponents. For large positions we also compare approximate inference methods.

**Comparison and metrics.** On both tasks we test models from the Claude, GPT, Gemini, DeepSeek, Qwen and GLM
families, among others, answering directly or in WebPPL with run-error feedback, with thinking off and on, plus a
Python control. Metrics: execution success rate, probabilistic accuracy (total variation distance), semantic
correctness, decision quality (accuracy, regret) and cost (tokens, latency). We analyze failures to separate
modeling from WebPPL errors; the project works if the benchmark separates the conditions and shows
where each approach fails.


## References

[1] N. D. Goodman and A. Stuhlmüller. *The Design and Implementation of Probabilistic Programming Languages.* http://dippl.org, 2014. \
[2] L. Gao et al. PAL: Program-aided Language Models. ICML 2023. \
[3] L. Pan et al. Logic-LM: Empowering Large Language Models with Symbolic Solvers for Faithful Logical Reasoning. Findings of EMNLP 2023. \
[4] A. Nafar, K. B. Venable, and P. Kordjamshidi. Reasoning over Uncertain Text by Generative Large Language Models (BLInD). AAAI 2025. \
[5] T. P. Schrader et al. QUITE: Quantifying Uncertainty in Natural Language Text in Bayesian Reasoning Scenarios. EMNLP 2024. \
[6] R. Zhuang et al. PokerBench: Training Large Language Models to Become Professional Poker Players. AAAI 2025. \
[7] N. D. Goodman, J. B. Tenenbaum, and The ProbMods Contributors. *Probabilistic Models of Cognition*, 2nd ed. https://probmods.org. \
[8] O. Evans, A. Stuhlmüller, J. Salvatier, and D. Filan. *Modeling Agents with Probabilistic Programs.* https://agentmodels.org. \
[9] G. Scontras, M. H. Tessler, and M. Franke. *Probabilistic Language Understanding.* https://problang.org. \
[10] D. J. C. MacKay. *Information Theory, Inference, and Learning Algorithms.* Cambridge University Press, 2003. \
[11] D. Koller and N. Friedman. *Probabilistic Graphical Models: Principles and Techniques.* MIT Press, 2009. \
[12] C. M. Grinstead and J. L. Snell. *Introduction to Probability*, 2nd rev. ed. American Mathematical Society, 1997. \
[13] J. K. Blitzstein and J. Hwang. *Introduction to Probability*, 2nd ed. CRC Press, 2019. \
[14] J. Kim. Recording and Describing Poker Hands (PHH format and dataset). arXiv:2312.11753. \
[15] Tenhou online mahjong game logs. https://tenhou.net/sc/raw/. \
[16] liars-dice-webppl: a Liar's Dice to WebPPL prototype. https://github.com/xy-Lan/liars-dice-webppl.
