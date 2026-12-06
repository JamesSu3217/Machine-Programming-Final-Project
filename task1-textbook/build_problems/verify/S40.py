"""S40 generic interpretation, solved from the fact list (independent of the WebPPL program). The Beta weights
are powers with non-integer exponents, so this one is computed in floating point."""
import json
from fractions import Fraction


def solve(params):
    xs, thetas = list(params["bins"]), list(params["thresholds"])
    assert len(xs) == 10 and len(thetas) == 9

    def beta(g, d):
        a, b = g * d, (1 - g) * d
        w = [x ** (a - 1) * (1 - x) ** (b - 1) for x in xs]
        z = sum(w)
        return [v / z for v in w]

    stable, transient = beta(params["stableMean"], params["stableConc"]), beta(params["transientMean"], params["transientConc"])
    phi = params["potential"]
    post = {}
    for i, x in enumerate(xs):
        prior = phi * stable[i] + (1 - phi) * transient[i]
        true_share = sum(1 for t in thetas if x > t) / len(thetas)     # threshold uniform over the nine values
        w = prior * true_share
        if w > 0:
            post[json.dumps(x)] = w
    z = sum(post.values())
    return {k: Fraction(v / z) for k, v in post.items()}
