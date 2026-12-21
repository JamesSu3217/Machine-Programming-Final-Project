"""Consensus-vs-oracle scan, tolerance sensitivity, bootstrap variants, costs.csv / summary.md cross-check."""
import collections, csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np
trials = json.load(open(os.path.join(HERE, "_trials.json"), encoding="utf-8"))
T = truth(); P = problems()

# ---------------- 1. consensus on a non-oracle value
out("== [1] problems where many answers agree on a value different from the oracle ==")
vals = collections.defaultdict(list)     # pid -> [(value, source)]
for r in trials:
    if r["direct_value"] is not None:
        vals[r["problem_id"]].append((r["direct_value"], "D:%s-%s" % (r["model"], r["thinking"])))
    if r.get("webppl_final_value") is not None:
        vals[r["problem_id"]].append((r["webppl_final_value"], "W:%s-%s" % (r["model"], r["thinking"])))
rows = []
for pid, vs in vals.items():
    t = T[pid]["answer"]; tl = tol(t)
    wrong = [(v, s) for v, s in vs if abs(v - t) > tl]
    # greedy clustering of wrong values within 0.5% relative (or 2e-4 abs)
    wrong.sort()
    clusters = []
    for v, s in wrong:
        if clusters and abs(v - clusters[-1][0][0]) <= max(2e-4, 0.005 * abs(v)):
            clusters[-1].append((v, s))
        else:
            clusters.append([(v, s)])
    for c in clusters:
        fams = set(s.split(":")[1].split("-")[0] for _, s in c)
        nW = sum(1 for _, s in c if s.startswith("W:")); nD = len(c) - nW
        think_on = sum(1 for _, s in c if s.endswith("-on"))
        if len(fams) >= 3 and len(c) >= 5:
            ok = sum(1 for v, s in vs if abs(v - t) <= tl)
            rows.append((len(c), pid, t, np.median([v for v, _ in c]), len(fams), nD, nW, think_on, ok, len(vs)))
rows.sort(reverse=True)
out("cluster_size | problem | oracle | cluster median | families | from direct | from WebPPL | thinking-on | answers within tol of oracle / all numeric answers | tier | within 2x tol?")
for n, pid, t, med, nf, nD, nW, ton, ok, tot in rows:
    out("%3d | %-6s | %.6g | %.6g | %d | %d | %d | %d | %d/%d | %s | %s" % (n, pid, t, med, nf, nD, nW, ton, ok, tot, P[pid]["tier"], "near" if abs(med - t) <= 2 * tol(t) else ""))
out("clusters listed:", len(rows), "| with >=1 WebPPL member:", sum(1 for r in rows if r[6] > 0))

# per-problem solvability
out("\n== [1b] main problems never answered correctly by any method in any of the 10 complete cells ==")
okp = collections.Counter(); allp = collections.Counter()
for r in trials:
    if "webppl_final_correct" not in r:
        continue
    allp[r["problem_id"]] += 2
    okp[r["problem_id"]] += r["direct_correct"] + r["webppl_final_correct"]
never = [p for p in allp if okp[p] == 0]
out("never correct:", never)
low = sorted((okp[p] / allp[p], p) for p in allp)[:12]
out("lowest overall correct share:", [(p, "%.2f" % s, P[p]["tier"]) for s, p in low])
# webppl dist-pass count per problem across all cells (does any model reproduce the oracle distribution?)
dp = collections.Counter()
for r in trials:
    dp[r["problem_id"]] += r.get("webppl_final_correct", 0)
out("problems with zero WebPPL-correct finals in all 10 cells:", sorted(p for p in allp if dp[p] == 0))
dd = collections.Counter()
for r in trials:
    dd[r["problem_id"]] += r["direct_correct"]
out("problems with zero direct-correct answers in all cells:", sorted(p for p in allp if dd[p] == 0))

# ---------------- 2. tolerance sensitivity
out("\n== [2] tolerance sensitivity (direct / WebPPL final / delta, pp) ==")
def ok(v, t, kind):
    if v is None:
        return 0
    e = abs(v - t)
    if kind == "base":
        return int(e <= max(0.0005, 0.02 * abs(t)))
    if kind == "rel1%":
        return int(e <= max(0.0005, 0.01 * abs(t)))
    if kind == "rel0.5%":
        return int(e <= max(0.0005, 0.005 * abs(t)))
    if kind == "abs0.005":
        return int(e <= 0.005)
    if kind == "rel5%":
        return int(e <= max(0.0005, 0.05 * abs(t)))
    if kind == "abs1e-6":
        return int(e <= 1e-6)
    if kind == "4sig":
        return int(e <= max(0.0005, 0.0006 * abs(t)))
kinds = ["base", "rel5%", "rel1%", "rel0.5%", "4sig", "abs0.005"]
out("cell | " + " | ".join(kinds))
for f in FAMS:
    for th in ("off", "on"):
        rs = [r for r in trials if r["model"] == f and r["thinking"] == th and "webppl_final_correct" in r]
        if not rs:
            continue
        cells = []
        for k in kinds:
            d = sum(ok(r["direct_value"], r["truth"], k) for r in rs); w = sum(ok(r.get("webppl_final_value"), r["truth"], k) for r in rs)
            cells.append("%.1f/%.1f/%+.1f" % (100 * d / len(rs), 100 * w / len(rs), 100 * (w - d) / len(rs)))
        out("%s-%s | %s" % (f, th, " | ".join(cells)))

# ---------------- 3. bootstrap variants
out("\n== [3] bootstrap variants for final-minus-direct (10,000 draws each) ==")
def prep(rs):
    seeds = sorted(set(r["seed"] for r in rs)); idx = {s: i for i, s in enumerate(seeds)}
    n = np.zeros(len(seeds)); d = np.zeros(len(seeds))
    for r in rs:
        n[idx[r["seed"]]] += 1; d[idx[r["seed"]]] += r["webppl_final_correct"] - r["direct_correct"]
    return n, d
TEX = {("claude", "off"): (13.2, 29.4), ("claude", "on"): (1.2, 11.2), ("gpt", "off"): (37.2, 57.3), ("gpt", "on"): (3.8, 14.6),
       ("deepseek", "off"): (-13.7, 5.5), ("deepseek", "on"): (3.2, 16.3), ("glm", "off"): (12.6, 31.9), ("glm", "on"): (7.9, 22.2),
       ("gemini", "off"): (-0.6, 15.4), ("qwen", "off"): (-3.2, 15.4)}
E1R = {("claude", "off"): (13.0, 29.5), ("claude", "on"): (1.3, 11.1), ("gpt", "off"): (37.4, 57.3), ("gpt", "on"): (3.9, 14.7),
       ("deepseek", "off"): (-13.6, 5.9), ("deepseek", "on"): (3.2, 16.4), ("glm", "off"): (13.0, 32.1), ("glm", "on"): (7.9, 22.2),
       ("gemini", "off"): (-0.3, 15.7), ("qwen", "off"): (-3.1, 15.6)}
for f in FAMS:
    for th in ("off", "on"):
        rs = [r for r in trials if r["model"] == f and r["thinking"] == th and "webppl_final_correct" in r]
        if not rs:
            continue
        n, d = prep(rs)
        los, his = [], []
        for sd in range(30):
            rng = np.random.default_rng(1000 + sd)
            draw = rng.integers(0, len(n), size=(10000, len(n)))
            st = 100 * d[draw].sum(1) / n[draw].sum(1)
            lo, hi = np.percentile(st, [2.5, 97.5]); los.append(lo); his.append(hi)
        # fixed-denominator variant and seed-mean variant
        rng = np.random.default_rng(5)
        draw = rng.integers(0, len(n), size=(10000, len(n)))
        st2 = 100 * d[draw].sum(1) / n.sum(); lo2, hi2 = np.percentile(st2, [2.5, 97.5])
        st3 = 100 * (d / n)[draw].mean(1); lo3, hi3 = np.percentile(st3, [2.5, 97.5])
        # problem-level cluster (154) and naive trial-level
        probs = sorted(set(r["problem_id"] for r in rs)); pi = {p: i for i, p in enumerate(probs)}
        pn = np.zeros(len(probs)); pd_ = np.zeros(len(probs))
        for r in rs:
            pn[pi[r["problem_id"]]] += 1; pd_[pi[r["problem_id"]]] += r["webppl_final_correct"] - r["direct_correct"]
        dr = rng.integers(0, len(pn), size=(10000, len(pn)))
        st4 = 100 * pd_[dr].sum(1) / pn[dr].sum(1); lo4, hi4 = np.percentile(st4, [2.5, 97.5])
        tv = np.array([r["webppl_final_correct"] - r["direct_correct"] for r in rs], dtype=float)
        dr = rng.integers(0, len(tv), size=(10000, len(tv)))
        st5 = 100 * tv[dr].mean(1); lo5, hi5 = np.percentile(st5, [2.5, 97.5])
        tx = TEX[(f, th)]; e1 = E1R[(f, th)]
        inside = (min(los) - 0.05 <= tx[0] <= max(los) + 0.05) and (min(his) - 0.05 <= tx[1] <= max(his) + 0.05)
        out("%s-%s point %+.1f | seed-cluster ratio CI over 30 RNG seeds: lo in [%.1f, %.1f], hi in [%.1f, %.1f] | tex [%.1f, %.1f] within MC range: %s | E1_REPORT [%.1f, %.1f] | fixed-denominator [%.1f, %.1f] | mean of seed means [%.1f, %.1f] | cluster=problem [%.1f, %.1f] | naive trial-level [%.1f, %.1f]" % (
            f, th, 100 * d.sum() / n.sum(), min(los), max(los), min(his), max(his), tx[0], tx[1], inside, e1[0], e1[1], lo2, hi2, lo3, hi3, lo4, hi4, lo5, hi5))

# macro (per-problem equal weight) vs micro
out("\n== [3b] micro (trial-weighted) vs macro (each problem weight 1) vs seed-macro ==")
for f in FAMS:
    for th in ("off", "on"):
        rs = [r for r in trials if r["model"] == f and r["thinking"] == th and "webppl_final_correct" in r]
        if not rs:
            continue
        bp = collections.defaultdict(list)
        for r in rs:
            bp[r["problem_id"]].append(r)
        md = np.mean([np.mean([r["direct_correct"] for r in v]) for v in bp.values()]); mw = np.mean([np.mean([r["webppl_final_correct"] for r in v]) for v in bp.values()])
        # first-sample only
        s0 = [r for r in rs if r["sample"] == 0]
        out("%s-%s micro D %.1f W %.1f d %+.1f | problem-macro D %.1f W %.1f d %+.1f | sample-0 only (n=%d) D %.1f W %.1f d %+.1f" % (
            f, th, 100 * np.mean([r["direct_correct"] for r in rs]), 100 * np.mean([r["webppl_final_correct"] for r in rs]),
            100 * np.mean([r["webppl_final_correct"] - r["direct_correct"] for r in rs]), 100 * md, 100 * mw, 100 * (mw - md),
            len(s0), 100 * np.mean([r["direct_correct"] for r in s0]), 100 * np.mean([r["webppl_final_correct"] for r in s0]),
            100 * np.mean([r["webppl_final_correct"] - r["direct_correct"] for r in s0])))
# within-problem agreement across the 3 samples (T3/T4)
out("\n== [3c] within-problem sample agreement (T3/T4: all 3 samples same correctness) ==")
for f in MAIN4:
    for th in ("off", "on"):
        rs = [r for r in trials if r["model"] == f and r["thinking"] == th and r["tier"] in ("T3", "T4")]
        bp = collections.defaultdict(list)
        for r in rs:
            bp[r["problem_id"]].append(r)
        sd = sum(1 for v in bp.values() if len(set(r["direct_correct"] for r in v)) == 1); sw = sum(1 for v in bp.values() if len(set(r["webppl_final_correct"] for r in v)) == 1)
        out("%s-%s problems=%d | direct all-same %d | webppl all-same %d" % (f, th, len(bp), sd, sw))

# ---------------- 4. costs.csv cross-check
out("\n== [4] costs.csv vs records ==")
rows = list(csv.DictReader(open(os.path.join(E1, "costs.csv"), encoding="utf-8")))
out("costs.csv rows:", len(rows), "| by mode:", dict(collections.Counter(r["mode"] for r in rows)))
key = {}
for r in trials:
    key[("direct", r["model"] + ("-think" if r["thinking"] == "on" else ""), r["problem_id"], r["sample"])] = (r["direct_correct"], r["direct_in_tokens"], r["direct_out_tokens"], r["direct_cost"])
    if "webppl_final_correct" in r:
        key[("repair", r["model"] + ("-think" if r["thinking"] == "on" else ""), r["problem_id"], r["sample"])] = (r["webppl_final_correct"], r["webppl_in_tokens"], r["webppl_out_tokens"], r["webppl_cost"])
mm = collections.Counter(); missing = 0
for r in rows:
    k = (r["mode"], r["model"], r["problem"], int(r["sample"]))
    if k not in key:
        missing += 1; continue
    kc, i, o, c = key[k]
    if int(r["key_correct"]) != kc: mm["key_correct"] += 1
    if int(float(r["input_tokens"])) != i: mm["input_tokens"] += 1
    if int(float(r["output_tokens"])) != o: mm["output_tokens"] += 1
    if r["cost_usd"] not in ("", "None") and abs(float(r["cost_usd"]) - c) > 1e-6: mm["cost"] += 1
out("rows not in my trial table:", missing, "| my trial keys not in costs.csv:", len(set(key) - set((r["mode"], r["model"], r["problem"], int(r["sample"])) for r in rows)), "| field mismatches:", dict(mm) or "none")

# ---------------- 5. summary.md headline table cross-check
out("\n== [5] summary.md 'Key probability accuracy' table vs recomputation ==")
sm = open(os.path.join(E1, "summary.md"), encoding="utf-8").read().splitlines()
out("summary.md lines:", len(sm)); out("  line1:", sm[0]); out("  line3:", sm[2][:400]); out("  line5:", sm[4][:600])
i0 = sm.index("## Key probability accuracy")
for line in sm[i0 + 4:]:
    if not line.startswith("|"):
        break
    c = [x.strip() for x in line.strip("|").split("|")]
    name = c[0]; f, th = fam_think(name)
    rs = [r for r in trials if r["model"] == f and r["thinking"] == th]
    rw = [r for r in rs if "webppl_final_correct" in r]
    mine = ("%d/%d" % (sum(r["direct_correct"] for r in rs), len(rs)),
            "%d/%d" % (sum(r["webppl_first_correct"] for r in rw), len(rw)) if rw else "-",
            "%d/%d" % (sum(r["webppl_final_correct"] for r in rw), len(rw)) if rw else "-")
    theirs = tuple(x.split(" (")[0] for x in c[1:4])
    out("  %-15s summary.md %s | recomputed %s | %s" % (name, theirs, mine, "OK" if theirs == mine else "DIFF"))
