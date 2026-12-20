# Final presentation — speech script (Yibo's slides)

Covers slides 1–4, slide 7, slide 11 and slide 12. Slides 5, 6, 8, 9 and 10 are still empty, so they have no script yet.
Times assume about 130 words per minute. These parts take about 5 min 40 s in total, not counting the Liar's Dice results on slide 11, which are still to be written.

The same text is in the speaker notes of each slide.

---

## Slide 1 · Title (about 10 s)

Hi everyone. Our project asks one simple question. When a language model gets a probability problem, should it answer directly, or should it write a program?

## Slide 2 · Research question (about 1 min 5 s)

Here is our research question. On a probability problem, is a language model more accurate when it answers directly, or when it writes a WebPPL program? In the direct way, the model reads the problem and gives the number itself. In the WebPPL way, the model writes a small program, and we run it. So the model only describes the problem, and the computer does the math.

What kind of problem do we mean? Something is hidden. For example, the real cause behind a result, or your opponent's dice, or your opponent's cards. We cannot see it. But we do observe something, like an outcome, a bid, or a bet. Then the question is: given what we saw, how likely is the hidden thing? And there is one exact answer.

These three rows are also our three datasets: textbook problems, Liar's Dice, and Texas Hold'em.

## Slide 3 · WebPPL: one problem, two ways (about 1 min 30 s)

So what is WebPPL? It is a probabilistic programming language. You write down how the random things happen. Then the computer goes through every possible case and gives the exact probability. Also, there is very little WebPPL code online, so models have not seen much of it.

Here is one example, from Liar's Dice. You have two dice left, a six and a two. Your opponent still has five dice, and you cannot see them. He says: at least three sixes in total. And the more sixes he has, the more likely he makes this bid. So, how likely is his bid true?

In the direct way, the model just gives a number.

In the WebPPL way, the model writes this program. First, how many sixes does he have in his five dice? Then, he makes the bid with this probability. We keep only the cases where he did bid. And we ask: are there three sixes in total? We run it and get 0.4495. That is the exact answer.

If a program fails to run, we send the error back, and the model can try again, up to three times.

## Slide 4 · Dataset 1: textbook problems (about 45 s)

Our first dataset is textbook problems. We picked 77 problems from six public sources, like the book Probabilistic Models of Cognition and a classic probability textbook.

But models may have seen them before. So we turned each one into two new problems, with a new story and new numbers. That gives 154 problems.

Each problem is a short story and asks for one number. There is an example on the right. The problems come in four sizes. Every reference answer is checked by two independent programs. And an answer is correct if it is within two percent.

## Slides 5–6 · Dataset 2: Liar's Dice, Dataset 3: Texas Hold'em

Not written yet.

## Slide 7 · Results 1: textbook problems (about 1 min 10 s)

Before the results, a word on the models. We picked four models in two tiers, by the Artificial Analysis index. Claude Sonnet and GPT score in the fifties. DeepSeek and GLM score in the thirties. GLM-5.2 itself is not on the leaderboard, so we use the score of GLM-5.3. With two tiers, we can see whether the answer changes with model strength.

Here are the results on the textbook problems. Each cell has two numbers: direct first, then WebPPL. The higher one is in blue. WebPPL is higher in seven of the eight cells.

Without thinking, the gap is big. For GPT, accuracy goes from 37 percent to over 84. With thinking on, both ways get better and the gap gets smaller, but WebPPL is still 6 to 15 points higher.

The one exception is DeepSeek without thinking. There, more than half of its answers had a program that failed to run at least once.

## Slides 8–10 · Results 2: Liar's Dice, Results 3: Texas Hold'em, Conclusion

Not written yet.

## Slide 11 · Ongoing work: playing real games (about 55 s without the results)

Finally, our ongoing work. So far, every problem has a standard answer. But does better probability also mean better play in a real game? To find out, we let the two ways play against each other.

We focus on Liar's Dice. The same model plays both sides. One player answers directly. The other player writes WebPPL every turn.

[Results: to be written after the new runs.]

We also tried Texas Hold'em, but it is harder to measure. It is a six-player table, so the two ways never play head to head. It depends a lot on luck. And it needs many more hands. After 200 hands, we still cannot tell who is better.

So for now, Liar's Dice is our main game.

## Slide 12 · Thank you and Q&A (about 5 s)

Thank you. We are happy to take your questions.
