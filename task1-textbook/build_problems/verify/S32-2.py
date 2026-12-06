"""S32 conventions in repeated reference (dropping redundant modifiers), solved from the fact list (independent of
the WebPPL program). The speakers use exp(alpha ...), so this one is computed in floating point."""
import itertools, json, math
from fractions import Fraction

WORDS = ["type_a", "type_b", "color_a", "color_b"]
UTTS = WORDS + ["type_a color_a", "type_b color_b"]
COUNT = {"normalizations": 0, "cells": 0}


def norm(w, cells):
    COUNT["normalizations"] += 1
    COUNT["cells"] += cells
    z = sum(w)
    return [x / z for x in w]


def solve(params):
    COUNT.update(normalizations=0, cells=0)
    vals, ps, alpha, beta, rounds = params["vals"], params["ps"], params["alpha"], params["beta"], int(params["rounds"])
    lexica, prior = [], []
    for combo in itertools.product(range(len(vals)), repeat=len(WORDS)):
        p = 1.0
        for w, i in zip(WORDS, combo):
            p *= ps[i] if w.endswith("_a") else ps[len(ps) - 1 - i]
        lexica.append({w: vals[i] for w, i in zip(WORDS, combo)})
        prior.append(p)
    nw = {u: len(u.split()) for u in UTTS}
    L1 = []                                       # L1[lex][u] = [P(object 0), P(object 1)]
    S1 = []                                       # S1[lex][obj][u]
    for lex in lexica:
        def fit(u, obj):
            out = 1.0
            for w in u.split():
                out *= lex[w] if obj == 1 else 1 - lex[w]
            return out
        l0 = {u: norm([fit(u, 0), fit(u, 1)], 2) for u in UTTS}
        s1 = [dict(zip(UTTS, norm([math.exp(alpha * math.log(l0[u][o]) - beta * nw[u]) for u in UTTS], len(UTTS))))
              for o in (0, 1)]
        l1 = {u: norm([s1[0][u], s1[1][u]], 2) for u in UTTS}
        S1.append(s1)
        L1.append(l1)
    n = len(lexica)
    cache = {}

    def posteriors(data):
        """(speaker's posterior, listener's posterior) over lexica after the history data (a tuple)."""
        if data in cache:
            return cache[data]
        if not data:
            out = (prior[:], prior[:])
        else:
            ps_, pl_ = posteriors(data[:-1])
            u, r = data[-1]
            out = (norm([ps_[i] * L1[i][u][r] for i in range(n)], n), norm([pl_[i] * S1[i][r][u] for i in range(n)], n))
        cache[data] = out
        return out

    dist = {}

    def go(data, p):
        if len(data) == rounds:
            key = json.dumps([{"utt": u, "response": r} for u, r in data], sort_keys=True)
            dist[key] = dist.get(key, 0) + p
            return
        post_s, post_l = posteriors(data)
        w = []
        for u in UTTS:
            pmix = sum(post_s[i] * L1[i][u][0] for i in range(n))
            w.append(math.exp(alpha * math.log(pmix) - beta * nw[u]))
        spk = norm(w, len(UTTS))
        for u, pu in zip(UTTS, spk):
            lis = [sum(post_l[i] * L1[i][u][r] for i in range(n)) for r in (0, 1)]
            for r in (0, 1):
                go(data + ((u, r),), p * pu * lis[r])

    go((), 1.0)
    return {k: Fraction(v) for k, v in dist.items()}


if __name__ == "__main__":
    d = solve({"vals": [0.01, 0.25, 0.5, 0.75, 0.99], "ps": [0.3, 0.25, 0.2, 0.15, 0.1], "alpha": 5, "beta": 1,
               "rounds": 2})
    print(len(d), float(sum(v for k, v in d.items() if " " in json.loads(k)[1]["utt"])), COUNT)
