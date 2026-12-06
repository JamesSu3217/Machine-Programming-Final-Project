"""S51 blickets and backward blocking, solved from the fact list in exact fractions (independent of the WebPPL
program). A trial with some blocks on the detector stays off only if every block's chance and the background
chance fail, so P(off) = (1 - background) * product over the blocks of (1 - power(block))."""
import json
from fractions import Fraction as F


def solve(params):
    p = {k: F(str(v)) for k, v in params.items()}

    def power(is_blicket):
        return p["powerBlicket"] if is_blicket else p["powerNonBlicket"]

    def goes_off(blocks):
        off = 1 - p["background"]
        for b in blocks:
            off *= 1 - power(b)
        return 1 - off

    dist = {}
    for a in (True, False):
        for b in (True, False):
            prior = (p["pBlicket"] if a else 1 - p["pBlicket"]) * (p["pBlicket"] if b else 1 - p["pBlicket"])
            w = prior * goes_off([a, b]) * goes_off([b])
            key = json.dumps(a)
            dist[key] = dist.get(key, 0) + w
    return dist
