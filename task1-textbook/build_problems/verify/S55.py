"""S55 episodic or habitual reading, the pragmatic listener, solved from the fact list (independent of the WebPPL
program). The priors use Beta shapes with real exponents and the speaker uses exp(-cost), so this one is computed in
floating point."""
import json, math
from fractions import Fraction

COUNT = {"normalizations": 0, "cells": 0}


def norm(w, cells):
    COUNT["normalizations"] += 1
    COUNT["cells"] += cells
    z = sum(w.values())
    return {k: v / z for k, v in w.items() if v > 0}


def beta_table(g, d, xs):
    a, b = g * d, (1 - g) * d
    return norm({v: x ** (a - 1) * (1 - x) ** (b - 1) for v, x in enumerate(xs, 1)}, len(xs))


def solve(params):
    COUNT.update(normalizations=0, cells=0)
    VALUES = list(range(1, int(params["maxValue"]) + 1))
    xs = params["xs"]
    g, phi, pt, alpha = params["gDuration"], params["phi"], params["pTimeframe"], params["alpha"]
    dur = beta_table(g, params["beta"], xs)
    many = beta_table(1 - g, params["beta"], xs)
    one = beta_table(params["gOne"], params["gamma"], xs)
    nev = {n: phi * many.get(n, 0) + (1 - phi) * one.get(n, 0) for n in VALUES}
    prior = {(n, d): nev[n] * dur.get(d, 0) for n in VALUES for d in VALUES}
    utts = VALUES + ["null"]
    uprior = {u: (pt / len(VALUES) if u != "null" else 1 - pt) for u in utts}
    cost = {u: (params["costNull"] if u == "null" else params["costTimeframe"]) for u in utts}

    def true_in(u, et, n, d):
        if u == "null":
            return True
        return u <= n * d and (n == 1 if et == "episodic" else n > 1)

    L0 = {}
    for u in utts:
        for et in ("episodic", "habitual"):
            L0[(u, et)] = norm({s: p for s, p in prior.items() if true_in(u, et, *s)}, len(prior))
    heard = params["heardTimeframe"]
    post = {}
    for et in ("episodic", "habitual"):
        for s, p in prior.items():
            if p == 0:
                continue
            w = {}
            for u in utts:
                q = L0[(u, et)].get(s, 0)
                if q > 0:
                    w[u] = uprior[u] * math.exp(alpha * math.log(q) - cost[u])
            spk = norm(w, len(utts))
            if spk.get(heard, 0) > 0:
                post[json.dumps({"eventType": et, "numEvents": s[0], "eventDuration": s[1]}, sort_keys=True)] = \
                    0.5 * p * spk[heard]
    COUNT["normalizations"] += 1
    COUNT["cells"] += 2 * len(prior)
    z = sum(post.values())
    return {k: Fraction(v / z) for k, v in post.items()}


if __name__ == "__main__":
    d = solve({"maxValue": 10, "xs": [0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.95], "gDuration": 0.85, "beta": 7, "gOne": 0.1, "gamma": 20, "phi": 0.2, "pTimeframe": 0.95, "alpha": 1,
               "costNull": 2, "costTimeframe": 1, "heardTimeframe": 10})
    print(sum(float(v) for k, v in d.items() if "episodic" in k), len(d), COUNT)
