"""S25-2 inferring the food utilities and the time cost from a route, solved from the fact list by dynamic programming
over the agent's situations for each utility table, in floating point (choices use exp); independent of the WebPPL
program."""
import itertools, json, math
from fractions import Fraction
from functools import lru_cache

# x from west (0) to east (5), y from south (0) to north (7); '#' walls
ROWS_NORTH_TO_SOUTH = [
    "####V#",
    "###...",
    "##D.#.",
    "###.#.",
    "###...",
    "###.#N",
    "....##",
    "S##.##"]
NAMES = {"V": "Veg", "D": "Donut N", "N": "Noodle", "S": "Donut S"}
DELTA = {"l": (-1, 0), "r": (1, 0), "u": (0, 1), "d": (0, -1)}
# (square, previous square, time units already used, steps at the restaurant, move); time left = T - used
OBSERVED = [((3, 1), None, 0, None, "l"), ((2, 1), (3, 1), 1, None, "l"), ((1, 1), (2, 1), 2, None, "l"),
            ((0, 1), (1, 1), 3, None, "d"), ((0, 0), (0, 1), 4, 0, "l"), ((0, 0), (0, 0), 4, 1, "l")]


def cell(x, y):
    return ROWS_NORTH_TO_SOUTH[7 - y][x]


def feature(loc):
    return NAMES.get(cell(*loc))


def allowed(loc):
    return 0 <= loc[0] < 6 and 0 <= loc[1] < 8 and cell(*loc) != "#"


def solve(params):
    alpha = params["alpha"]
    levels = [0, params["base"], params["favourite"]]
    costs = [params["tc1"], params["tc2"], params["tc3"]]
    tables = {}  # key: the returned value {donut, veg, noodle, timeCost}; value: (utility per restaurant, step cost)
    for d, v, n, c in itertools.product(levels, levels, levels, costs):
        key = json.dumps({"donut": d, "veg": v, "noodle": n, "timeCost": c}, sort_keys=True)
        tables[key] = ({"Donut N": d, "Donut S": d, "Veg": v, "Noodle": n}, c)

    def transition(state, a):
        loc, prev, left, tar, end = state
        if feature(loc):                                    # at a restaurant: stay, time does not pass
            tar = 0 if tar is None else tar + 1
            return (loc, loc, left, tar, tar >= params["stay"] - 1)
        nleft = left - 1
        nend = end if nleft > 1 else True
        t = (loc[0] + DELTA[a][0], loc[1] + DELTA[a][1])
        nloc = t if allowed(t) else loc
        if feature(nloc):
            return (nloc, loc, nleft, 0, nend or 0 >= params["stay"] - 1)
        return (nloc, loc, nleft, None, nend)

    def actions(state):
        loc, prev = state[0], state[1]
        out = []
        for a in "lrud":
            nloc = transition(state, a)[0]
            if prev is not None and nloc == prev:
                continue
            if nloc != loc:
                out.append(a)
        return out if out else ["l"]

    def likelihood(key):
        table, step_cost = tables[key]

        def utility(state):
            f = feature(state[0])
            return table[f] if f else step_cost

        @lru_cache(maxsize=None)
        def policy(state):
            eus = {a: eu(state, a) for a in actions(state)}
            m = max(eus.values())
            w = {a: math.exp(alpha * (e - m)) for a, e in eus.items()}
            z = sum(w.values())
            return tuple((a, x / z) for a, x in w.items())

        @lru_cache(maxsize=None)
        def eu(state, a):
            u = utility(state)
            if state[4]:
                return u
            nxt = transition(state, a)
            return u + sum(q * eu(nxt, b) for b, q in policy(nxt))

        total = 1.0
        for loc, prev, used, tar, a in OBSERVED:
            left = int(params["T"]) - used
            end = (left <= 1) or (tar is not None and tar >= params["stay"] - 1)
            total *= dict(policy((loc, prev, left, tar, end))).get(a, 0.0)
        return total

    post = {key: likelihood(key) / len(tables) for key in tables}
    z = sum(post.values())
    return {k: Fraction(v / z) for k, v in post.items()}
