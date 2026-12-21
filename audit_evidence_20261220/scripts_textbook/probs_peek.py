import json, os, sys, collections, hashlib
B = r"C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit\wt_yibo\task1-textbook"
PS = os.path.join(B, "build_problems", "problem_set")
PS0 = os.path.join(B, "build_problems", "problem_set_frozen_1204")
out = sys.stdout.buffer
def w(*a):
    out.write((" ".join(str(x) for x in a) + "\n").encode("utf-8"))
pj = json.load(open(os.path.join(PS, "problems.json"), encoding="utf-8"))
w(type(pj), len(pj))
P = pj["problems"] if isinstance(pj, dict) else pj
w("keys of first:", list(P[0].keys()))
p0 = dict(P[0]);
for k, v in p0.items():
    w("  ", k, "=", (v[:200] + "...") if isinstance(v, str) and len(v) > 200 else v)
w(collections.Counter(p.get("variant", "main") for p in P))
main = [p for p in P if p.get("variant", "main") == "main"]
w("main", len(main), collections.Counter(p.get("tier") for p in main), collections.Counter(p.get("level") for p in main))
w("modes", collections.Counter(str(p.get("modes")) for p in P))
w("kinds", collections.Counter((p.get("category") or "").split(":")[0] for p in main))
w("tier x kind", sorted(collections.Counter((p.get("tier"), (p.get("category") or "").split(":")[0]) for p in main).items()))
# other keys across all
allkeys = collections.Counter(k for p in P for k in p)
w("allkeys", allkeys)
T = json.load(open(os.path.join(PS, "truth.json"), encoding="utf-8"))
w("truth n", len(T), "keys of first:", list(next(iter(T.values())).keys()))
ids = [p["id"] for p in main]
w("ids sample", ids[:12])
w("planned trials", sum(3 if p["tier"] in ("T3", "T4") else 1 for p in main))
# seed id
w("seed field?", [ (p["id"], p.get("seed")) for p in main[:6]])
for h in ("problems.json", "truth.json"):
    for d in (PS, PS0):
        w(h, os.path.basename(d), hashlib.sha256(open(os.path.join(d, h), "rb").read()).hexdigest())
