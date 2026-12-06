"""S34 estimating causal power, solved from the fact list in exact fractions (independent of the WebPPL program).
With C present, E occurs with probability 1 - (1 - cp)(1 - b); with C absent, with probability b."""
import json
from fractions import Fraction as F


def solve(params):
    grid = params["grid"]
    n, k = int(params["withC"]), int(params["eWithC"])
    dist = {}
    for cp_v in grid:
        for b_v in grid:
            cp, b = F(str(cp_v)), F(str(b_v))
            e_with_c = 1 - (1 - cp) * (1 - b)
            w = e_with_c ** k * (1 - e_with_c) ** (n - k) * (1 - b)   # the trial without C has no E
            if w:
                dist[json.dumps({"background": b_v, "causal_power": cp_v}, sort_keys=True)] = w
    return dist
