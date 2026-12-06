"""S47 sprinklers and rain, solved from the fact list in exact fractions (independent of the WebPPL program).
The lawn is wet unless neither cause happened, so every (rain, sprinkler) pair except (false, false) keeps its
prior weight."""
import json
from fractions import Fraction as F


def solve(params):
    s, r = F(str(params["pSprinkler"])), F(str(params["pRain"]))
    dist = {}
    for rain in (True, False):
        for spr in (True, False):
            if not (rain or spr):
                continue
            w = (r if rain else 1 - r) * (s if spr else 1 - s)
            dist[json.dumps({"rain": rain, "sprinkler": spr}, sort_keys=True)] = w
    return dist
