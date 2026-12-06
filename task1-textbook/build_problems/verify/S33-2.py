"""S33 negation in context with fifteen people, solved from the fact list (independent of the WebPPL program). The utterance prior uses
exp(-cost), so this one is computed in floating point."""
import json, math
from fractions import Fraction

ADDED = ["purple", "pink", "brown", "black", "white", "gray", "teal", "navy", "beige", "maroon", "violet"]
OTHERS = ["red", "blue", "green"] + ADDED                      # fourteen other people; only the first has apples
PEOPLE = [("apples" if i == 0 else None, c + " shirt") for i, c in enumerate(OTHERS)] + [(None, "yellow shirt")]
REFERENT = len(PEOPLE) - 1
UTTS = ["apples", "oranges", "no apples", "no oranges"] + [c + " shirt" for c in ["red", "blue", "green", "yellow"] + ADDED]


def is_true(u, person):
    fruit, shirt = person
    neg = u.startswith("no ")
    core = u[3:] if neg else u
    has = (shirt == core) if core.endswith("shirt") else (fruit == core)
    return (not has) if neg else has


def solve(params):
    t, alpha, cw = params["truthProb"], params["alpha"], params["costWord"]
    val = lambda u, p: t if is_true(u, p) else 1 - t
    prior = {u: math.exp(-(len(u.split()) - 1) * cw) for u in UTTS}
    target_answer = PEOPLE[REFERENT][0] == "apples"
    w = {}
    for u in UTTS:
        lw = [val(u, p) / len(PEOPLE) for p in PEOPLE]
        P = sum(x for x, p in zip(lw, PEOPLE) if (p[0] == "apples") == target_answer) / sum(lw)
        w[u] = prior[u] * val(u, PEOPLE[REFERENT]) * P ** alpha
    z = sum(w.values())
    return {json.dumps(u): Fraction(x / z) for u, x in w.items()}


if __name__ == "__main__":
    print({k: round(float(v), 4) for k, v in solve({"truthProb": 0.999, "alpha": 1, "costWord": 1}).items()})
