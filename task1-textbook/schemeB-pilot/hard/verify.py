"""Check the hard problems' answers with independent plain-Python solutions (exact fractions, no WebPPL).

Each function below is written from the problem text, not from the reference program, and computes the
same distribution as the problem's `return_spec`. The script compares them with truth.json (which the
WebPPL reference programs produce) and fails if any total variation distance exceeds 1e-9.

Usage (inside schemeB-pilot/hard):  python3 verify.py
"""
import json
import math
import os
import sys
from fractions import Fraction as F
from itertools import product


def norm(d):
    z = sum(d.values())
    return {k: v / z for k, v in d.items()}


# H01 diagnosis: 6 diseases, 5 symptoms, noisy-OR with leak, present and absent symptoms
def h01():
    prior = {"cold": F(25, 100), "flu": F(8, 100), "strep": F(4, 100), "pneumonia": F(2, 100),
             "allergy": F(15, 100), "mono": F(3, 100)}
    sym = {  # symptom: ({disease: p}, leak)
        "fever": ({"flu": F(8, 10), "strep": F(6, 10), "pneumonia": F(7, 10), "mono": F(5, 10)}, F(2, 100)),
        "cough": ({"cold": F(5, 10), "flu": F(5, 10), "pneumonia": F(8, 10)}, F(5, 100)),
        "sore": ({"cold": F(4, 10), "strep": F(9, 10), "allergy": F(2, 10), "mono": F(7, 10)}, F(3, 100)),
        "fatigue": ({"flu": F(6, 10), "pneumonia": F(5, 10), "mono": F(9, 10)}, F(1, 10)),
        "runny": ({"cold": F(7, 10), "allergy": F(8, 10)}, F(5, 100)),
    }
    evidence = {"fever": True, "cough": True, "sore": True, "fatigue": False, "runny": False}
    names = list(prior)
    post = {}
    for bits in product([False, True], repeat=6):
        has = dict(zip(names, bits))
        w = F(1)
        for d in names:
            w *= prior[d] if has[d] else 1 - prior[d]
        for s, (causes, leak) in sym.items():
            p_off = 1 - leak
            for d, p in causes.items():
                if has[d]:
                    p_off *= 1 - p
            w *= (1 - p_off) if evidence[s] else p_off
        key = (has["strep"], has["flu"])
        post[key] = post.get(key, 0) + w
    post = norm(post)
    return post, sum(v for (st, fl), v in post.items() if st)


# H02 HMM: 3 weather states, 6 days, day 4 activity unknown
def h02():
    S = ["sunny", "cloudy", "rainy"]
    init = {"sunny": F(5, 10), "cloudy": F(3, 10), "rainy": F(2, 10)}
    T = {"sunny": {"sunny": F(6, 10), "cloudy": F(3, 10), "rainy": F(1, 10)},
         "cloudy": {"sunny": F(3, 10), "cloudy": F(4, 10), "rainy": F(3, 10)},
         "rainy": {"sunny": F(2, 10), "cloudy": F(3, 10), "rainy": F(5, 10)}}
    E = {"sunny": {"walk": F(6, 10), "shop": F(3, 10), "read": F(1, 10)},
         "cloudy": {"walk": F(3, 10), "shop": F(4, 10), "read": F(3, 10)},
         "rainy": {"walk": F(1, 10), "shop": F(3, 10), "read": F(6, 10)}}
    obs = ["walk", "shop", "read", None, "read", "walk"]
    post = {s: F(0) for s in S}
    for path in product(S, repeat=6):
        w = init[path[0]]
        for t in range(1, 6):
            w *= T[path[t - 1]][path[t]]
        for t, o in enumerate(obs):
            if o is not None:
                w *= E[path[t]][o]
        post[path[3]] += w
    post = norm(post)
    return post, post["rainy"]


# H03 RSA with partial access: 4 apples, each red w.p. 0.6, speaker sees 3 of 4, listener hears 'some'
def h03(n=4, base=F(6, 10), access=3, heard="some"):
    states = range(n + 1)
    prior = {s: F(math.comb(n, s)) * base ** s * (1 - base) ** (n - s) for s in states}
    meaning = {"none": lambda s: s == 0, "some": lambda s: s > 0, "all": lambda s: s == n}
    utts = ["none", "some", "all"]
    L0 = {u: norm({s: prior[s] for s in states if meaning[u](s)}) for u in utts}

    def obs_dist(s):  # number of red apples among `access` seen, hypergeometric
        return {o: F(math.comb(s, o) * math.comb(n - s, access - o), math.comb(n, access))
                for o in range(access + 1) if o <= s and access - o <= n - s}

    def belief(o):
        return norm({s: prior[s] * obs_dist(s).get(o, 0) for s in states if obs_dist(s).get(o, 0) > 0})

    def speaker(o):
        b = belief(o)
        return norm({u: sum(b[s] * L0[u].get(s, 0) for s in b) for u in utts
                     if sum(b[s] * L0[u].get(s, 0) for s in b) > 0})

    L1 = norm({s: prior[s] * sum(po * speaker(o).get(heard, 0) for o, po in obs_dist(s).items()) for s in states})
    L1 = {s: v for s, v in L1.items() if v > 0}
    return L1, L1.get(n, 0)


# H04 pedagogy with intervals on positions 1..5, level-2 learner shown position 2
def h04(npos=5, depth=2, shown=2, target=(2, 2)):
    X = list(range(1, npos + 1))
    H = [(i, j) for i in X for j in X if i <= j]
    inside = lambda x, h: h[0] <= x <= h[1]

    def L(k, x):
        if k == 0:
            return norm({h: F(1, h[1] - h[0] + 1) for h in H if inside(x, h)})
        return norm({h: Tch(k - 1, h).get(x, 0) for h in H if Tch(k - 1, h).get(x, 0) > 0})

    cacheT = {}

    def Tch(k, h):
        if (k, h) not in cacheT:
            cacheT[(k, h)] = norm({x: L(k, x).get(h, 0) for x in X if L(k, x).get(h, 0) > 0})
        return cacheT[(k, h)]

    post = L(depth, shown)
    return post, post.get(target, 0)


# H05 frog on pads 0..6 from pad 3, never on pad 2, ends on pad 6, watched at most 8 jumps
def h05():
    moves = [(1, F(4, 10)), (-1, F(4, 10)), (0, F(2, 10))]
    dist = {}

    def go(pos, t, w, visited2):
        if pos in (0, 6) or t == 8:
            if not visited2 and pos == 6:
                dist[t] = dist.get(t, 0) + w
            return
        for d, p in moves:
            np_ = pos + d
            go(np_, t + 1, w * p, visited2 or np_ == 2)

    go(3, 0, F(1), False)
    dist = norm(dist)
    return dist, dist.get(5, 0)


# H06 coin: fair w.p. 1/2, else trick with p uniform on 0.1..0.9; HHTHHHHTHH then one more toss
def h06():
    seq = "HHTHHHHTHH"
    nh, nt = seq.count("H"), seq.count("T")
    joint = {}
    hyps = [(True, F(1, 2), F(1, 2))] + [(False, F(k, 10), F(1, 2) * F(1, 9)) for k in range(1, 10)]
    for fair, p, w in hyps:
        lik = w * p ** nh * (1 - p) ** nt
        joint[(fair, True)] = joint.get((fair, True), 0) + lik * p
        joint[(fair, False)] = joint.get((fair, False), 0) + lik * (1 - p)
    joint = norm(joint)
    return joint, sum(v for (f, nxt), v in joint.items() if nxt)


# H07 blickets: 4 blocks, prior 0.3, noisy-OR 0.8 per blicket, spontaneous 0.1, four trials
def h07():
    trials = [("AB", True), ("BC", False), ("ACD", True), ("D", False), ("AC", False)]
    post = {}
    for bits in product([False, True], repeat=4):
        b = dict(zip("ABCD", bits))
        w = F(1)
        for blk in "ABCD":
            w *= F(3, 10) if b[blk] else F(7, 10)
        for on_machine, lit in trials:
            p_off = F(9, 10)
            for blk in on_machine:
                if b[blk]:
                    p_off *= F(2, 10)
            w *= (1 - p_off) if lit else p_off
        post[bits] = w
    post = norm(post)
    return post, sum(v for bits, v in post.items() if bits[0])


# H08 five doors, host opens 4, 2, 5 with lowest-door bias 0.5
def h08():
    post = {}
    opened = [4, 2, 5]
    for car in range(1, 6):
        w = F(1, 5)
        closed = {2, 3, 4, 5}
        for o in opened:
            allowed = sorted(d for d in closed if d != car)
            if o not in allowed:
                w = F(0)
                break
            p = F(1, 2) * F(1, len(allowed)) + (F(1, 2) if o == allowed[0] else 0)
            w *= p
            closed.discard(o)
        post[car] = w
    post = norm({k: v for k, v in post.items() if v > 0})
    return post, post.get(3, 0)


# H09 hide and seek, level-3 hider
def h09(level=3):
    prior = {1: F(4, 10), 2: F(3, 10), 3: F(2, 10), 4: F(1, 10)}
    seeker = {0: dict(prior)}
    hider = {}
    for k in range(level + 1):
        if k >= 1:
            seeker[k] = norm({b: prior[b] * hider[k - 1][b] for b in prior})
        hider[k] = norm({b: prior[b] * (1 - seeker[k][b]) for b in prior})
    return hider[level], hider[level][1]


# H10 factory quality, two tested machines, first item of a third machine
def h10():
    qprior = {"low": F(3, 10), "medium": F(5, 10), "high": F(2, 10)}
    rates = {"low": [F(1, 10), F(3, 10)], "medium": [F(5, 100), F(15, 100)], "high": [F(1, 100), F(5, 100)]}
    data = [(5, 2), (5, 0)]  # (items, defective) for machines 1 and 2

    def lik(r, n, k):
        return math.comb(n, k) * r ** k * (1 - r) ** (n - k)

    joint = {}
    for q, pq in qprior.items():
        w = pq
        for n, k in data:
            w *= sum(F(1, 2) * lik(r, n, k) for r in rates[q])
        p_def = sum(F(1, 2) * r for r in rates[q])
        joint[(q, True)] = joint.get((q, True), 0) + w * p_def
        joint[(q, False)] = joint.get((q, False), 0) + w * (1 - p_def)
    joint = norm(joint)
    return joint, sum(v for (q, d), v in joint.items() if d)


HERE = os.path.dirname(os.path.abspath(__file__))


def canonical_key(pid, k):
    """Python key -> the canonical JSON string the grader uses for the WebPPL return value."""
    dumps = lambda v: json.dumps(v, sort_keys=True, separators=(",", ":"))
    if pid == "H01":
        return dumps({"strep": k[0], "flu": k[1]})
    if pid == "H04":
        return dumps([k[0], k[1]])
    if pid == "H06":
        return dumps({"fair": k[0], "nextHeads": k[1]})
    if pid == "H07":
        return dumps(dict(zip("ABCD", k)))
    if pid == "H10":
        return dumps({"quality": k[0], "defective": k[1]})
    return dumps(k)


def main():
    truth = json.load(open(os.path.join(HERE, "truth.json"), encoding="utf-8"))
    bad = []
    for pid in sorted(truth):
        dist, ans = globals()[pid.lower()]()
        mine = {canonical_key(pid, k): float(v) for k, v in dist.items() if v > 0}
        ref = truth[pid]["dist"]
        tv = 0.5 * sum(abs(mine.get(k, 0) - ref.get(k, 0)) for k in set(mine) | set(ref))
        ok = tv < 1e-9
        print("%s  %s  tv=%.1e  answer=%.6f" % (pid, "ok  " if ok else "FAIL", tv, float(ans)))
        if not ok:
            bad.append(pid)
    print("ALL ANSWERS CONFIRMED" if not bad else "MISMATCH: %s" % ", ".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
