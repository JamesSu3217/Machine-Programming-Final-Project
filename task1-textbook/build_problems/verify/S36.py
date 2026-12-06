"""S36 Alice wants to meet Bob, Bob wants to avoid Alice, recursive reasoning to a fixed depth; solved from the fact
list in exact fractions (independent of the WebPPL program) by computing each level's table in turn."""
import json
from fractions import Fraction as F

BARS = ["A", "B", "C", "D", "E"]


def normalize(w):
    z = sum(w)
    return [x / z for x in w]


def solve(params):
    prior = [F(str(x)) for x in params["popularity"]]
    bob = prior[:]                                                     # Bob at depth 0
    for d in range(1, int(params["depth"]) + 1):
        alice = normalize([p * b for p, b in zip(prior, bob)])          # Alice at depth d uses Bob at depth d - 1
        bob = normalize([p * (1 - a) for p, a in zip(prior, alice)])    # Bob at depth d uses Alice at depth d
    return {json.dumps(b): a for b, a in zip(BARS, alice)}
