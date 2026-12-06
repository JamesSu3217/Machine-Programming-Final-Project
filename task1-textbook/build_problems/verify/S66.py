"""S66 incremental RSA, solved from the fact list in exact fractions (independent of the WebPPL program)."""
import json
from fractions import Fraction as F

TRUE_OF = {"red": {"R1", "R3"}, "dress": {"R1", "R2"}, "object": {"R1", "R2", "R3"},
           "STOP": {"R1", "R2", "R3"}, "START": {"R1", "R2", "R3"}}
OBJECTS = ["R1", "R2", "R3"]
WORDS = ["red", "dress", "object", "STOP", "START"]
UTTS = [["START", "dress", "STOP"], ["START", "red", "dress", "STOP"], ["START", "red", "object", "STOP"]]
COUNT = {"normalizations": 0, "cells": 0}


def value(s, o):
    conts = [u for u in UTTS if u[:len(s)] == s]
    return F(sum(all(o in TRUE_OF[w] for w in u) for u in conts), len(conts))


def literal(s):
    COUNT["normalizations"] += 1
    COUNT["cells"] += len(OBJECTS)
    w = {o: value(s, o) for o in OBJECTS}
    z = sum(w.values())
    return {o: x / z for o, x in w.items()}


def solve(params):
    COUNT.update(normalizations=0, cells=0)
    alpha, target = int(params["alpha"]), "R1"
    cache = {}
    def L0(s):
        if tuple(s) not in cache:
            cache[tuple(s)] = literal(s)
        return cache[tuple(s)]
    def word_speaker(c):
        COUNT["normalizations"] += 1
        COUNT["cells"] += len(WORDS)
        allowed = [w for w in WORDS if any(u[:len(c) + 1] == c + [w] for u in UTTS)]
        wts = {w: L0(c + [w])[target] ** alpha for w in allowed}
        z = sum(wts.values())
        return {w: x / z for w, x in wts.items() if x > 0}
    out = {}
    def go(c, p):
        for w, q in word_speaker(c).items():
            if w == "STOP":
                key = json.dumps(" ".join(c + [w]))
                out[key] = out.get(key, 0) + p * q
            else:
                go(c + [w], p * q)
    go(["START"], F(1))
    return out


if __name__ == "__main__":
    print({k: str(v) for k, v in solve({"alpha": 1, "target": "R1"}).items()}, COUNT)
