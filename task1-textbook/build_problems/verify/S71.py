"""S71 restaurant search with an update-myopic POMDP agent, forward simulation, solved from the fact list in floating
point (choices use exp). The agent's belief is kept as a distribution over the joint qualities of A to E, updated by
conditioning, and its plan is computed with the delay index as in the fact list; independent of the WebPPL program."""
import json, math
from fractions import Fraction
from functools import lru_cache
from itertools import product

ROWS_NORTH_TO_SOUTH = ["#..#", "C..#", "#.##", "#.B#", "A.##", "#.#D", "#...", "###E"]
NAMES = "ABCDE"
DELTA = {"l": (-1, 0), "r": (1, 0), "u": (0, 1), "d": (0, -1)}


def cell(loc):
    return ROWS_NORTH_TO_SOUTH[7 - loc[1]][loc[0]]


def in_grid(loc):
    return 0 <= loc[0] < 4 and 0 <= loc[1] < 8


def restaurant(loc):
    c = cell(loc)
    return c if c in NAMES else None


SIZE = {}  # trajectories of the agent (the sum behind the answer) and its decision situations


def solve(params):
    alpha, bound, tc = params["alpha"], int(params["bound"]), params["timeCost"]
    values = list(range(int(params["top"]) + 1))
    great, bad = params["great"], params["bad"]
    lat = [(params["qualityA"], b, c, great if g == "D" else bad, great if g == "E" else bad)
           for b, c, g in product(values, values, ("D", "E"))]
    prior = tuple((l, 1.0 / len(lat)) for l in lat)
    true = (params["qualityA"], params["trueB"], params["trueC"],
            great, bad)                                 # in fact D is the good one
    SIZE.update(trajectories=0, situations=0, latent_combinations=len(lat))

    def step(m, a):
        loc, prev, left, end = m
        left -= 1
        t = (loc[0] + DELTA[a][0], loc[1] + DELTA[a][1])
        nloc = t if in_grid(t) and cell(t) != "#" else loc
        return (nloc, loc, left, left <= 1 or restaurant(nloc) is not None)

    def actions(m):
        out = [a for a in "lrud" if step(m, a)[0] != m[0] and not (m[1] is not None and step(m, a)[0] == m[1])]
        return out or ["l"]

    def observe(loc, l):
        seen = []
        x, y = loc
        for nb in ((x - 1, y), (x + 1, y), (x, y + 1), (x, y - 1)):
            if in_grid(nb) and restaurant(nb):
                seen.append((restaurant(nb), l[NAMES.index(restaurant(nb))]))
        return tuple(seen)

    def condition(dist, loc, seen):
        if not seen:
            return dist
        keep = [(l, p) for l, p in dist if observe(loc, l) == seen]
        if len(keep) == len(dist):
            return dist
        z = sum(p for _, p in keep)
        return tuple((l, p / z) for l, p in keep)

    def utility(m, l):
        r = restaurant(m[0])
        return l[NAMES.index(r)] if r else tc

    @lru_cache(maxsize=None)
    def act(m, dist, d):
        SIZE["situations"] += 1
        acts = actions(m)
        eus = [eu(m, dist, a, d) for a in acts]
        mx = max(eus)
        w = [math.exp(alpha * (e - mx)) for e in eus]
        z = sum(w)
        return tuple((a, x / z) for a, x in zip(acts, w))

    @lru_cache(maxsize=None)
    def eu(m, dist, a, d):
        u = sum(p * utility(m, l) for l, p in dist)
        if m[3]:
            return u
        m2 = step(m, a)
        if d < bound:                                   # the agent expects to learn from what it sees next
            groups = {}
            for l, p in dist:
                groups.setdefault(observe(m2[0], l), []).append((l, p))
            fut = 0.0
            for seen, ls in groups.items():
                pg = sum(p for _, p in ls)
                nd = tuple((l, p / pg) for l, p in ls) if len(groups) > 1 else dist
                fut += pg * sum(q * eu(m2, nd, b, d + 1) for b, q in act(m2, nd, d + 1))
            return u + fut
        return u + sum(q * eu(m2, dist, b, d + 1) for b, q in act(m2, dist, d + 1))

    out = {}

    def walk(m, dist, p):
        dist = condition(dist, m[0], observe(m[0], true))
        if m[3]:
            SIZE["trajectories"] += 1
            key = json.dumps(restaurant(m[0]) or "none")
            out[key] = out.get(key, 0) + p
            return
        for a, q in act(m, dist, 0):
            walk(step(m, a), dist, p * q)

    walk(((params["startX"], params["startY"]), None, int(params["T"]), False), prior, 1.0)
    z = sum(out.values())
    return {k: Fraction(v / z) for k, v in out.items() if v > 0}
