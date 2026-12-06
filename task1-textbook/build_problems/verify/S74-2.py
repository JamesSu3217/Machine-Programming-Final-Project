"""S74 medical school (second instance: studyYears years of study, at most maxYears years followed), solved from the
fact list in exact fractions (independent of the WebPPL program): the joint
distribution of (year of study, years spent, years in the second year) is carried forward one school year at a
time."""
import json
from fractions import Fraction as F


def solve(params):
    L, T = int(params["studyYears"]), int(params["maxYears"])
    q, r, p = (F(str(x)) for x in params["rates"])
    live = {(1, 0): F(1)}           # (year of study, years in the second year) -> probability, after t years
    out = {}

    def add(outcome, years, second, w):
        key = json.dumps({"outcome": outcome, "years": years, "second": second}, sort_keys=True)
        out[key] = out.get(key, 0) + w

    for t in range(T):
        nxt = {}
        for (y, s), w in live.items():
            s2 = s + (1 if y == 2 else 0)
            add("flunked", t + 1, s2, w * q)
            nxt[(y, s2)] = nxt.get((y, s2), 0) + w * r
            if y == L:
                add("graduated", t + 1, s2, w * p)
            else:
                nxt[(y + 1, s2)] = nxt.get((y + 1, s2), 0) + w * p
        live = nxt
    for (y, s), w in live.items():
        add("in school", T, s, w)
    return out
