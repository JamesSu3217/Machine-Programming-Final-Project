"""S75 tank duel, solved from the fact list in exact fractions (independent of the WebPPL program): the
distribution of the set of tanks left is carried forward one round at a time; in a round, each tank still in the
duel survives unless at least one of the tanks aiming at it hits."""
import json
from fractions import Fraction as F
from itertools import product


def solve(params):
    names = ["A", "B", "C", "D"]
    hit = {t: F(str(x)) for t, x in zip(names, params["hit"])}
    strength = sorted(names, key=lambda t: -hit[t])
    T = int(params["maxRounds"])
    live = {tuple(names): F(1)}
    out = {}

    def add(left, n, w):
        key = json.dumps({"left": list(left), "rounds": n}, sort_keys=True)
        out[key] = out.get(key, 0) + w

    for n in range(T + 1):
        nxt = {}
        for left, w in live.items():
            if len(left) <= 1 or n == T:
                add(left, n, w)
                continue
            order = [t for t in strength if t in left]
            aims = {t: (order[1] if t == order[0] else order[0]) for t in left}
            for shots in product((True, False), repeat=len(left)):
                p = F(1)
                destroyed = set()
                for t, s in zip(left, shots):
                    p *= hit[t] if s else 1 - hit[t]
                    if s:
                        destroyed.add(aims[t])
                rest = tuple(t for t in left if t not in destroyed)
                nxt[rest] = nxt.get(rest, 0) + w * p
        live = nxt
    return out
