"""S03 elevator passengers, solved from the fact list in exact fractions (independent of the WebPPL program).
P(exactly d different floors) = C(k, d) * (number of ways to split n labelled passengers onto d chosen floors,
each floor used) / k^n; the second factor is d! * S(n, d) (Stirling numbers of the second kind)."""
from fractions import Fraction
from math import comb, factorial


def stirling2(n, d):
    s = [[0] * (d + 1) for _ in range(n + 1)]
    s[0][0] = 1
    for i in range(1, n + 1):
        for j in range(1, d + 1):
            s[i][j] = j * s[i - 1][j] + s[i - 1][j - 1]
    return s[n][d]


def solve(params):
    n, k = int(params["passengers"]), int(params["floors"])
    return {str(d): Fraction(comb(k, d) * factorial(d) * stirling2(n, d), k ** n) for d in range(1, min(n, k) + 1)}
