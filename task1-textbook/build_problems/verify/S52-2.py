"""S52-2 scope ambiguity of "every horse didn't jump" (second instance, params["horses"] horses), solved from the fact
list in exact fractions (independent of the WebPPL program). Both utterances cost the same, so the speaker's weights
are P ** alpha (the cost cancels)."""
import json
from fractions import Fraction as F
from math import comb

UTTS = ["null", "every-not"]
SCOPES = ["surface", "inverse"]
QUDS = ["how many?", "all?", "none?"]
COUNT = {"normalizations": 0, "cells": 0}


def true_in(u, s, scope, n):
    if u == "null":
        return True
    return s == 0 if scope == "surface" else s < n


def answer(q, s, n):
    return s == n if q == "all?" else (s == 0 if q == "none?" else s)


def normalize(w, cells):
    COUNT["normalizations"] += 1
    COUNT["cells"] += cells
    z = sum(w.values())
    return {k: v / z for k, v in w.items() if v > 0}


def solve(params):
    COUNT.update(normalizations=0, cells=0)
    b = F(str(params["baserate"]))
    ps = F(str(params["pSurface"]))
    qp = dict(zip(QUDS, [F(str(x)) for x in params["qudPrior"]]))
    alpha = int(params["alpha"])
    n = int(params["horses"])
    STATES = list(range(n + 1))
    scope_p = {"surface": ps, "inverse": 1 - ps}
    state_p = {s: comb(n, s) * b ** s * (1 - b) ** (n - s) for s in STATES}     # number of the n horses that jumped

    L0 = {}
    for u in UTTS:
        for sc in SCOPES:
            for q in QUDS:
                w = {}
                for s in STATES:                       # the literal listener takes the three states as equally likely
                    if true_in(u, s, sc, n):
                        w[answer(q, s, n)] = w.get(answer(q, s, n), 0) + F(1, len(STATES))
                L0[(u, sc, q)] = normalize(w, len(STATES))
    S1 = {}
    for sc in SCOPES:
        for s in STATES:
            for q in QUDS:
                w = {u: F(1, 2) * L0[(u, sc, q)].get(answer(q, s, n), 0) ** alpha for u in UTTS}
                S1[(sc, s, q)] = normalize(w, len(UTTS))
    L1 = {}
    for u in UTTS:
        w = {}
        for s in STATES:
            for sc in SCOPES:
                for q in QUDS:
                    w[s] = w.get(s, 0) + state_p[s] * scope_p[sc] * qp[q] * S1[(sc, s, q)].get(u, 0)
        L1[u] = normalize(w, len(STATES) * len(SCOPES) * len(QUDS))
    state = int(params["observedState"])
    w = {u: F(1, 2) * L1[u].get(state, 0) for u in UTTS}
    S2 = normalize(w, len(UTTS))
    return {json.dumps(u): p for u, p in S2.items()}


if __name__ == "__main__":
    d = solve({"horses": 8, "baserate": 0.8, "pSurface": 0.65, "qudPrior": [0.25, 0.45, 0.3], "alpha": 4, "observedState": 1})
    print({k: float(v) for k, v in d.items()}, COUNT)
