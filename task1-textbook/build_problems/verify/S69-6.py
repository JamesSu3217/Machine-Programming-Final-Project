"""S69-6 Bertrand's box with numbered colors (sweep instance of experiment E2), solved from the fact list in exact
fractions (independent of the WebPPL program)."""
import json
from fractions import Fraction as F


def solve(params):
    colors = list(range(1, params["colors"] + 1))
    cards = [(colors[i], colors[j]) for i in range(len(colors)) for j in range(i, len(colors))]
    assert len(cards) == params["cards"]
    post = {}
    for card in cards:
        # each card 1/n, each side 1/2; the side seen is color 1
        w = F(1, len(cards)) * F(sum(1 for side in card if side == 1), 2)
        if w:
            post[json.dumps("%d-%d" % card)] = w
    z = sum(post.values())
    return {k: v / z for k, v in post.items()}
