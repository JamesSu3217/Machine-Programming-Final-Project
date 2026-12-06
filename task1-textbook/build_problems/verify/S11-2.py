"""S11 trait attribution, solved from the fact list in exact fractions (independent of the WebPPL program)."""
import json
from fractions import Fraction as F


def solve(params):
    p = {k: F(str(v)) for k, v in params.items()}
    pas = {(True, True): p["passFairHw"], (True, False): p["passFairNoHw"],
           (False, True): p["passUnfairHw"], (False, False): p["passUnfairNoHw"]}
    dist = {}
    for fair in (True, False):
        for hw in (True, False):
            w = (p["pFair"] if fair else 1 - p["pFair"]) * (p["pHomework"] if hw else 1 - p["pHomework"]) * (1 - pas[(fair, hw)])
            dist[json.dumps({"doesHomework": hw, "examFair": fair}, sort_keys=True)] = w
    return dist
