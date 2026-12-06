"""S69-2 Bertrand's box with seventeen colors, solved from the fact list in exact fractions (independent of the WebPPL
program)."""
import json
from fractions import Fraction as F

COLORS = ["blue", "red", "green", "yellow", "orange", "purple", "pink", "brown", "black", "white", "gray", "gold",
          "silver", "beige", "maroon", "turquoise", "lavender"]


def solve(params):
    cards = [(COLORS[i], COLORS[j]) for i in range(len(COLORS)) for j in range(i, len(COLORS))]
    assert len(cards) == params["cards"]
    post = {}
    for card in cards:
        # each card 1/n, each side 1/2; the side seen is blue
        w = F(1, len(cards)) * F(sum(1 for side in card if side == "blue"), 2)
        if w:
            post[json.dumps("-".join(card))] = w
    z = sum(post.values())
    return {k: v / z for k, v in post.items()}
