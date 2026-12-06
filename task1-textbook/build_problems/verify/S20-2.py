"""S20 several coins and a reported series of tosses, solved from the fact list in exact fractions (independent of
the WebPPL program): the posterior over coins, times the chance of heads on the next toss."""
import json
from fractions import Fraction as F
from math import comb


def solve(params):
    n, h = int(params["tosses"]), int(params["heads"])
    probs = [F(1)] + [F(str(x)) for x in params["coinProbs"]]
    out = {}
    for letter, p in zip("ABCDEFGH", probs):
        like = comb(n, h) * p ** h * (1 - p) ** (n - h)
        for nxt in (True, False):
            w = like * (p if nxt else 1 - p)
            if w:
                out[json.dumps({"coin": letter, "next": nxt}, sort_keys=True)] = w
    return out
