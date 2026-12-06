"""S02 hiking with wind, solved from the fact list by dynamic programming over (square, steps left), in floating
point because the agent's choices use exp (independent of the WebPPL program)."""
import math
from fractions import Fraction
from functools import lru_cache

WALLS = {(1, 2), (1, 3), (3, 2)}
DELTA = {"l": (-1, 0), "r": (1, 0), "u": (0, 1), "d": (0, -1)}
ORTH = {"u": "lr", "d": "lr", "l": "ud", "r": "ud"}
NAMES = {"l": "left", "r": "right", "u": "up", "d": "down"}


def feature(loc):
    if loc == (2, 2):
        return "West"
    if loc == (4, 2):
        return "East"
    if loc[1] == 0:
        return "Hill"
    return None


def allowed(loc):
    return 0 <= loc[0] < 5 and 0 <= loc[1] < 5 and loc not in WALLS


def move(loc, a):
    t = (loc[0] + DELTA[a][0], loc[1] + DELTA[a][1])
    return t if allowed(t) else loc


SIZE = {}  # hand-computation count for answers.py: decision situations and their action cells


def solve(params):
    SIZE.update(normalizations=0, cells=0)
    noise, alpha = params["noise"], params["alpha"]
    value = {"West": params["west"], "East": params["east"], "Hill": params["hill"]}

    def utility(loc):
        f = feature(loc)
        return value[f] if f else params["timeCost"]

    def actions(loc):
        a = [x for x in "lrud" if move(loc, x) != loc]
        return a if a else ["l"]

    @lru_cache(maxsize=None)
    def policy(loc, left, end):
        SIZE['normalizations'] += 1
        SIZE['cells'] += len(actions(loc))
        eus = {a: eu(loc, left, end, a) for a in actions(loc)}
        m = max(eus.values())
        w = {a: math.exp(alpha * (e - m)) for a, e in eus.items()}
        z = sum(w.values())
        return tuple((a, x / z) for a, x in w.items())

    @lru_cache(maxsize=None)
    def eu(loc, left, end, a):
        u = utility(loc)
        if end:
            return u
        total = 0.0
        for done, p in [(a, 1 - noise)] + [(o, noise / 2) for o in ORTH[a]]:
            nloc = move(loc, done)
            nleft = left - 1
            nend = feature(nloc) is not None or nleft <= 1
            total += p * sum(q * eu(nloc, nleft, nend, b) for b, q in policy(nloc, nleft, nend))
        return u + total

    return {'"%s"' % NAMES[a]: Fraction(p) for a, p in policy((0, 1), int(params["totalTime"]), False)}
