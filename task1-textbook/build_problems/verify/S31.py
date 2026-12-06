"""S31 inferring Sally's goal from the button she presses, solved from the fact list in exact fractions (independent
of the WebPPL program): Sally's choice table for each goal, then the observer's posterior over goals."""
import json
from fractions import Fraction as F

BUTTONS = ["a", "b", "c", "d"]
SNACKS = ["bagel", "cookie", "doughnut", "muffin"]


def solve(params):
    machine = {b: [F(str(x)) for x in params["button" + b.upper()]] for b in BUTTONS}
    out = {}
    for g, goal in enumerate(SNACKS):
        weights = {b: F(1, len(BUTTONS)) * machine[b][g] for b in BUTTONS}   # imagined press gives the goal
        z = sum(weights.values())
        out[json.dumps(goal)] = F(1, len(SNACKS)) * weights["b"] / z         # observed: button b
    return out
