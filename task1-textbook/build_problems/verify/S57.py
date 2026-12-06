"""S57 the dice teaching game with five dice, solved from the fact list in exact fractions (independent of the
WebPPL program): learner and teacher tables computed level by level."""
import json
from fractions import Fraction as F

SIDES = ["red", "green", "blue"]
DICE = ["A", "B", "C", "D", "E"]


def normalize(w):
    z = sum(w.values())
    return {k: v / z for k, v in w.items()}


def solve(params):
    probs = {d: [F(str(x)) for x in params["die" + d]] for d in DICE}
    # learner at depth 0: prior times the chance that a roll shows the color
    learner = {s: normalize({d: probs[d][i] for d in DICE}) for i, s in enumerate(SIDES)}
    for k in range(1, int(params["depth"]) + 1):
        teacher = {d: normalize({s: learner[s][d] for s in SIDES}) for d in DICE}      # teacher at depth k - 1
        learner = {s: normalize({d: teacher[d][s] for d in DICE}) for s in SIDES}      # learner at depth k
    return {json.dumps(d): p for d, p in learner["green"].items() if p}
