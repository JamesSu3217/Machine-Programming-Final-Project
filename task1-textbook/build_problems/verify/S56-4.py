"""S56-4 Polya's urn, solved from the fact list in exact fractions (independent of the WebPPL program): the distribution
of the number of black balls drawn so far, updated draw by draw."""
import json
from fractions import Fraction as F


def solve(params):
    b0, w0, n = int(params["black0"]), int(params["white0"]), int(params["draws"])
    dist = {0: F(1)}                                   # black balls drawn so far -> probability
    for t in range(n):
        new = {}
        for k, p in dist.items():
            black, total = b0 + k, b0 + w0 + t
            new[k + 1] = new.get(k + 1, 0) + p * F(black, total)
            new[k] = new.get(k, 0) + p * F(total - black, total)
        dist = new
    return {json.dumps(k): p for k, p in dist.items()}
