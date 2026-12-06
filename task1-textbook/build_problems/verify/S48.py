"""S48 Ehrenfest model with absorbing ends, solved from the fact list in exact fractions (independent of the WebPPL
program): the distribution of the number of balls in the first urn is carried forward one step at a time."""
import json
from fractions import Fraction as F


def solve(params):
    n, start, T = int(params["balls"]), int(params["start"]), int(params["maxSteps"])
    live = {start: F(1)}
    out = {}
    for t in range(T + 1):
        nxt = {}
        for k, w in live.items():
            if k in (0, n) or t == T:
                key = json.dumps({"end": k, "steps": t}, sort_keys=True)
                out[key] = out.get(key, 0) + w
                continue
            nxt[k - 1] = nxt.get(k - 1, 0) + w * F(k, n)
            nxt[k + 1] = nxt.get(k + 1, 0) + w * F(n - k, n)
        live = nxt
    return out
