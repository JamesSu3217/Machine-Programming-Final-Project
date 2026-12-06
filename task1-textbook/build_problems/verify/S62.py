"""S62 waiting for HTH, solved from the fact list in exact fractions (independent of the WebPPL program): the
tosses are generated one at a time as strings, and the first occurrence of HTH is found by searching the string;
the probability of each string prefix is carried forward (sequences are grouped by their last two tosses)."""
import json
from fractions import Fraction as F


def solve(params):
    p = F(str(params["pHeads"]))
    T = int(params["maxTosses"])
    live = {"": F(1)}            # last two tosses (or fewer) of the sequences that have not shown HTH
    out = {}
    for n in range(1, T + 1):
        nxt = {}
        for tail, w in live.items():
            for c, q in (("H", p), ("T", 1 - p)):
                s = tail + c
                if s.endswith("HTH"):
                    key = json.dumps({"tosses": n, "found": True}, sort_keys=True)
                    out[key] = out.get(key, 0) + w * q
                else:
                    nxt[s[-2:]] = nxt.get(s[-2:], 0) + w * q
        live = nxt
    key = json.dumps({"tosses": T, "found": False}, sort_keys=True)
    out[key] = out.get(key, 0) + sum(live.values())
    return out
