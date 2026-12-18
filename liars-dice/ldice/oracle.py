"""Independent exact binomial oracle; no WebPPL or simulator imports."""
from fractions import Fraction
from math import comb

def exact(case):
    n = case["hidden_dice"]
    own = case["own_dice"].count(case["face"])
    wins = emitted = emitted_wins = 0
    for k in range(n + 1):
        count = comb(n, k) * 5**(n-k)
        truth = k + own >= case["quantity"]
        # Integer likelihoods in tenths keep all intermediate sums exact.
        if case["condition"] == "private_hand":
            weight = (1, 4, 8, 10)[min(k, 3)]
        elif case["condition"] == "adversarial":
            weight = 10 if truth else 3
        elif case["condition"] == "nonadversarial":
            weight = 5
        else:
            raise ValueError("unknown condition")
        emitted += count * weight
        if truth:
            wins += count
            emitted_wins += count * weight
    prior = Fraction(wins, 6**n)
    evidence = Fraction(emitted, 10 * 6**n)
    posterior = Fraction(emitted_wins, emitted)
    return {"prior":float(prior), "posterior":float(posterior),
            "prior_exact":str(prior), "posterior_exact":str(posterior),
            "bid_probability":float(evidence)}
