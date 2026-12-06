"""S26 hyperbole with QUDs, solved from the fact list (independent of the WebPPL program). The speaker's cost
enters as exp(-alpha c), which is irrational, so this one is computed in floating point."""
import json, math
from fractions import Fraction

GOALS = ["price", "valence", "priceValence", "approxPrice", "approxPriceValence"]


def solve(params):
    prices = list(params["prices"])
    r = params["roundTo"]
    prior, high, goal_prior = params["pricePrior"], params["tooHigh"], params["goalPrior"]
    cost_precise, alpha = params["preciseCost"], params["alpha"]
    approx = lambda x: r * math.floor(x / r + 0.5)
    level = lambda x: prices.index(x) // 2

    def answer(goal, price, valence):
        return {"price": (price,), "valence": (valence,), "priceValence": (price, valence),
                "approxPrice": (approx(price),), "approxPriceValence": (approx(price), valence)}[goal]

    def literal(x, goal):                     # the price is exactly x; the opinion follows F3
        out = {}
        for v in (True, False):
            p = high[level(x)] if v else 1 - high[level(x)]
            a = answer(goal, x, v)
            out[a] = out.get(a, 0) + p
        return out

    def speaker(price, valence, goal):
        w = {}
        for x in prices:
            p = literal(x, goal).get(answer(goal, price, valence), 0)
            if p > 0:
                c = 0 if x == approx(x) else cost_precise
                w[x] = p ** alpha * math.exp(-alpha * c)
        z = sum(w.values())
        return {x: y / z for x, y in w.items()}

    heard = prices[8]
    post = {}
    for i, price in enumerate(prices):
        for valence in (True, False):
            pv = high[level(price)] if valence else 1 - high[level(price)]
            for g, goal in enumerate(GOALS):
                w = prior[i] * pv * goal_prior[g] * speaker(price, valence, goal).get(heard, 0)
                key = json.dumps({"price": price, "tooHigh": valence}, sort_keys=True)
                post[key] = post.get(key, 0) + w
    z = sum(post.values())
    return {k: Fraction(v / z) for k, v in post.items() if v > 0}
