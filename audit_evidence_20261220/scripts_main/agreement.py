import json, sys, os, glob
from collections import defaultdict
e1 = os.path.join(sys.argv[1], "task1-textbook", "schemeB-pilot", "results", "e1")
def tol(p): return max(0.0005, 0.02 * abs(p))
D = {}; W = {}
for path in glob.glob(os.path.join(e1, "direct", "*", "*.json")):
    d = json.load(open(path, encoding="utf-8")); D[(d["model"], d["problem"], d["sample"])] = d
for path in glob.glob(os.path.join(e1, "repair", "*", "*.json")):
    d = json.load(open(path, encoding="utf-8")); W[(d["model"], d["problem"], d["sample"])] = d
print("direct files", len(D), "repair files", len(W))
# check consistency of abs_error/status with tolerance: recover truth = value -/+ abs_error not possible; use key from web pass
truth = {}
for k, w in W.items():
    key = w.get("key") or {}
    if key.get("status") == "pass" and key.get("abs_error") == 0.0:
        truth.setdefault(k[1], key["value"])
print("problems with exact-truth recovered from a passing program:", len(truth))
bad = 0; n = 0
for k, d in D.items():
    g = d["grade"]
    if g.get("value") is not None and k[1] in truth:
        n += 1
        ok = abs(g["value"] - truth[k[1]]) <= tol(truth[k[1]])
        if ok != (g["status"] == "pass"): bad += 1
print("direct regrade against recovered truth: checked", n, "disagreements", bad)
bad = 0; n = 0
for k, w in W.items():
    g = w.get("key") or {}
    if g.get("value") is not None and k[1] in truth:
        n += 1
        ok = abs(g["value"] - truth[k[1]]) <= tol(truth[k[1]])
        if ok != (g["status"] == "pass"): bad += 1
print("webppl key regrade against recovered truth: checked", n, "disagreements", bad)
print()
print("%-15s %5s %7s %7s %9s %9s %8s | alt-def agree%% corr%%" % ("model", "n", "agree", "agree%", "corr|agr", "corr|agr%", "either%"))
for m in ["claude", "gpt", "deepseek", "glm", "claude-think", "gpt-think", "deepseek-think", "glm-think"]:
    keys = [k for k in D if k[0] == m and k in W]
    agree = corr = either = 0; agree2 = corr2 = 0
    for k in keys:
        vd = D[k]["grade"].get("value"); kw = (W[k].get("key") or {}); vw = kw.get("value")
        cd = D[k]["grade"]["status"] == "pass"; cw = kw.get("status") == "pass"
        either += (cd or cw)
        if vd is not None and vw is not None:
            if abs(vd - vw) <= max(0.0005, 0.02 * max(abs(vd), abs(vw))):
                agree += 1; corr += (cd and cw)
            if abs(vd - vw) <= max(0.0005, 0.02 * abs(vw)):
                agree2 += 1; corr2 += (cd or cw)
    print("%-15s %5d %7d %6.1f%% %9d %8.1f%% %7.1f%% | %.1f%% %.1f%%" % (m, len(keys), agree, 100 * agree / len(keys), corr, 100 * corr / max(1, agree), 100 * either / len(keys), 100 * agree2 / len(keys), 100 * corr2 / max(1, agree2)))
# timestamps
ts = sorted(d.get("called_at") for d in D.values() if d.get("called_at"))
print("\ndirect called_at range:", ts[0], "->", ts[-1])
ts = sorted(a.get("called_at") for w in W.values() for a in (w.get("attempts") or []) if a.get("called_at"))
print("repair called_at range:", ts[0], "->", ts[-1])
by = defaultdict(list)
for k, d in D.items():
    if d.get("called_at"): by[k[0]].append(d["called_at"])
for k, w in W.items():
    for a in (w.get("attempts") or []):
        if a.get("called_at"): by[k[0] + " (repair)"].append(a["called_at"])
for m in sorted(by): print("  %-26s %s -> %s  (n=%d)" % (m, min(by[m]), max(by[m]), len(by[m])))
print("model_id values:", sorted({(d["model"], d.get("model_id")) for d in D.values()}))
print("temperature values:", {str(d.get("temperature")) for d in D.values()} | {str(w.get("temperature")) for w in W.values()}, "max_retries:", {w.get("max_retries") for w in W.values()})
