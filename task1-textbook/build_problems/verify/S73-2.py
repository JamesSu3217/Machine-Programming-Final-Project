"""S73 waiting for a strong team, solved from the fact list in exact fractions (independent of the WebPPL
program): for each school, the probability of each year count is found by carrying forward the chance of being
average or weak without a strong year yet; the two schools are independent, so their results multiply."""
import json
from fractions import Fraction as F


def one(start, P, Y):
    out = {}
    live = {start: F(1)}
    for n in range(1, Y + 1):
        nxt = {}
        for s, w in live.items():
            for t, q in zip(("strong", "average", "weak"), P[s]):
                if q == 0:
                    continue
                if t == "strong":
                    out[(n, True)] = out.get((n, True), 0) + w * q
                else:
                    nxt[t] = nxt.get(t, 0) + w * q
        live = nxt
    out[(Y, False)] = sum(live.values())
    return out


def solve(params):
    P = {k: [F(str(x)) for x in params[name]] for k, name in
         (("strong", "fromStrong"), ("average", "fromAverage"), ("weak", "fromWeak"))}
    Y = int(params["years"])
    a, b = one("strong", P, Y), one("weak", P, Y)
    out = {}
    for (na, fa), pa in a.items():
        for (nb, fb), pb in b.items():
            key = json.dumps({"x": {"years": na, "strong": fa}, "y": {"years": nb, "strong": fb}}, sort_keys=True)
            out[key] = pa * pb
    return out
