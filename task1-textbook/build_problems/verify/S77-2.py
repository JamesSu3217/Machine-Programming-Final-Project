"""S77-2 posterior sampling reinforcement learning (PSRL) on a one-row grid of two squares with slips, two episodes,
solved from the fact list in floating point (choices use exp): dynamic programming for the agent's plan under each
sampled goal, a forward filter over (square, goal) for the belief update, and a sum over all routes; independent of
the WebPPL program."""
import json, math
from fractions import Fraction
from functools import lru_cache

DELTA = {"l": (-1, 0), "r": (1, 0), "u": (0, 1), "d": (0, -1)}
SIDEWAYS = {"l": "ud", "r": "ud", "u": "lr", "d": "lr"}
ACTIONS = "lrud"


SIZE = {}  # hand-computation count: normalizations (the agent's choices and its belief updates) and their cells


def solve(params):
    n, T, alpha, slip = int(params["size"]), int(params["T"]), params["alpha"], params["slip"]
    rows = 1                                            # second instance: one row of n squares
    cells = [(x, y) for x in range(n) for y in range(rows)]
    start, goal = (0, 0), (n - 1, rows - 1)
    SIZE.update(normalizations=0, cells=0)

    def move(loc, a):
        t = (loc[0] + DELTA[a][0], loc[1] + DELTA[a][1])
        return t if 0 <= t[0] < n and 0 <= t[1] < rows else loc

    def outcomes(loc, a):
        """where a move can take the agent, with probabilities (slips go sideways)"""
        out = {}
        for b, p in [(a, 1 - slip)] + [(b, slip / 2) for b in SIDEWAYS[a]]:
            nl = move(loc, b)
            out[nl] = out.get(nl, 0) + p
        return out

    @lru_cache(maxsize=None)
    def policy(h, loc, left):
        SIZE["normalizations"] += 1
        SIZE["cells"] += len(ACTIONS)
        eus = [eu(h, loc, left, a) for a in ACTIONS]
        m = max(eus)
        w = [math.exp(alpha * (e - m)) for e in eus]
        z = sum(w)
        return {a: x / z for a, x in zip(ACTIONS, w)}

    @lru_cache(maxsize=None)
    def eu(h, loc, left, a):
        u = 1 if loc == h else 0
        if left == 1:
            return u
        return u + sum(q * sum(pb * eu(h, nl, left - 1, b) for b, pb in policy(h, nl, left - 1).items())
                       for nl, q in outcomes(loc, a).items())

    @lru_cache(maxsize=None)
    def update(belief, obs, a):
        """belief: tuple of ((square, goal), p); the agent conditions on the reward it saw, not on its square"""
        new = {}
        for (loc, h), p in belief:
            for nl, q in outcomes(loc, a).items():
                if (1 if nl == h else 0) == obs:
                    new[(nl, h)] = new.get((nl, h), 0) + p * q
        z = sum(new.values())
        SIZE["normalizations"] += 1
        SIZE["cells"] += len(new)
        return tuple(sorted(((k, v / z) for k, v in new.items())))

    def episode(h, belief):
        """routes of one episode with the sampled goal h: yields (probability, reward, belief at its end)"""
        def walk(loc, left, p, reward, belief):
            reward += 1 if loc == goal else 0
            if left == 1:
                yield p, reward, belief
                return
            for a, pa in policy(h, loc, left).items():
                for nl, q in outcomes(loc, a).items():
                    nb = update(belief, 1 if nl == goal else 0, a) if belief is not None else None
                    yield from walk(nl, left - 1, p * pa * q, reward, nb)
        yield from walk(start, T, 1.0, 0, belief)

    prior = tuple(sorted((((start, h), 1.0 / len(cells)) for h in cells)))
    out = {}
    for h1 in cells:
        for p1, r1, b1 in episode(h1, prior):
            marg = {}
            for (loc, h), p in b1:
                marg[h] = marg.get(h, 0) + p
            for h2, ph2 in marg.items():
                for p2, r2, _ in episode(h2, None):
                    key = json.dumps({"reward1": r1, "reward2": r2}, sort_keys=True)
                    out[key] = out.get(key, 0) + p1 / len(cells) * ph2 * p2
    z = sum(out.values())
    return {k: Fraction(v / z) for k, v in out.items() if v > 0}


if __name__ == "__main__":
    for a in (1000, 1, 3, 5):
        for s in (0.1, 0.3):
            d = solve({"size": 2, "T": 3, "alpha": a, "slip": s})
            e2 = sum(float(v) * json.loads(k)["reward2"] for k, v in d.items())
            e1 = sum(float(v) * json.loads(k)["reward1"] for k, v in d.items())
            print(a, s, round(e1, 4), round(e2, 4), dict(SIZE))
