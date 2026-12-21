import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np
trials = json.load(open(os.path.join(HERE, "_trials.json"), encoding="utf-8"))
def boot(rs, a, b, sd=3):
    seeds = sorted(set(r["seed"] for r in rs)); idx = {s: i for i, s in enumerate(seeds)}
    n = np.zeros(len(seeds)); d = np.zeros(len(seeds))
    for r in rs:
        n[idx[r["seed"]]] += 1; d[idx[r["seed"]]] += r[a] - r[b]
    rng = np.random.default_rng(sd); dr = rng.integers(0, len(n), size=(10000, len(n)))
    st = 100 * d[dr].sum(1) / n[dr].sum(1)
    return 100 * d.sum() / n.sum(), np.percentile(st, 2.5), np.percentile(st, 97.5)
out("== first program minus direct (one generation each), seed-cluster bootstrap ==")
for f in FAMS:
    for th in ("off", "on"):
        rs = [r for r in trials if r["model"] == f and r["thinking"] == th and "webppl_final_correct" in r]
        if rs:
            b = boot(rs, "webppl_first_correct", "direct_correct")
            out("%s-%s first-direct %+.1f [%.1f, %.1f]" % (f, th, b[0], b[1], b[2]))
out("\n== bounds on the role of the output cap (thinking on): direct accuracy if every cut-off/timeout answer were counted correct (upper bound, not a prediction) ==")
for f in MAIN4:
    for th in ("off", "on"):
        rs = [r for r in trials if r["model"] == f and r["thinking"] == th]
        n = len(rs); d = sum(r["direct_correct"] for r in rs); cut = sum(r["direct_state"] in ("cut_off", "timeout") for r in rs)
        w = sum(r["webppl_final_correct"] for r in rs)
        arrived = [r for r in rs if r["direct_state"] not in ("cut_off", "timeout")]
        out("%s-%s direct %d/%d (%.1f) | cut-off or timeout %d | upper bound %.1f | WebPPL final %.1f | delta at bound %+.1f | on trials where a direct reply arrived (n=%d): direct %.1f, WebPPL %.1f" % (
            f, th, d, n, 100 * d / n, cut, 100 * (d + cut) / n, 100 * w / n, 100 * (w - d - cut) / n, len(arrived),
            100 * np.mean([r["direct_correct"] for r in arrived]), 100 * np.mean([r["webppl_final_correct"] for r in arrived])))
out("\n== T4 share of direct failure types, thinking on ==")
for f in MAIN4:
    rs = [r for r in trials if r["model"] == f and r["thinking"] == "on"]
    out(f, dict(collections.Counter((r["tier"], r["direct_state"]) for r in rs if not r["direct_correct"])))
