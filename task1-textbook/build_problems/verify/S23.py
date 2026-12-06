"""S23 scaled cough model, solved from the fact list in exact fractions (independent of the WebPPL program): every
combination of conditions, weighted by the noisy-OR probability of the observed symptoms."""
import json
from fractions import Fraction as F
from itertools import product

DISEASES = ['lungCancer', 'cold', 'asthma', 'allergy', 'flu', 'bronchitis', 'pneumonia', 'sinusitis', 'reflux']
LINKS = [('lungCancer', 'cough'), ('lungCancer', 'wheezing'), ('lungCancer', 'fatigue'), ('cold', 'cough'), ('cold', 'sneezing'), ('cold', 'soreThroat'), ('asthma', 'cough'), ('asthma', 'wheezing'), ('allergy', 'sneezing'), ('allergy', 'wheezing'), ('flu', 'cough'), ('flu', 'fatigue'), ('flu', 'soreThroat'), ('bronchitis', 'cough'), ('bronchitis', 'wheezing'), ('bronchitis', 'fatigue'), ('pneumonia', 'cough'), ('pneumonia', 'fatigue'), ('sinusitis', 'cough'), ('sinusitis', 'sneezing'), ('sinusitis', 'soreThroat'), ('reflux', 'cough'), ('reflux', 'wheezing'), ('reflux', 'soreThroat')]
OBSERVED = {'cough': True, 'wheezing': True, 'sneezing': False, 'fatigue': False, 'soreThroat': False}


def solve(params):
    p = {k: F(str(v)) for k, v in params.items()}
    out = {}
    for combo in product((True, False), repeat=len(DISEASES)):
        has = dict(zip(DISEASES, combo))
        w = F(1)
        for d in DISEASES:
            w *= p["p_" + d] if has[d] else 1 - p["p_" + d]
        for s, seen in OBSERVED.items():
            none = F(1)
            for d, ss in LINKS:
                if ss == s and has[d]:
                    none *= 1 - p["%s_%s" % (d, s)]
            w *= (1 - none) if seen else none
        if w:
            out[json.dumps(has, sort_keys=True)] = w
    return out
