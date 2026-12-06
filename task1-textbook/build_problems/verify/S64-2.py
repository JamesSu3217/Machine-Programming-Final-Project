"""S64-2 overinformativeness with a relaxed semantics (second instance: the small blue target with params["copies"] big
blue and as many big red objects), solved from the fact list (independent of the WebPPL program). The literal listener
uses exp(semantic value), so this one is computed in floating point."""
import json, math
from fractions import Fraction

UTTS = ["big", "small", "blue", "red", "big_blue", "small_blue", "big_red"]


def value(u, obj, size_sem, color_sem):
    def word(w):
        if w in ("red", "blue"):
            return color_sem if w == obj[1] else 1 - color_sem
        return size_sem if w == obj[0] else 1 - size_sem
    out = 1.0
    for w in u.split("_"):
        out *= word(w)
    return out


def solve(params):
    s, c, alpha = params["sizeSem"], params["colorSem"], params["alpha"]
    n = int(params["copies"])
    OBJECTS = [("small", "blue")] + [("big", "blue")] * n + [("big", "red")] * n
    def literal(u):
        w = [math.exp(value(u, o, s, c)) for o in OBJECTS]
        z = sum(w)
        return [x / z for x in w]
    target = OBJECTS.index(("small", "blue"))
    w = {u: literal(u)[target] ** alpha for u in UTTS}
    z = sum(w.values())
    return {json.dumps(u): Fraction(x / z) for u, x in w.items()}


if __name__ == "__main__":
    print({k: float(v) for k, v in solve({"sizeSem": 0.55, "colorSem": 0.95, "alpha": 35, "copies": 21}).items()})
