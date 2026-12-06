"""S42 professions down the generations, solved from the fact list in exact fractions (independent of the WebPPL
program): every line of descendants and its probability."""
import json
from fractions import Fraction as F
from itertools import product

PROF = ["professional", "skilled", "unskilled"]


def solve(params):
    rows = {"professional": [F(str(x)) for x in params["fromProf"]],
            "skilled": [F(str(x)) for x in params["fromSkilled"]],
            "unskilled": [F(str(x)) for x in params["fromUnskilled"]]}
    out = {}
    for line in product(PROF, repeat=int(params["generations"])):
        w, father = F(1), "unskilled"
        for son in line:
            w *= rows[father][PROF.index(son)]
            father = son
        if w:
            out[json.dumps(list(line))] = w
    return out
