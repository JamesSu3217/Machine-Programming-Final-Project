"""S01 homogeneity in plural definites, solved from the fact list (independent of the WebPPL program). The
speakers use exp(lambda ...), so this one is computed in floating point."""
import json, math
from fractions import Fraction

WORLDS = ["none", "justSome", "all"]
UTTS = ["some", "all", "no", "not all", "the", "not the"]
QUDS = ["what?", "some?", "all?"]


def true_in(u, w, lex):
    return {"some": w != "none", "all": w == "all", "no": w == "none", "not all": w != "all",
            "the": (w != "none") if lex == 1 else (w == "all"),
            "not the": (w == "none") if lex == 1 else (w != "all")}[u]


def qud_val(q, w):
    return (w != "none") if q == "some?" else ((w == "all") if q == "all?" else w)


def solve(params):
    cost = dict(zip(UTTS, params["costs"]))
    qp = dict(zip(QUDS, params["qudPrior"]))
    lam = params["lambda"]
    levels = int(params["levels"])

    def literal(u, lex):
        ws = [w for w in WORLDS if true_in(u, w, lex)]
        out = {}
        for w in ws:
            for q in QUDS:
                key = (q, qud_val(q, w))
                out[key] = out.get(key, 0) + qp[q] / len(ws)
        return out

    def normalize(d):
        z = sum(d.values())
        return {k: v / z for k, v in d.items()}

    def speaker1(w, q):
        out = {}
        for u in UTTS:
            ps = [literal(u, lex).get((q, qud_val(q, w)), 0) for lex in (1, 2)]
            if all(p > 0 for p in ps):
                U = sum(math.log(p) - cost[u] for p in ps) / 2
                out[u] = math.exp(lam * U)
        return normalize(out)

    def listener(spk):
        table = {}
        for u in UTTS:
            post = {}
            for w in WORLDS:
                for q in QUDS:
                    p = spk[(w, q)].get(u, 0)
                    if p > 0:
                        post[(q, w)] = qp[q] / len(WORLDS) * p
            table[u] = normalize(post) if post else {}
        return table

    spk = {(w, q): speaker1(w, q) for w in WORLDS for q in QUDS}
    lst = listener(spk)
    for _ in range(2, levels + 1):
        spk = {}
        for w in WORLDS:
            for q in QUDS:
                out = {}
                for u in UTTS:
                    p = lst[u].get((q, w), 0)
                    if p > 0:
                        out[u] = math.exp(lam * (math.log(p) - cost[u]))
                spk[(w, q)] = normalize(out)
        lst = listener(spk)
    return {json.dumps({"qud": q, "w": w}, sort_keys=True): Fraction(p) for (q, w), p in lst["the"].items()}
