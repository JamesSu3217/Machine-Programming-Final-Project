"""S12 reference game RSA, solved from the fact list in exact fractions (independent of the WebPPL program)."""
import json
from fractions import Fraction as F

OBJECTS = [("square", "blue"), ("circle", "blue"), ("square", "green")]
WORDS = ["blue", "green", "square", "circle"]


def true_of(word, obj):
    return word in obj


def solve(params):
    prior = [F(str(x)) for x in params["prior"]]
    alpha = int(params["alpha"])

    def literal(word):
        w = {o: prior[i] for i, o in enumerate(OBJECTS) if true_of(word, o)}
        z = sum(w.values())
        return {o: x / z for o, x in w.items()}

    def speaker(obj):
        w = {u: literal(u)[obj] ** alpha for u in WORDS if true_of(u, obj)}
        z = sum(w.values())
        return {u: x / z for u, x in w.items()}

    post = {o: prior[i] * speaker(o).get("blue", 0) for i, o in enumerate(OBJECTS)}
    z = sum(post.values())
    return {json.dumps({"shape": o[0], "color": o[1]}): x / z for o, x in post.items() if x}
