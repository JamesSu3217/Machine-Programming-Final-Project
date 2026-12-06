"""S35 election survey, solved from the fact list in exact fractions (independent of the WebPPL program).
P(p, j | k) is proportional to p^k (1 - p)^(n - k) * C(n, j) p^j (1 - p)^(n - j) (the prior is uniform)."""
import json
from fractions import Fraction as F
from math import comb


def solve(params):
    n, k = int(params["n"]), int(params["k"])
    dist = {}
    for p_v in params["grid"]:
        p = F(str(p_v))
        like = p ** k * (1 - p) ** (n - k)
        if not like:
            continue
        for j in range(n + 1):
            w = like * comb(n, j) * p ** j * (1 - p) ** (n - j)
            if w:
                dist[json.dumps({"nextSupporters": j, "p": p_v}, sort_keys=True)] = w
    return dist
