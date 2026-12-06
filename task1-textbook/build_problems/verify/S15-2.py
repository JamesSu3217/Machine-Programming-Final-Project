"""S15 drunkard's walk, solved from the fact list in exact fractions (independent of the WebPPL program): the
distribution of the position is carried forward one move at a time."""
import json
from fractions import Fraction as F


def solve(params):
    last, start, T = int(params["last"]), int(params["start"]), int(params["maxMoves"])
    p = F(str(params["pRight"]))
    live = {start: F(1)}
    out = {}
    for t in range(T + 1):
        nxt = {}
        for pos, w in live.items():
            if pos in (0, last) or t == T:
                key = json.dumps({"end": pos, "moves": t}, sort_keys=True)
                out[key] = out.get(key, 0) + w
                continue
            nxt[pos + 1] = nxt.get(pos + 1, 0) + w * p
            nxt[pos - 1] = nxt.get(pos - 1, 0) + w * (1 - p)
        live = nxt
    return out
