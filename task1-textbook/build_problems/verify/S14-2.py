"""S14 jumps to larger integers, solved from the fact list in exact fractions (independent of the WebPPL program):
the distribution of the number of steps from each position, by going backwards from n."""
from fractions import Fraction as F


def solve(params):
    n = int(params["n"])
    steps = {n: {0: F(1)}}
    for pos in range(n - 1, 0, -1):
        d = {}
        for nxt in range(pos + 1, n + 1):
            for k, p in steps[nxt].items():
                d[k + 1] = d.get(k + 1, 0) + p / (n - pos)
        steps[pos] = d
    return {str(k): p for k, p in steps[1].items()}
