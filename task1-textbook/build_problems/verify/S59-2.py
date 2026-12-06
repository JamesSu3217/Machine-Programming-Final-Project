"""S59-2 adjective ordering, the parameter exploration (which sets and error rates make the reverse order better), second
instance (rows of 2 boxes, six error rates), solved from the fact list in exact fractions (independent of the WebPPL
program)."""
import itertools, json
from fractions import Fraction as F

BOXES = [(True, True), (True, False), (False, True), (False, False)]      # (brown, small)
COUNT = {"normalizations": 0, "cells": 0, "near_ties": 0}


def success(first, second, others, eps_first, eps_second, step):
    """Probability that the small brown box survives restriction by `first` then by `second` (both "brown" or
    "small"); others: the other boxes as (brown, small) pairs; eps_*: the minimum error rates."""
    idx = {"brown": 0, "small": 1}
    n = len(others) + 1
    e1 = eps_first + (n - 1) * step
    total = F(0)
    for keep in itertools.product((True, False), repeat=len(others)):
        p = F(1)
        for box, k in zip(others, keep):
            q = (1 - e1) if box[idx[first]] else e1
            p *= q if k else 1 - q
        m = 1 + sum(keep)
        total += p * (1 - (eps_second + (m - 1) * step))
    return (1 - e1) * total


def solve(params):
    COUNT.update(normalizations=0, cells=0, near_ties=0)
    pb, ps = F(str(params["pBrown"])), F(str(params["pSmall"]))
    eps = [F(str(x)) for x in params["epsBins"]]
    step = F(str(params["epsStep"]))
    cards = [int(c) for c in params["cards"]]
    pbox = {(b, s): (pb if b else 1 - pb) * (ps if s else 1 - ps) for b, s in BOXES}
    cache = {}
    out = {}
    for n in cards:
        for boxes in itertools.product(BOXES, repeat=n):
            if sum(1 for b in boxes if b == (True, True)) != 1:
                continue
            pset = F(1, len(cards))
            for b in boxes:
                pset *= pbox[b]
            others = tuple(sorted(b for b in boxes if b != (True, True)))
            key = json.dumps([{"brown": b, "small": s} for b, s in boxes])
            for se in eps:
                for be in eps:
                    if not se > be:
                        continue
                    ck = (others, se, be)
                    if ck not in cache:
                        cache[ck] = (success("brown", "small", others, be, se, step),
                                     success("small", "brown", others, se, be, step))
                    d, r = cache[ck]
                    if abs(d - r) < F(1, 10 ** 9) and d != r:
                        COUNT["near_ties"] += 1
                    if d < r:
                        out[key] = out.get(key, 0) + pset * F(1, len(eps) ** 2)
    return out


if __name__ == "__main__":
    import sys
    cards = [int(x) for x in sys.argv[1:]] or [2]
    d = solve({"pBrown": 0.2, "pSmall": 0.95, "epsBins": [0.01, 0.162, 0.314, 0.466, 0.618, 0.77], "epsStep": 0.04,
               "cards": cards})
    z = sum(d.values())
    more_brown = sum(v for k, v in d.items() if sum(b["brown"] for b in json.loads(k)) > sum(b["small"] for b in json.loads(k)))
    print(len(d), float(more_brown / z), COUNT)
    for k, v in sorted(d.items(), key=lambda kv: -kv[1])[:8]:
        print(round(float(v / z), 5), k)
