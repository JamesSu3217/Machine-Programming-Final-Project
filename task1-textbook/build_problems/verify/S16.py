"""S16 two aces, "name an ace" version, solved from the fact list in exact fractions (independent of the WebPPL
program): every possible hand of the partner, weighted by the chance of naming the ace of hearts."""
from fractions import Fraction as F
from itertools import combinations


def solve(params):
    suits = ["hearts", "diamonds", "clubs", "spades"]
    deck = [(r, s) for r in ("ace", "king", "queen") for s in suits]
    assert len(deck) == int(params["deck"])
    out = {}
    for hand in combinations(deck, int(params["hand"])):
        aces = [c for c in hand if c[0] == "ace"]
        if ("ace", "hearts") in aces:
            out[str(len(aces))] = out.get(str(len(aces)), 0) + F(1, len(aces))
    return out
