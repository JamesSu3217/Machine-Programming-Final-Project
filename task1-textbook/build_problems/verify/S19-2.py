"""S19 pronoun resolution with 69 noise levels, solved from the fact list in exact fractions (independent of the WebPPL program)."""
from fractions import Fraction as F

WORDS = ["him", "Fred", "John"]


def refers(word, person, strategy):
    if word == "him":
        return person == ("John" if strategy == "Subject" else "Fred")
    return word == person


def solve(params):
    pj = F(str(params["pJohn"]))
    prior = {"John": pj, "Fred": 1 - pj}
    up = dict(zip(WORDS, [F(str(x)) for x in params["uttPrior"]]))
    subj = [F(str(x)) for x in params["subj"] + params["subjNew"]]
    assert len(subj) == int(params["levels"])

    def literal(word, strategy):
        w = {s: p for s, p in prior.items() if refers(word, s, strategy)}
        z = sum(w.values())
        return {s: x / z for s, x in w.items()}

    def speaker(strategy, state):
        w = {u: up[u] * literal(u, strategy).get(state, 0) for u in WORDS}
        z = sum(w.values())
        return {u: x / z for u, x in w.items()}

    post = {}
    for state, ps in prior.items():
        for s in subj:
            for strategy, pst in (("Subject", s), ("Parallel", 1 - s)):
                w = ps * F(1, len(subj)) * pst * speaker(strategy, state)["him"]
                post['"%s"' % state] = post.get('"%s"' % state, 0) + w
    return post
