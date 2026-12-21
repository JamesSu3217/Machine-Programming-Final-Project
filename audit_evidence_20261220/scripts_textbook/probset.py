"""Problem-set integrity: problem_set vs problem_set_frozen_1204; truth vs build_problems/answers; reference files."""
import collections, hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

A = load_json(os.path.join(PS, "problems.json")); B = load_json(os.path.join(PS0, "problems.json"))
TA = load_json(os.path.join(PS, "truth.json")); TB_ = load_json(os.path.join(PS0, "truth.json"))
PA = {p["id"]: p for p in A}; PB = {p["id"]: p for p in B}
out("n problems now/frozen:", len(PA), len(PB), "same id set:", set(PA) == set(PB), "same order:", [p["id"] for p in A] == [p["id"] for p in B])
FIXED = "S05 S20 S20-2 S28-2 S34-2 S36 S36-2 S45-2 S57 S57-2 S68 S71 S71-2 S73 S73-2 S75-2".split()
changed = collections.defaultdict(list)
for i in PA:
    for k in set(PA[i]) | set(PB[i]):
        if PA[i].get(k) != PB[i].get(k):
            changed[i].append(k)
out("problems.json: ids with any changed field:", len(changed), "== FIXED:", sorted(changed) == sorted(FIXED))
out("changed fields:", dict(collections.Counter(tuple(sorted(v)) for v in changed.values())))
tch = [i for i in TA if TA[i] != TB_[i]]
out("truth.json: ids changed:", len(tch), "== FIXED:", sorted(tch) == sorted(FIXED))
for i in FIXED:
    a, b = TA[i], TB_[i]
    same_ans = a["answer"] == b["answer"]
    pa = sorted(a["dist"].values()); pb = sorted(b["dist"].values())
    maxd = max(abs(x - y) for x, y in zip(pa, pb)) if len(pa) == len(pb) else None
    out("%-6s answer same: %s (%.10f) | support %d -> %d | sorted-probability max abs diff: %s | seconds %s->%s | tier %s | variant %s" % (
        i, same_ans, a["answer"], len(pb), len(pa), maxd, b.get("seconds"), a.get("seconds"), PA[i]["tier"], PA[i]["variant"]))
    out("        return_spec:", PA[i]["return_spec"])
    out("        query old:", PB[i]["query"])
    out("        query new:", PA[i]["query"])
    out("        old top keys:", list(b["dist"])[:2])
    out("        new top keys:", list(a["dist"])[:2])
# reference files
for name, d, Pd in (("now", PS, PA), ("frozen", PS0, PB)):
    refdir = os.path.join(d, "reference")
    files = sorted(f for f in os.listdir(refdir) if f.endswith(".wppl"))
    h = hashlib.sha256()
    bad = 0
    for f in files:
        raw = open(os.path.join(refdir, f), "rb").read()
        h.update(raw)
        i = f[:-5]
        if raw.decode("utf-8").rstrip("\n").replace("\r\n", "\n") != Pd[i]["reference"].rstrip("\n"):
            bad += 1
    out(name, "reference files:", len(files), "sha256 concat:", h.hexdigest(), "| differ from problems.json 'reference':", bad,
        "| problems without reference file:", sorted(set(Pd) - set(f[:-5] for f in files))[:5], len(set(Pd) - set(f[:-5] for f in files)))
# reference changed files
ch = [f for f in sorted(os.listdir(os.path.join(PS, "reference"))) if open(os.path.join(PS, "reference", f), "rb").read() != open(os.path.join(PS0, "reference", f), "rb").read()]
out("reference files that differ now vs frozen:", len(ch), [c[:-5] for c in ch] == sorted(FIXED), ch)

# build_problems/answers vs truth
out("\n== build_problems/answers vs truth.json ==")
AD = os.path.join(TB, "build_problems", "answers")
files = sorted(os.listdir(AD))
out("answers files:", len(files))
a0 = load_json(os.path.join(AD, files[0]))
out("keys:", list(a0.keys()))
cnt = collections.Counter(); notes = []
for f in files:
    i = f[:-5]
    a = load_json(os.path.join(AD, f))
    if i not in TA:
        cnt["not in truth"] += 1; continue
    keys = [k for k in a if k not in ("dist",)]
    ans = a.get("answer")
    if ans is None:
        cnt["no 'answer' key"] += 1
    else:
        if abs(ans - TA[i]["answer"]) <= 1e-9:
            cnt["answer equal (1e-9)"] += 1
        else:
            cnt["answer DIFFERENT"] += 1; notes.append((i, ans, TA[i]["answer"]))
    if "dist" in a:
        pa = sorted(a["dist"].values()); pt = sorted(TA[i]["dist"].values())
        if len(pa) == len(pt) and max(abs(x - y) for x, y in zip(pa, pt)) < 1e-9:
            cnt["dist probs equal (sorted, 1e-9)"] += 1
            if set(a["dist"]) == set(TA[i]["dist"]):
                cnt["dist keys identical"] += 1
            elif set(a["dist"]) == set(TB_[i]["dist"]):
                cnt["dist keys identical to FROZEN truth (old names)"] += 1
            else:
                cnt["dist keys differ from both"] += 1; notes.append((i, "keys differ"))
        else:
            cnt["dist probs DIFFERENT"] += 1; notes.append((i, "dist differs", len(pa), len(pt)))
out(dict(cnt))
for n in notes[:30]:
    out("  ", n)
out("answers ids not main variant:", [f[:-5] for f in files if PA.get(f[:-5], {}).get("variant") != "main"])
out("sample answers record (no dist):", {k: v for k, v in a0.items() if k != "dist"})

# verify/ python solutions present for every main problem?
VD = os.path.join(TB, "build_problems", "verify")
vf = set(f[:-3] for f in os.listdir(VD) if f.endswith(".py"))
mainids = [i for i, p in PA.items() if p["variant"] == "main"]
out("verify/*.py:", len(vf), "main ids missing a verify script:", [i for i in mainids if i not in vf])
