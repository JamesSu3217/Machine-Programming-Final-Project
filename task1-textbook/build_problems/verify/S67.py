"""S67 ultimatum game with a learned alpha, solved from the fact list (independent of the WebPPL program) in floating
point, because the proposer's weights use exp and fractional powers: the posterior over alpha after the rejection,
then the mixture of the soft-maximizing second offers."""
import json
import math
from fractions import Fraction


def solve(params):
    pie, offer1 = int(params["pie"]), int(params["offer1"])
    alphas = [params["alphaMin"] + i * params["alphaStep"] for i in range(int(params["alphaCount"]))]
    assert abs(alphas[-1] - params["alphaMax"]) < 1e-9
    post = {a: 1 - (offer1 / pie) ** a for a in alphas}            # chance of the observed rejection
    z = sum(post.values())
    out = {}
    for a, w in post.items():
        weights = []
        for x in range(pie + 1):
            p = (x / pie) ** a
            weights.append(p * math.exp(pie - x) + (1 - p))
        zz = sum(weights)
        for x in range(pie + 1):
            out[json.dumps(x)] = out.get(json.dumps(x), 0.0) + w / z * weights[x] / zz
    return {k: Fraction(v) for k, v in out.items()}
