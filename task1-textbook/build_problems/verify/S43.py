"""S43 comparison class inference, solved from the fact list (independent of the WebPPL program). The height
probabilities come from exp(...), so this one is computed in floating point."""
import json, math
from fractions import Fraction


def solve(params):
    heights = list(range(int(params["hMin"]), int(params["hMax"]) + 1, int(params["hStep"])))
    half = params["halfStep"]
    alpha = params["alpha"]

    def table(mu, sd):
        w = [math.exp(-(h - mu) ** 2 / (2 * sd ** 2)) for h in heights]
        z = sum(w)
        return [x / z for x in w]

    prior = {"superordinate": table(params["mu"], params["sd"]), "subordinate": table(params["subMean"], params["subSd"])}
    tall_th = [h - half for h in heights]
    short_th = [h + half for h in heights]

    def true(u, h, tt, ts):
        return h > tt if u == "tall" else (h < ts if u == "short" else True)

    lit = {}
    def literal(u, tt, ts, cls):
        key = (u, tt if u == "tall" else None, ts if u == "short" else None, cls)
        if key not in lit:
            w = {h: p for h, p in zip(heights, prior[cls]) if true(u, h, tt, ts)}
            z = sum(w.values())
            lit[key] = {h: x / z for h, x in w.items()}
        return lit[key]

    post = {}
    for cls, pc in (("subordinate", params["pSub"]), ("superordinate", 1 - params["pSub"])):
        for hi, h in enumerate(heights):
            for tt in tall_th:
                for ts in short_th:
                    w = {u: literal(u, tt, ts, cls).get(h, 0) ** alpha for u in ("tall", "short", "silence")}
                    z = sum(w.values())
                    weight = prior["subordinate"][hi] * pc / (len(heights) ** 2) * w["tall"] / z
                    if weight > 0:
                        key = json.dumps({"comparisonClass": cls, "height": h}, sort_keys=True)
                        post[key] = post.get(key, 0) + weight
    z = sum(post.values())
    return {k: Fraction(v / z) for k, v in post.items()}
