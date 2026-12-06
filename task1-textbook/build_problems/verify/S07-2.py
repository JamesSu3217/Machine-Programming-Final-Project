"""S07 best-of-seven series, solved from the fact list in exact fractions (independent of the WebPPL program).
Team A wins the series if it reaches `wins` wins while B has k < wins wins: the last game is A's win and the
earlier wins-1+k games contain wins-1 A wins in any order."""
from fractions import Fraction
from math import comb


def solve(params):
    p = Fraction(str(params["p"]))
    n = int(params["wins"])
    q = 1 - p
    a_wins = sum(comb(n - 1 + k, k) * p ** n * q ** k for k in range(n))
    return {"true": a_wins, "false": 1 - a_wins}
