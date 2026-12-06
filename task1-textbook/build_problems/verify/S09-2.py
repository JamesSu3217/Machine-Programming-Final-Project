"""S09 Codenames with a similarity table, fifteen words on the board, solved from the fact list in exact fractions
(independent of the WebPPL program)."""
import itertools, json
from fractions import Fraction as F

CLUES = ["farm", "animal", "bird"]
OLD = ["chicken", "eagle", "pig"]
NEW = ["cow", "crow", "duck", "goat", "goose", "hawk", "horse", "owl", "rabbit", "sheep", "swan", "turkey"]
PAIRS = list(itertools.combinations(sorted(OLD + NEW), 2))      # each pair in alphabetical order


def solve(params):
    fit = {}
    for i, c in enumerate(CLUES):
        for j, w in enumerate(OLD):
            fit[(c, w)] = F(str(params["fit"][i * len(OLD) + j]))
        for j, w in enumerate(NEW):
            fit[(c, w)] = F(str(params["fitNew"][i * len(NEW) + j]))
    alpha = int(params["alpha"])
    literal = {}
    for clue in CLUES:
        w = {p: fit[(clue, p[0])] * fit[(clue, p[1])] for p in PAIRS}
        z = sum(w.values())
        literal[clue] = {p: x / z for p, x in w.items()}
    def speaker(pair):
        w = {c: literal[c][pair] ** alpha for c in CLUES}
        z = sum(w.values())
        return {c: x / z for c, x in w.items()}
    return {json.dumps(list(p)): F(1, len(PAIRS)) * speaker(p)["farm"] for p in PAIRS}
