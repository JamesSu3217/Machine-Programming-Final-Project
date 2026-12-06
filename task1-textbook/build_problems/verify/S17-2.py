"""S17 inferring the chocolate utility from a first pull of arm 0, solved from the fact list by dynamic programming
in floating point (the agent's choices use exp); independent of the WebPPL program."""
import math
from fractions import Fraction
from functools import lru_cache


SIZE = {}  # hand-computation count for answers.py: decision situations and their action cells


def solve(params):
    SIZE.update(normalizations=1, cells=21)
    T, champ, alpha = int(params["pulls"]) + 1, params["champagne"], params["alpha"]
    values = list(range(0, int(params["top"]) + 1)) + [int(params["extra"])]
    q0 = 1 - params["pNothing"]

    def solve_for(uc):
        util = {"start": 0, "chocolate": uc, "champagne": champ, "nothing": 0}

        @lru_cache(maxsize=None)
        def policy(q, loc, left):
            SIZE['normalizations'] += 1
            SIZE['cells'] += 2
            eus = [eu(q, loc, left, a) for a in (0, 1)]
            m = max(eus)
            w = [math.exp(alpha * (e - m)) for e in eus]
            return (w[0] / sum(w), w[1] / sum(w))

        @lru_cache(maxsize=None)
        def eu(q, loc, left, arm):
            total = 0.0
            for latent, pl in (("champagne", q), ("nothing", 1 - q)):
                if pl == 0:
                    continue
                u = util[loc]
                if left == 1:
                    total += pl * u
                    continue
                prize = "chocolate" if arm == 0 else latent
                nq = (1.0 if prize == "champagne" else 0.0) if arm == 1 else q
                pol = policy(nq, prize, left - 1)
                total += pl * (u + sum(pol[b] * eu(nq, prize, left - 1, b) for b in (0, 1)))
            return total

        return policy(q0, "start", T)[0]

    post = {str(v): solve_for(v) / len(values) for v in values}
    z = sum(post.values())
    return {k: Fraction(w / z) for k, w in post.items()}
