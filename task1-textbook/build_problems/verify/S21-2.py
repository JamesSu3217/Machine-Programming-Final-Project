"""S21 scalar implicature RSA, solved from the fact list in exact fractions (independent of the WebPPL program)."""
from fractions import Fraction as F


def solve(params):
    n = int(params["apples"])
    prior = [F(str(x)) for x in params["prior"]]
    alpha = int(params["alpha"])
    states = range(n + 1)
    true = {"all": lambda s: s == n, "some": lambda s: s > 0, "none": lambda s: s == 0}

    def literal(u):
        w = {s: prior[s] for s in states if true[u](s)}
        z = sum(w.values())
        return {s: x / z for s, x in w.items()}

    def speaker(s):
        w = {u: literal(u)[s] ** alpha for u in true if true[u](s)}
        z = sum(w.values())
        return {u: x / z for u, x in w.items()}

    post = {s: prior[s] * speaker(s).get("some", 0) for s in states}
    z = sum(post.values())
    return {str(s): x / z for s, x in post.items() if x}
