"""S08 extended smiles model, solved from the fact list in exact fractions (independent of the WebPPL program).
Given niceness n, a day without a smile has probability sum_w P(w | n) (1 - s_w)(1 - t_n); today's joint
probability of wish w and a smile is P(w | n) (1 - (1 - s_w)(1 - t_n))."""
import json
from fractions import Fraction as F


def solve(params):
    p = {k: F(str(v)) for k, v in params.items() if k != "days"}
    days = int(params["days"])
    dist = {}
    for nice in (True, False):
        prior = p["pNice"] if nice else 1 - p["pNice"]
        want = p["wantNice"] if nice else p["wantNotNice"]
        t = p["smileNice"] if nice else p["smileNotNice"]
        pw = {True: want, False: 1 - want}
        s = {True: p["smileWant"], False: p["smileNoWant"]}
        no_smile_day = sum(pw[w] * (1 - s[w]) * (1 - t) for w in (True, False))
        for w in (True, False):
            weight = prior * no_smile_day ** days * pw[w] * (1 - (1 - s[w]) * (1 - t))
            dist[json.dumps({"nice": nice, "wantsToday": w}, sort_keys=True)] = weight
    return dist
