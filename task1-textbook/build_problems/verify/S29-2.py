"""S29 naive or sophisticated hyperbolic discounter, solved from the fact list by dynamic programming in floating
point (choices use exp); independent of the WebPPL program."""
import json, math
from fractions import Fraction
from functools import lru_cache
from itertools import product

ROWS = ["####V#", "###...", "##D.#.", "###.#.", "###...", "###.#N", "....##", "S##.##"]
NAMES = {"V": "Veg", "D": "Donut N", "N": "Noodle", "S": "Donut S"}
DELTA = {"l": (-1, 0), "r": (1, 0), "u": (0, 1), "d": (0, -1)}
# (square, previous square, time units already used, steps at the restaurant, walk ends, move); time left = T - used
OBSERVED = [((3, 1), None, 0, -1, False, "u"), ((3, 2), (3, 1), 1, -1, False, "u"), ((3, 3), (3, 2), 2, -1, False, "u"),
            ((3, 4), (3, 3), 3, -1, False, "u"), ((3, 5), (3, 4), 4, -1, False, "l"), ((2, 5), (3, 5), 5, 0, False, "l"),
            ((2, 5), (2, 5), 5, 1, True, "l")]


def cell(loc):
    return ROWS[7 - loc[1]][loc[0]]


def feature(loc):
    return NAMES.get(cell(loc))


def allowed(loc):
    return 0 <= loc[0] < 6 and 0 <= loc[1] < 8 and cell(loc) != "#"


SIZE = {}  # hand-computation count for answers.py: decision situations and their action cells


def solve(params):
    SIZE.update(normalizations=1, cells=len(params['values']) ** 4 * 2)
    stay, k, alpha, tc = params["stay"], params["k"], params["alpha"], params["timeCost"]

    def transition(s, a):
        loc, prev, left, tar, end = s
        if feature(loc):
            return (loc, loc, left, tar + 1, tar + 1 >= stay - 1)
        nleft = left - 1
        t = (loc[0] + DELTA[a][0], loc[1] + DELTA[a][1])
        nloc = t if allowed(t) else loc
        nend = end if nleft > 1 else True
        if feature(nloc):
            return (nloc, loc, nleft, 0, nend or stay - 1 <= 0)
        return (nloc, loc, nleft, -1, nend)

    def actions(s):
        out = [a for a in "lrud" if transition(s, a)[0] != s[0] and not (s[1] is not None and transition(s, a)[0] == s[1])]
        return out if out else ["l"]

    def likelihood(table, naive):
        def utility(s):
            f = feature(s[0])
            return table[f][s[3]] if f else tc

        @lru_cache(maxsize=None)
        def policy(s, delay):
            SIZE['normalizations'] += 1
            SIZE['cells'] += len(actions(s))
            eus = {a: eu(s, a, delay) for a in actions(s)}
            m = max(eus.values())
            w = {a: math.exp(alpha * (e - m)) for a, e in eus.items()}
            z = sum(w.values())
            return tuple((a, x / z) for a, x in w.items())

        @lru_cache(maxsize=None)
        def eu(s, a, delay):
            u = utility(s) / (1 + k * delay)
            if s[4]:
                return u
            nxt = transition(s, a)
            return u + sum(q * eu(nxt, b, delay + 1) for b, q in policy(nxt, delay + 1 if naive else 0))

        total = 1.0
        for loc, prev, used, tar, end, a in OBSERVED:
            total *= dict(policy((loc, prev, int(params["T"]) - used, tar, end), 0)).get(a, 0.0)
        return total

    vals = params["values"]
    out = {}
    for d1, d2, v1, v2 in product(vals, repeat=4):
        table = {"Donut N": (d1, d2), "Donut S": (d1, d2), "Veg": (v1, v2), "Noodle": tuple(params["noodle"])}
        for typ in ("naive", "sophisticated"):
            w = likelihood(table, typ == "naive") / (len(vals) ** 4 * 2)
            if w > 0:
                key = json.dumps({"type": typ, "vegMinusDonut": (v1 + v2) - (d1 + d2)}, sort_keys=True)
                out[key] = out.get(key, 0) + w
    z = sum(out.values())
    return {kk: Fraction(v / z) for kk, v in out.items()}
