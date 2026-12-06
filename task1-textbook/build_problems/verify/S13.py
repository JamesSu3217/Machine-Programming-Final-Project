"""S13 the additional bet at craps, solved from the fact list in exact fractions (independent of the WebPPL
program): the distribution of the sum of two equally loaded dice, then for each point r the chance that r comes
before seven, P(r) / (P(r) + P(seven)) (the rolls showing neither do not matter)."""
import json
from fractions import Fraction as F


def solve(params):
    die = [F(str(x)) for x in params["die"]]
    faces = [int(x) for x in params["faces"]]
    bet = F(params["bet"])
    seven, eleven = int(params["seven"]), int(params["eleven"])
    craps = [int(x) for x in params["crapsSums"]]
    groups = [(params["points410"], params["odds410"]), (params["points59"], params["odds59"]),
              (params["points68"], params["odds68"])]
    psum = {}
    for i, a in enumerate(faces):
        for j, b in enumerate(faces):
            psum[a + b] = psum.get(a + b, 0) + die[i] * die[j]
    out = {}

    def add(first, w, p):
        if p == 0:
            return
        if w.denominator == 1:
            w = int(w)
        key = json.dumps({"first": first, "winnings": w}, sort_keys=True)
        out[key] = out.get(key, 0) + p

    for s, p in psum.items():
        if s in (seven, eleven):
            add(s, bet, p)
        elif s in craps:
            add(s, -bet, p)
        else:
            odds = [o for pts, o in groups if s in pts][0]
            win = psum[s] / (psum[s] + psum[seven])
            add(s, bet + bet * F(odds[0], odds[1]), p * win)
            add(s, -2 * bet, p * (1 - win))
    return out
