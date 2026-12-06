"""S10-2 lexical uncertainty for term answers, solved from the fact list (independent of the WebPPL program). The
belief prior uses exp(-k m) and the speaker exp(alpha (U - c)), so this one is computed in floating point."""
import json, math
from fractions import Fraction
from itertools import combinations

WORLDS = ["A", "B", "AB"]
UTTS = ["Anne", "Bob", "both", "Anne or Bob", "Anne or both", "Bob or both", "Anne or Bob or both"]


def meaning(u, lex):
    ex = lex == "exclusive"
    return {"Anne": ["A"] if ex else ["A", "AB"], "Bob": ["B"] if ex else ["B", "AB"], "both": ["AB"],
            "Anne or Bob": ["A", "B"] if ex else WORLDS, "Anne or both": ["A", "AB"], "Bob or both": ["B", "AB"],
            "Anne or Bob or both": WORLDS}[u]


def solve(params):
    ca, co, alpha = params["costAnd"], params["costOr"], params["alpha"]
    cost = {u: u.count(" or ") * co + (ca if "both" in u else 0) for u in UTTS}
    states = [sorted(c) for m in range(1, 4) for c in combinations(WORLDS, m)]
    post = {}
    for lex in ("exclusive", "inclusive"):
        for s in states:
            w = {}
            for u in UTTS:
                mw = meaning(u, lex)
                if all(x in mw for x in s):
                    U = sum(math.log(1 / len(mw)) for x in s) / len(s)
                    w[u] = math.exp(alpha * (U - cost[u]))
            p_anne = w.get("Anne", 0) / sum(w.values())
            for level in params["levels"]:
                zl = sum(math.exp(-level * len(t)) for t in states)
                weight = 0.5 / len(params["levels"]) * math.exp(-level * len(s)) / zl * p_anne
                if weight > 0:
                    key = json.dumps({"beliefState": s, "lexicon": lex}, sort_keys=True)
                    post[key] = post.get(key, 0) + weight
    z = sum(post.values())
    return {k: Fraction(v / z) for k, v in post.items()}
