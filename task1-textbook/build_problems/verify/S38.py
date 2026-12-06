"""S38 noisy-or medical diagnosis, solved from the fact list in exact fractions (independent of the WebPPL program).
For each of the 2 ** 5 disease combinations, a symptom is present with probability 1 - product of (1 - link) over
the present diseases that are listed with it."""
import itertools, json
from fractions import Fraction as F

DISEASES = ["lung", "tb", "cold", "flu", "other"]
PRIOR = {"lung": "pLungCancer", "tb": "pTB", "cold": "pCold", "flu": "pStomachFlu", "other": "pOther"}
SYMPTOMS = {
    "cough": {"cold": "coughCold", "lung": "coughLung", "tb": "coughTB", "other": "coughOther"},
    "fever": {"cold": "feverCold", "flu": "feverFlu", "tb": "feverTB", "other": "feverOther"},
    "chest": {"lung": "chestLung", "tb": "chestTB", "other": "chestOther"},
    "breath": {"lung": "breathLung", "tb": "breathTB", "other": "breathOther"},
}


def solve(params):
    p = {k: F(str(v)) for k, v in params.items()}
    dist = {}
    for combo in itertools.product((True, False), repeat=len(DISEASES)):
        has = dict(zip(DISEASES, combo))
        w = F(1)
        for d in DISEASES:
            w *= p[PRIOR[d]] if has[d] else 1 - p[PRIOR[d]]
        for links in SYMPTOMS.values():
            none = F(1)
            for d, name in links.items():
                if has[d]:
                    none *= 1 - p[name]
            w *= 1 - none
        key = json.dumps({"TB": has["tb"], "lungCancer": has["lung"]}, sort_keys=True)
        dist[key] = dist.get(key, 0) + w
    return {k: v for k, v in dist.items() if v}
