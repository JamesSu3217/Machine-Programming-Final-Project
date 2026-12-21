"""T4-only CIs: resample only seeds that have T4 problems (A) vs resample all 77 seeds and take the T4 ratio (B)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np
trials = json.load(open(os.path.join(HERE, "_trials.json"), encoding="utf-8"))
allseeds = sorted(set(r["seed"] for r in trials))
REP = {("gemini", "off"): (7.1, 40.5), ("qwen", "off"): (8.8, 40.4), ("claude", "on"): (2.4, 26.4), ("gpt", "on"): (8.5, 33.3),
       ("deepseek", "on"): (8.9, 33.3), ("glm", "on"): (18.4, 41.0), ("claude", "off"): (21.7, 48.6), ("gpt", "off"): (36.2, 66.7),
       ("deepseek", "off"): (-2.7, 25.4), ("glm", "off"): (7.7, 33.3)}
for (f, th), rep in REP.items():
    rs = [r for r in trials if r["model"] == f and r["thinking"] == th and r["tier"] == "T4" and "webppl_final_correct" in r]
    res = []
    for variant in ("A", "B"):
        seeds = sorted(set(r["seed"] for r in rs)) if variant == "A" else allseeds
        idx = {s: i for i, s in enumerate(seeds)}
        n = np.zeros(len(seeds)); d = np.zeros(len(seeds))
        for r in rs:
            n[idx[r["seed"]]] += 1; d[idx[r["seed"]]] += r["webppl_final_correct"] - r["direct_correct"]
        los, his = [], []
        for sd in range(20):
            rng = np.random.default_rng(500 + sd); dr = rng.integers(0, len(n), size=(10000, len(n)))
            st = 100 * d[dr].sum(1) / np.maximum(n[dr].sum(1), 1)
            lo, hi = np.percentile(st, [2.5, 97.5]); los.append(lo); his.append(hi)
        res.append("%s(%d clusters): lo %.1f..%.1f hi %.1f..%.1f" % (variant, len(seeds), min(los), max(los), min(his), max(his)))
    out("%s-%s T4 point %+.1f | reported [%.1f, %.1f] | %s | %s" % (f, th, 100 * sum(r["webppl_final_correct"] - r["direct_correct"] for r in rs) / len(rs), rep[0], rep[1], res[0], res[1]))
