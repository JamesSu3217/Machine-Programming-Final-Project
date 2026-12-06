"""S27 social meaning, the value speaker, solved from the fact list (independent of the WebPPL program). The value
system uses exp(alpha' s), so this one is computed in floating point."""
import json, math
from fractions import Fraction

PERSONAE = [("stern", True, False), ("cool", True, True), ("asshole", False, False), ("doofus", False, True)]


def fits(variant, comp, friend):
    return (comp or not friend) if variant == "ng" else (not comp or friend)


def solve(params):
    prior, mu = params["prior"], params["mu"]
    def literal(variant):
        w = {p[0]: prior[i] for i, p in enumerate(PERSONAE) if fits(variant, p[1], p[2])}
        z = sum(w.values())
        return {k: x / z for k, x in w.items()}
    out = {}
    pd = [prior[i] * math.exp(params["alphaValue"] * mu[i]) for i in range(4)]
    zp = sum(pd)
    for i, (name, comp, friend) in enumerate(PERSONAE):
        w = {v: literal(v).get(name, 0) ** params["alpha"] for v in ("n", "ng")}
        z = sum(w.values())
        for v in ("n", "ng"):
            if w[v] > 0:
                out[json.dumps({"persona": name, "variant": v}, sort_keys=True)] = pd[i] / zp * w[v] / z
    return {k: Fraction(v) for k, v in out.items()}
