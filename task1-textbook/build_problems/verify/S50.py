"""S50 a digit transmitted through several stages, solved from the fact list in exact fractions (independent of the
WebPPL program): the number of changing stages is binomial, and the output is 0 exactly when it is even."""
import json
from fractions import Fraction as F
from math import comb


def solve(params):
    n = int(params["stages"])
    p = F(str(params["pChange"]))
    out = {}
    for k in range(n + 1):
        key = json.dumps({"output": k % 2, "changes": k}, sort_keys=True)
        out[key] = comb(n, k) * p ** k * (1 - p) ** (n - k)
    return out
