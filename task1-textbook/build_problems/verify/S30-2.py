"""S30 Monty Hall with a random Monty and n doors, solved from the fact list in exact fractions (independent of the
WebPPL program): every (Alice's door, prize door, Monty's door, door switched to)."""
import json
from fractions import Fraction as F


def solve(params):
    n = int(params["doors"])
    doors = range(1, n + 1)
    out = {}
    for a in doors:
        for p in doors:
            for m in doors:
                if m in (a, p):
                    continue
                others = [d for d in doors if d not in (a, m)]
                for s in others:
                    w = F(1, n ** 3) / len(others)
                    key = json.dumps({"stayWins": a == p, "switchWins": s == p}, sort_keys=True)
                    out[key] = out.get(key, 0) + w
    return out
