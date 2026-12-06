"""S63-2 social inference about an urn (second instance: one other person's report), solved from the fact list in exact
fractions (independent of the WebPPL program)."""
import json
from fractions import Fraction as F
from math import comb


REPORTS = [("red", "high")]                     # the first of the source's four reports


def binom(k, n, p):
    return comb(n, k) * p ** k * (1 - p) ** (n - k)


def solve(params):
    n, k_self = int(params["nMarbles"]), int(params["selfData"])
    GRID = [F(str(x)) for x in params["grid"]]
    th = F(str(params["threshold"]))

    def other(k):                                   # an other person's report after seeing k red of n
        post = {p: binom(k, n, p) for p in GRID}
        z = sum(post.values())
        out = {}
        for p, w in post.items():
            for pred, pp in (("red", p), ("blue", 1 - p)):
                high = p >= th if pred == "red" else p <= 1 - th
                key = (pred, "high" if high else "low")
                out[key] = out.get(key, 0) + w / z * pp
        return out

    reports = {k: other(k) for k in range(n + 1)}
    post = {}
    for p in GRID:
        w = binom(k_self, n, p)
        for r in REPORTS:
            w *= sum(binom(k, n, p) * reports[k].get(r, 0) for k in range(n + 1))
        if w > 0:
            post[json.dumps(int(p) if p.denominator == 1 else float(p))] = w * F(1, len(GRID))
    return post


if __name__ == "__main__":
    d = solve({"grid": [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1], "nMarbles": 8, "selfData": 5, "threshold": 0.95})
    z = sum(d.values())
    print({k: round(float(v / z), 5) for k, v in d.items()}, float(sum(F(k) * v / z for k, v in d.items())))
