"""S54 quantifier choice with approximate number perception (problang appendix chapter 5), solved from the fact
list (independent of the WebPPL program). Gaussian weights make this one floating point. COUNTS records the
normalizations and table sizes for the fact list's knobs."""
import json, math
from fractions import Fraction

QUANTS = ["none", "few", "some", "half", "most", "all"]
BOUND = {"none": "boundsNone", "few": "boundsFew", "some": "boundsSome", "half": "boundsHalf",
         "most": "boundsMost", "all": "boundsAll"}
COUNTS = {}


def solve(params):
    n, w, zero = int(params["total"]), params["weber"], params["tZero"]
    alpha = params["alpha"]
    prior = dict(zip(QUANTS, params["uttPrior"]))
    states = list(range(n + 1))
    bounds = {q: params[BOUND[q]] for q in QUANTS}

    def literal(q):                                   # uniform over the numbers where q is literally true
        lo, hi = bounds[q]
        inside = [s for s in states if lo <= s <= hi]
        return {s: 1.0 / len(inside) for s in inside}

    L0 = {q: literal(q) for q in QUANTS}

    def ans(m):                                       # A_m over 0..n, normal density with mean mu and sd w * mu
        mu = m if m > 0 else zero
        sd = w * mu
        dens = [math.exp(-(q - mu) ** 2 / (2 * sd * sd)) for q in states]
        z = sum(dens)
        return [d / z for d in dens]

    A = {m: ans(m) for m in states}

    def perceived(t):
        v = [A[t][p] * A[n - t][n - p] for p in states]
        z = sum(v)
        return [x / z for x in v]

    P = {t: perceived(t) for t in states}

    def speaker(t):
        weight = {q: prior[q] * sum(P[t][p] * L0[q].get(p, 0.0) ** alpha for p in states) for q in QUANTS}
        z = sum(weight.values())
        return {q: x / z for q, x in weight.items()}

    post = {t: speaker(t)["some"] / len(states) for t in states}
    COUNTS.update(literal=(len(QUANTS), len(QUANTS) * len(states)), ans=(len(states), len(states) ** 2),
                  perceived=(len(states), len(states) ** 2), speaker=(len(states), len(states) * len(QUANTS) * len(states)),
                  listener=(1, len(states)))
    z = sum(post.values())
    return {json.dumps(t): Fraction(x / z) for t, x in post.items() if x > 0}
