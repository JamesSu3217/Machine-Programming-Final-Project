"""S68 X-bar theory with discrete directions, solved from the fact list in exact fractions (independent of the WebPPL
program): given L the four categories are independent, so each category's direction is summed out on its own."""
import json
from fractions import Fraction as F
from math import comb, factorial

DATA = [["D", "N"], ["V", "Adv"], ["V", "Adv"], ["T", "V"], ["N", "D"], ["T", "V"], ["N", "D"], ["V", "T"]]
COMP = {"D": "N", "N": "A", "T": "V", "V": "Adv"}


def direction_prior(L, n):
    out = []
    for k in range(n + 1):
        a = F(1)
        for i in range(k):
            a *= L + i
        b = F(1)
        for j in range(1, n - k + 1):
            b *= j - L
        out.append((F(k, n), comb(n, k) * a * b / factorial(n)))
    return out


def solve(params):
    n = int(params["trials"])
    counts = {c: [0, 0] for c in COMP}                      # [head-first, complement-first] phrases per head
    for p in DATA:
        head = p[0] if p[0] in COMP and COMP[p[0]] == p[1] else p[1]
        counts[head][0 if p[0] == head else 1] += 1
    out = {'"N first"': F(0), '"N second"': F(0)}
    for L in (F(str(g)) for g in params["grid"]):
        prior = direction_prior(L, n)
        w = F(1, len(params["grid"])) * F(1, 6) ** len(DATA)
        for c in ("D", "T", "V"):
            first, second = counts[c]
            w *= sum(p * x ** first * (1 - x) ** second for x, p in prior)
        first, second = counts["N"]
        out['"N first"'] += w * sum(p * x ** first * (1 - x) ** second * x for x, p in prior)
        out['"N second"'] += w * sum(p * x ** first * (1 - x) ** second * (1 - x) for x, p in prior)
    return out
