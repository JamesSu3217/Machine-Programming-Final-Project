"""S46 plural predication (collective vs. distributive "heavy"), solved from the fact list (independent of the
WebPPL program). The speaker uses exp and log, and the collective reading a normal probability, so this one is
computed in floating point. COUNTS records the normalizations and table sizes for the fact list's knobs."""
import json, math
from fractions import Fraction
from itertools import product

COUNTS = {}


def solve(params):
    weights, n = list(params["weights"]), int(params["nObjects"])
    noise, p_coll, alpha = params["noise"], params["pColl"], params["alpha"]
    cost = {"null": 0.0, "heavy": params["costHeavy"], "each-heavy": params["costUnamb"],
            "together-heavy": params["costUnamb"]}
    utts = list(cost)
    states = list(product(weights, repeat=n))              # every object equally likely to have each weight
    p_state = 1.0 / len(states)
    dist_thetas = [w - 1 for w in weights]                  # uniform over one less than each object weight
    coll_theta = {}
    for s in states:                                        # one less than the total of a separate random state
        coll_theta[sum(s) - 1] = coll_theta.get(sum(s) - 1, 0) + p_state

    def p_collective(s, c):                                 # P(normal(total, noise) > c)
        return 0.5 * (1 + math.erf((sum(s) - c) / (noise * math.sqrt(2))))

    def truth(u, s, d, c, coll):
        if u == "null":
            return 1.0
        if u == "each-heavy" or (u == "heavy" and not coll):
            return 1.0 if all(x > d for x in s) else 0.0
        return p_collective(s, c)

    lit_cache = {}
    def literal(u, d, c, coll):
        key = (u, d if (u == "each-heavy" or (u == "heavy" and not coll)) else None,
               c if (u == "together-heavy" or (u == "heavy" and coll)) else None)
        if key not in lit_cache:
            w = {s: p_state * truth(u, s, d, c, coll) for s in states}
            z = sum(w.values())
            lit_cache[key] = {s: x / z for s, x in w.items()}
        return lit_cache[key]

    n_speaker = 0
    post = {}
    for s in states:
        for d in dist_thetas:
            for c, pc in coll_theta.items():
                for coll in (True, False):
                    w = {}
                    for u in utts:
                        l = literal(u, d, c, coll)[s]
                        if l > 0:
                            w[u] = math.exp(alpha * (math.log(l) - cost[u]))
                    n_speaker += 1
                    p_heavy = w.get("heavy", 0) / sum(w.values())
                    weight = p_state * (p_coll if coll else 1 - p_coll) / len(dist_thetas) * pc * p_heavy
                    if weight > 0:
                        key = json.dumps({"coll": coll, "state": list(s)}, sort_keys=True)
                        post[key] = post.get(key, 0) + weight
    COUNTS.update(literal_tables=len(lit_cache), literal_cells=len(lit_cache) * len(states), speaker_tables=n_speaker,
                  speaker_cells=n_speaker * len(utts), listener_cells=n_speaker)
    z = sum(post.values())
    return {k: Fraction(v / z) for k, v in post.items()}
