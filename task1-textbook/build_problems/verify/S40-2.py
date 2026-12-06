"""S40-2 generic interpretation, solved from the fact list (independent of the WebPPL program). The Beta weights
are powers with non-integer exponents, so this one is computed in floating point. The returned value is the number
of the prevalence's part (1 to nBins)."""
import json
from fractions import Fraction


def solve(params):
    n = int(params["nBins"])
    xs = [(2 * i - 1) / (2 * n) for i in range(1, n + 1)]            # midpoint of part i
    thetas = [Fraction(k, n) for k in range(1, n)]                     # boundaries between neighboring parts

    def beta(g, d):
        a, b = g * d, (1 - g) * d
        w = [x ** (a - 1) * (1 - x) ** (b - 1) for x in xs]
        z = sum(w)
        return [v / z for v in w]

    stable, transient = beta(params["stableMean"], params["stableConc"]), beta(params["transientMean"], params["transientConc"])
    phi = params["potential"]
    post = {}
    for i in range(1, n + 1):
        prior = phi * stable[i - 1] + (1 - phi) * transient[i - 1]
        true_share = sum(1 for t in thetas if Fraction(2 * i - 1, 2 * n) > t) / len(thetas)   # threshold uniform
        w = prior * true_share
        if w > 0:
            post[json.dumps(i)] = w
    z = sum(post.values())
    return {k: Fraction(v / z) for k, v in post.items()}
