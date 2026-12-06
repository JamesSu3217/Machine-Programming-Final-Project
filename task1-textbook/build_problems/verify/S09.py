"""S09 Codenames with a similarity table, solved from the fact list in exact fractions (independent of the WebPPL
program)."""
import json
from fractions import Fraction as F

CLUES = ["farm", "animal", "bird"]
WORDS = ["chicken", "eagle", "pig"]
PAIRS = [("chicken", "eagle"), ("eagle", "pig"), ("chicken", "pig")]


def solve(params):
    fit = {(c, w): F(str(params["fit"][i * 3 + j])) for i, c in enumerate(CLUES) for j, w in enumerate(WORDS)}
    alpha = int(params["alpha"])
    def literal(clue):
        w = {p: fit[(clue, p[0])] * fit[(clue, p[1])] for p in PAIRS}
        z = sum(w.values())
        return {p: x / z for p, x in w.items()}
    def speaker(pair):
        w = {c: literal(c)[pair] ** alpha for c in CLUES}
        z = sum(w.values())
        return {c: x / z for c, x in w.items()}
    return {json.dumps(list(p)): F(1, 3) * speaker(p)["farm"] for p in PAIRS}
