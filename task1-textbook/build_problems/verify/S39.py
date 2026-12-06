"""S39 number game, solved from the fact list in exact fractions (independent of the WebPPL program).
Each rule's set is built from the fact list's definitions; each example has likelihood 1/|set| if it is in the set."""
import json
from fractions import Fraction as F


def rule_sets(limit, max_base):
    out = {}
    for b in range(1, max_base + 1):
        out["multiples_of_%d" % b] = (0, {b * k for k in range(limit) if b * k <= limit})
        out["powers_of_%d" % b] = (1, {b ** k for k in range(limit) if b ** k <= limit})
    out["evens"] = (2, {v for v in range(1, limit) if v % 2 == 0})
    out["odds"] = (3, {v for v in range(1, limit) if v % 2 == 1})
    return out


def solve(params):
    limit, max_base = int(params["maxNumber"]), int(params["maxBase"])
    kind = [F(str(x)) for x in params["kind"]]
    examples, test = [int(x) for x in params["examples"]], int(params["test"])
    dist = {}
    for name, (k, s) in rule_sets(limit, max_base).items():
        prior = kind[k] / max_base if k < 2 else kind[k]
        w = prior
        for e in examples:
            w *= F(1, len(s)) if e in s else 0
        if w:
            dist[json.dumps({"hypothesis": name, "testQueryResponse": test in s}, sort_keys=True)] = w
    return dist
