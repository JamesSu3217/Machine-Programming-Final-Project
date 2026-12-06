"""S04 guessing on a true-false exam, solved from the fact list in exact fractions (independent of the WebPPL
program). Each exam falls in one of three classes: no correct answer, 1..threshold correct, more than threshold
correct; the class counts over the students are multinomial."""
import json
from fractions import Fraction
from math import comb, factorial


def solve(params):
    s, q, t = int(params["students"]), int(params["questions"]), int(params["threshold"])
    p = Fraction(str(params["guess"]))
    score = [comb(q, j) * p ** j * (1 - p) ** (q - j) for j in range(q + 1)]
    p0, plow, phigh = score[0], sum(score[1:t + 1]), sum(score[t + 1:])
    dist = {}
    for z in range(s + 1):
        for l in range(s - z + 1):
            h = s - z - l
            w = Fraction(factorial(s), factorial(z) * factorial(l) * factorial(h)) * p0 ** z * plow ** l * phigh ** h
            key = json.dumps({"low": z + l > 0, "zero": z}, sort_keys=True)
            dist[key] = dist.get(key, 0) + w
    return dist
