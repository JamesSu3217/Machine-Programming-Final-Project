"""S37 inferring a bandit agent's utilities and belief from pulls of arm 0, solved from the fact list by dynamic
programming over (kind, belief about arm 1, pulls left) in floating point (the agent's choices use exp); independent
of the WebPPL program."""
import json, math
from fractions import Fraction
from functools import lru_cache


SIZE = {}  # hand-computation count: decision situations and their action cells (plus the outer posterior)


def solve(params):
    SIZE.update(normalizations=1, cells=4)
    pulls, alpha, high, low = int(params["pulls"]), params["alpha"], params["high"], params["low"]

    def make_policy(likes_chocolate):
        util = {"chocolate": high if likes_chocolate else low,
                "champagne": low if likes_chocolate else high, "nothing": 0}

        @lru_cache(maxsize=None)
        def policy(q, left):
            SIZE['normalizations'] += 1
            SIZE['cells'] += 2
            eus = [eu(q, left, a) for a in (0, 1)]
            m = max(eus)
            w = [math.exp(alpha * (e - m)) for e in eus]
            return (w[0] / sum(w), w[1] / sum(w))

        @lru_cache(maxsize=None)
        def eu(q, left, arm):
            total = 0.0
            for arm1, pl in (("champagne", q), ("nothing", 1 - q)):
                if pl == 0:
                    continue
                prize = "chocolate" if arm == 0 else arm1
                u = util[prize]
                if left > 1:
                    nq = (1.0 if prize == "champagne" else 0.0) if arm == 1 else q
                    pol = policy(nq, left - 1)
                    u += sum(pol[b] * eu(nq, left - 1, b) for b in (0, 1))
                total += pl * u
            return total

        return policy

    out = {}
    for likes in (False, True):
        policy = make_policy(likes)
        for informed in (False, True):
            prior = ((1 - params["pChampagneLover"]) if likes else params["pChampagneLover"]) * \
                    (params["pInformed"] if informed else 1 - params["pInformed"])
            q = 1.0 if informed else params["pBelief"]
            lik = 1.0
            for left in range(pulls, 0, -1):          # arm 0 every time: the belief does not change
                lik *= policy(q, left)[0]
            key = json.dumps({"isInformed": informed, "likesChocolate": likes}, sort_keys=True)
            if prior * lik > 0:
                out[key] = prior * lik
    z = sum(out.values())
    return {k: Fraction(v / z) for k, v in out.items()}


if __name__ == "__main__":
    p = {"pulls": 4, "high": 5, "low": 3, "pChampagneLover": 0.5, "pInformed": 0.5, "pBelief": 0.05, "alpha": 1000}
    d = solve(p)
    print({k: float(v) for k, v in d.items()}, SIZE)
