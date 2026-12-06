"""S06 secretary problem, solved from the fact list in exact fractions by going through every order of the
candidates (independent of the WebPPL program)."""
from fractions import Fraction
from itertools import permutations
from math import factorial


def solve(params):
    n, k = int(params["n"]), int(params["k"])
    dist = {}
    for order in permutations(range(1, n + 1)):
        best_seen = min(order[:k])
        pick = next((r for r in order[k:] if r < best_seen), 0)
        dist[str(pick)] = dist.get(str(pick), 0) + 1
    return {v: Fraction(c, factorial(n)) for v, c in dist.items()}
