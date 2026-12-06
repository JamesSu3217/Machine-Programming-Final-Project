"""S22 scene inference, solved from the fact list in exact fractions (independent of the WebPPL program).
Each block placement (column, row, height) covers a set of image pixels; a scene matches the observed image when the
union of its blocks' pixel sets is exactly column 1 in both rows."""
import json
from fractions import Fraction as F


def solve(params):
    cols, rows, tall = int(params["xSize"]), int(params["ySize"]), int(params["tallHeight"])
    p_one, p_tall = F(str(params["pOne"])), F(str(params["pTall"]))
    placements = []                                  # (probability, covered pixels inside the image)
    for c in range(cols):
        for r in range(rows):
            for height, ph in ((tall, p_tall), (1, 1 - p_tall)):
                covered = frozenset((c, y) for y in range(r, r + height) if y < rows)
                placements.append((F(1, cols) * F(1, rows) * ph, covered))
    target = frozenset((1, y) for y in range(min(tall, rows)))
    one = sum(w for w, s in placements if s == target)
    two = sum(w1 * w2 for w1, s1 in placements for w2, s2 in placements if s1 | s2 == target)
    return {json.dumps(1): p_one * one, json.dumps(2): (1 - p_one) * two}
