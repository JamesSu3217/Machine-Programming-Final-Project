"""S28 scientists' models of people, solved from the fact list in exact fractions (independent of the WebPPL
program): each model's predictive distribution, then the scientist's posterior."""
from fractions import Fraction as F
from math import comb


def binom(n, p, k):
    return comb(n, k) * p ** k * (1 - p) ** (n - k)


def predictive(prior, params):
    n, h, m = int(params["spins"]), int(params["heads"]), int(params["predict"])
    post = {p: w * binom(n, p, h) for p, w in prior.items()}
    z = sum(post.values())
    return [sum(w / z * binom(m, p, k) for p, w in post.items()) for k in range(m + 1)]


def solve(params):
    grid = [F(str(x)) for x in params["grid"]]
    same, fair = F(str(params["pSame"])), F(str(params["fair"]))
    obs = {p: F(1, len(grid)) for p in grid}
    skep = {p: (1 - same) / len(grid) for p in grid}
    skep[fair] = skep.get(fair, 0) + same
    out = {}
    for name, prior, w in (("observerModel", obs, F(str(params["pObserver"]))),
                           ("skepticalModel", skep, 1 - F(str(params["pObserver"])))):
        pred = predictive(prior, params)
        for d in params["data"]:
            w *= pred[int(d)]
        out['"%s"' % name] = w
    return out
