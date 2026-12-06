"""S45-2 inferring the tester's tolerance and machine from passed widgets, solved from the fact list in exact
fractions (independent of the WebPPL program): for each machine and tolerance, the passed-widget distribution,
then the inspector's posterior."""
import json
from fractions import Fraction as F


def solve(params):
    widgets = [F(str(w)) for w in params["widgets"]]
    observed = [F(str(w)) for w in params["observed"]]
    out = {}
    names = [k[len("machine"):] for k in params if k.startswith("machine")]
    assert len(names) == 15
    for name in names:
        probs = [F(str(p)) for p in params["machine" + name]]
        for t in params["tolerances"]:
            tol = F(str(t))
            z = sum(p for w, p in zip(widgets, probs) if w > tol)
            weight = F(1, len(names)) * F(1, len(params["tolerances"]))
            for o in observed:
                weight *= sum(p for w, p in zip(widgets, probs) if w == o and w > tol) / z
            if weight:
                out[json.dumps({"machine": name, "tolerance": t}, sort_keys=True)] = weight
    return out
