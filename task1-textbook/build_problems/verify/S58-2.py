"""S58 Smith's mixed strategy, solved from the fact list in exact fractions (independent of the WebPPL program):
the distribution of Smith's fortune is carried forward one bet at a time."""
import json
from fractions import Fraction as F


def solve(params):
    start, bail, half, T = (int(params[k]) for k in ("start", "bail", "half", "maxBets"))
    p = F(str(params["pWin"]))

    def stake(i):
        return min(i, half - i) if i < half else min(i, bail - i)

    live = {start: F(1)}
    out = {}
    for t in range(T + 1):
        nxt = {}
        for i, w in live.items():
            if i in (0, bail) or t == T:
                key = json.dumps({"fortune": i, "bets": t}, sort_keys=True)
                out[key] = out.get(key, 0) + w
                continue
            a = stake(i)
            nxt[i + a] = nxt.get(i + a, 0) + w * p
            nxt[i - a] = nxt.get(i - a, 0) + w * (1 - p)
        live = nxt
    return out
