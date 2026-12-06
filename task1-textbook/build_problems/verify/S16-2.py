"""S16 two aces, "name an ace" version, solved from the fact list in exact fractions (independent of the WebPPL
program): every possible set of aces in the partner's hand, counted with the number of ways to fill the rest of the
hand with non-aces (listing all C(36, 9) hands one by one, as the first instance does, would take too long), and
weighted by the chance of naming the ace of hearts."""
from fractions import Fraction as F
from itertools import combinations
from math import comb


def solve(params):
    suits = ["hearts", "diamonds", "clubs", "spades"]
    ranks = ["ace", "king", "queen", "jack", "ten", "nine", "eight", "seven", "six"]
    deck, hand = int(params["deck"]), int(params["hand"])
    assert len(ranks) * len(suits) == deck
    others = deck - len(suits)
    out = {}
    for k in range(1, len(suits) + 1):
        for aces in combinations(suits, k):
            if "hearts" in aces:
                ways = comb(others, hand - k)          # hands holding exactly these aces
                out[str(k)] = out.get(str(k), 0) + F(ways, k)
    return out
