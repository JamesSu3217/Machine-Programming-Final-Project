import json, sys, os, glob
import numpy as np
e1 = os.path.join(sys.argv[1], "task1-textbook", "schemeB-pilot", "results", "e1")
FIX = {"S05","S20","S20-2","S28-2","S34-2","S36","S36-2","S45-2","S57","S57-2","S68","S71","S71-2","S73","S73-2","S75-2"}
probs = {p["id"]: p for p in json.load(open(os.path.join(sys.argv[1], "task1-textbook", "build_problems", "problem_set", "problems.json"), encoding="utf-8"))}
D = {}; W = {}
for path in glob.glob(os.path.join(e1, "direct", "*", "*.json")):
    d = json.load(open(path, encoding="utf-8")); D[(d["model"], d["problem"], d["sample"])] = d
nreg = 0; regkeys = None
for path in glob.glob(os.path.join(e1, "repair", "*", "*.json")):
    d = json.load(open(path, encoding="utf-8")); W[(d["model"], d["problem"], d["sample"])] = d
    if "regraded_1205" in d:
        nreg += 1
        if regkeys is None: regkeys = d["regraded_1205"]
print("files with regraded_1205:", nreg, "; problems:", sorted({k[1] for k, w in W.items() if "regraded_1205" in w}) == sorted(FIX))
print("sample regraded_1205 record:", json.dumps(regkeys)[:600])
def boot(pairs, draws=10000, seed=5):
    seeds = sorted({p[0] for p in pairs}); idx = {s: i for i, s in enumerate(seeds)}
    s = np.zeros(len(seeds)); n = np.zeros(len(seeds))
    for sd, d, w in pairs: s[idx[sd]] += w - d; n[idx[sd]] += 1
    rng = np.random.default_rng(seed); ii = rng.integers(0, len(seeds), size=(draws, len(seeds)))
    st = 100 * s[ii].sum(1) / n[ii].sum(1)
    return np.percentile(st, 2.5), np.percentile(st, 97.5)
print("\n%-15s | %-22s | %-28s | %-34s" % ("model", "pre-fix web / delta", "post-fix web / delta [CI]", "drop 16 problems: n, delta [CI]"))
for m in ["claude", "gpt", "deepseek", "glm", "claude-think", "gpt-think", "deepseek-think", "glm-think", "gemini", "qwen"]:
    keys = [k for k in W if k[0] == m and k in D]
    pre = post = dcor = 0; pairs = []; pairs_drop = []; pairs_pre = []
    for k in keys:
        w = W[k]; cd = int(D[k]["grade"]["status"] == "pass"); cw = int((w.get("key") or {}).get("status") == "pass")
        old = cw
        if "regraded_1205" in w:
            r = w["regraded_1205"]
            ok = None
            for cand in ("old_key", "key_before", "key"):
                if isinstance(r, dict) and cand in r: ok = r[cand]
            if ok is None and isinstance(r, dict):
                for kk, vv in r.items():
                    if "key" in kk and isinstance(vv, dict) and "status" in vv: ok = vv
            old = int((ok or {}).get("status") == "pass")
        pre += old; post += cw; dcor += cd
        sd = probs[k[1]]["seed"]
        pairs.append((sd, cd, cw)); pairs_pre.append((sd, cd, old))
        if k[1] not in FIX: pairs_drop.append((sd, cd, cw))
    n = len(keys); lo, hi = boot(pairs); lo2, hi2 = boot(pairs_drop); lo0, hi0 = boot(pairs_pre)
    dd = 100 * sum(w - d for _, d, w in pairs_drop) / len(pairs_drop)
    print("%-15s | %3d (%.1f%%) %+5.1f [%.1f,%.1f] | %3d (%.1f%%) %+5.1f [%.1f, %.1f] | n=%d %+5.1f [%.1f, %.1f]" % (m, pre, 100 * pre / n, 100 * (pre - dcor) / n, lo0, hi0, post, 100 * post / n, 100 * (post - dcor) / n, lo, hi, len(pairs_drop), dd, lo2, hi2))
