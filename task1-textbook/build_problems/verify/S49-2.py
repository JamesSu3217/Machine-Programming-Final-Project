"""S49 gradable adjective "expensive" with an unknown threshold (problang chapter 5), solved from the fact list
(independent of the WebPPL program). The speaker uses exp and log, so this one is computed in floating point.
COUNTS records the normalizations and table sizes for the fact list's knobs."""
import json, math
from fractions import Fraction

COUNTS = {}


def solve(params):
    prices, prior = list(params["prices"]), list(params["pricePrior"])
    alpha, cost_exp = params["alpha"], params["costExpensive"]
    thetas = prices                                    # the threshold is equally likely to be each price
    cost = {"expensive": cost_exp, "nothing": 0.0}

    def literal(u, theta):
        w = [p if (u == "nothing" or x >= theta) else 0.0 for x, p in zip(prices, prior)]
        z = sum(w)
        return [v / z for v in w]

    lit = {("expensive", t): literal("expensive", t) for t in thetas}
    lit["nothing"] = literal("nothing", None)
    post = {}
    n_speaker = 0
    for i, x in enumerate(prices):
        for t in thetas:
            w = {}
            for u in ("expensive", "nothing"):
                l = lit[("expensive", t)][i] if u == "expensive" else lit["nothing"][i]
                if l > 0:
                    w[u] = math.exp(alpha * (math.log(l) - cost[u]))
            n_speaker += 1
            weight = prior[i] / len(thetas) * w.get("expensive", 0) / sum(w.values())
            if weight > 0:
                key = json.dumps({"price": x, "theta": t}, sort_keys=True)
                post[key] = post.get(key, 0) + weight
    COUNTS.update(literal_tables=len(lit), literal_cells=len(lit) * len(prices), speaker_tables=n_speaker,
                  speaker_cells=2 * n_speaker, listener_cells=len(prices) * len(thetas))
    z = sum(post.values())
    return {k: Fraction(v / z) for k, v in post.items()}
