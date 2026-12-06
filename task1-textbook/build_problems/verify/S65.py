"""S65 metaphor (Kao et al., problang chapter 3, application 3), solved from the fact list in exact fractions
(independent of the WebPPL program). alpha is a whole number, so every step stays rational."""
import json
from fractions import Fraction as F
from itertools import product

FEATURES = ["large", "graceful", "majestic"]
# the eight feature combinations in the fact list's order: (yes, yes, yes), (yes, yes, no), ..., (no, no, no)
COMBOS = [tuple(bool(1 - b) for b in bits) for bits in product((0, 1), repeat=3)]


def solve(params):
    p_whale = F(str(params["pWhale"]))
    feat = {"whale": [F(str(x)) for x in params["featWhale"]], "person": [F(str(x)) for x in params["featPerson"]]}
    goal_prior = [F(str(x)) for x in params["goalPrior"]]
    alpha = int(params["alpha"])
    cats = {"whale": p_whale, "person": 1 - p_whale}

    def literal(u, g):                     # P(goal feature = v | John is u)
        out = {}
        for combo, p in zip(COMBOS, feat[u]):
            out[combo[g]] = out.get(combo[g], 0) + p
        return out

    def speaker(combo, g):
        w = {u: literal(u, g)[combo[g]] ** alpha for u in ("whale", "person")}
        z = sum(w.values())
        return {u: x / z for u, x in w.items()}

    post = {}
    for cat, pc in cats.items():
        for combo, pf in zip(COMBOS, feat[cat]):
            for g, pg in enumerate(goal_prior):
                w = pc * pf * pg * speaker(combo, g)["whale"]
                key = json.dumps({"category": cat, "large": combo[0], "graceful": combo[1], "majestic": combo[2]},
                                 sort_keys=True)
                post[key] = post.get(key, 0) + w
    z = sum(post.values())
    return {k: v / z for k, v in post.items() if v}
