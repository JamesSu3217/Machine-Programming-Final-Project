"""S18-2 politeness with indirect speech acts (Yoon, Tessler et al.), solved from the fact list (independent of the
WebPPL program). The speakers use exp and log, so this one is computed in floating point."""
import json, math
from fractions import Fraction

WORDS = ["terrible", "bad", "good", "amazing"]
PARAM_OF = {("yes", w): "semYes" + w.capitalize() for w in WORDS}
PARAM_OF.update({("not", w): "semNot" + w.capitalize() for w in WORDS})


def solve(params):
    states = list(params["states"])
    sentences = [(n, w) for n in ("yes", "not") for w in WORDS]
    sem = {u: params[PARAM_OF[u]] for u in sentences}
    cost = {u: params["costNeg"] if u[0] == "not" else 0.0 for u in sentences}
    alpha = params["alpha"]
    n_phi = round(params["phiMax"] / params["phiStep"]) + 1
    phis = [round(i * params["phiStep"], 2) for i in range(n_phi)]

    # literal listener: P(s | u) proportional to the truth probability (scores equally likely)
    L0 = {}
    for u in sentences:
        z = sum(sem[u][i] for i in range(len(states)))
        L0[u] = [sem[u][i] / z for i in range(len(states))]
    E0 = {u: sum(p * s for p, s in zip(L0[u], states)) for u in sentences}

    def speaker1(i, phi):
        w = {u: math.exp(alpha * (phi * math.log(L0[u][i]) + (1 - phi) * E0[u] - cost[u])) for u in sentences}
        z = sum(w.values())
        return {u: x / z for u, x in w.items()}

    S1 = {(i, phi): speaker1(i, phi) for i in range(len(states)) for phi in phis}

    def listener1(u):
        joint = {(i, phi): S1[(i, phi)][u] for i in range(len(states)) for phi in phis}   # uniform priors cancel
        z = sum(joint.values())
        p_state = [sum(joint[(i, phi)] for phi in phis) / z for i in range(len(states))]
        p_phi = {phi: sum(joint[(i, phi)] for i in range(len(states))) / z for phi in phis}
        return p_state, p_phi

    L1 = {u: listener1(u) for u in sentences}
    w_inf, w_soc, w_pres = params["goalWeights"]
    true_i, my_phi = 0, params["speakerPhi"]          # the second-level speaker knows the score states[0]
    assert states[true_i] == params["states"][0] and my_phi in phis
    w = {}
    for u in sentences:
        p_state, p_phi = L1[u]
        util = (w_inf * math.log(p_state[true_i]) + w_soc * sum(p * s for p, s in zip(p_state, states))
                + w_pres * math.log(p_phi[my_phi]) - cost[u])
        w[u] = math.exp(alpha * util)
    z = sum(w.values())
    return {json.dumps({"negated": u[0] == "not", "word": u[1]}): Fraction(x / z) for u, x in w.items()}
