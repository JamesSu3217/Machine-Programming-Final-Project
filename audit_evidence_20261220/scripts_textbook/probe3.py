"""Try to reproduce 3/2374, 98/364, 37/158 (array callback methods in final programs)."""
import collections, itertools, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
recs = [r for r in load_all() if r["grade"]["status"] != "api_error"]
T = truth()
rep = [r for r in recs if r["mode"] == "repair"]
main8 = [r for r in rep if fam_think(r["_dir"])[0] in MAIN4]
def klass(r):
    s = r["grade"]["status"]
    return "correct" if s == "pass" else ("wrong" if s == "wrong_distribution" else "novalid")
rx = re.compile(r"(?<![_\w])?\.\s*(\w+)\s*\(")
meths = collections.defaultdict(lambda: collections.Counter())
per = []
for r in main8:
    code = r["attempts"][-1].get("code") or ""
    found = set()
    for m in re.finditer(r"(.)\.(\w+)\s*\(", code):
        if m.group(1) == "_":
            continue
        found.add(m.group(2))
    per.append((klass(r), found, r))
    for f in found:
        meths[f][klass(r)] += 1
out("method-call names (any .name( not preceded by _) by final class [correct, novalid, wrong], sorted by novalid:")
for k, v in sorted(meths.items(), key=lambda kv: -(kv[1]["novalid"] + kv[1]["wrong"]))[:45]:
    out("  %-18s %5d %5d %5d" % (k, v["correct"], v["novalid"], v["wrong"]))
CB = ["map", "filter", "reduce", "forEach", "some", "every", "find", "findIndex", "sort", "flatMap", "reduceRight", "findLast", "findLastIndex"]
def count(S):
    c = collections.Counter()
    for k, found, _ in per:
        if found & S:
            c[k] += 1
    return c["correct"], c["novalid"], c["wrong"]
out("\nsubsets of callback-taking methods giving correct==3:")
hits = []
for n in range(1, len(CB) + 1):
    for S in itertools.combinations(CB, n):
        c = count(set(S))
        if c == (3, 98, 37):
            hits.append(S)
out("exact (3,98,37) subsets:", hits[:10], len(hits))
out("all 13:", count(set(CB)), "| without sort:", count(set(CB) - {"sort"}))
# alternative class definitions: 'no valid result' = key value None; 'ran and wrong' = ran, key wrong
def klass2(r):
    if r["key"]["status"] == "pass":
        return "correct"
    return "novalid" if r["key"].get("value") is None else "wrong"
c2 = collections.Counter(klass2(r) for r in main8)
out("\nalt classes by key: ", dict(c2))
for name, S in (("no sort", set(CB) - {"sort"}), ("with sort", set(CB))):
    c = collections.Counter()
    for _, found, r in per:
        if found & S:
            c[klass2(r)] += 1
    out("  alt classes,", name, dict(c))
# any attempt (not only final) / first attempt
for which in ("first", "any"):
    c = collections.Counter()
    for r in main8:
        codes = [r["attempts"][0].get("code") or ""] if which == "first" else [a.get("code") or "" for a in r["attempts"]]
        hit = any(m.group(1) != "_" and m.group(2) in (set(CB) - {"sort"}) for code in codes for m in re.finditer(r"(.)\.(\w+)\s*\(", code))
        if hit:
            c[klass(r)] += 1
    out("  using %s attempt code, no-sort set:" % which, dict(c))
# including gemini/qwen?
c = collections.Counter(); tot = collections.Counter()
for r in rep:
    tot[klass(r)] += 1
    code = r["attempts"][-1].get("code") or ""
    if any(m.group(1) != "_" and m.group(2) in (set(CB) - {"sort"}) for m in re.finditer(r"(.)\.(\w+)\s*\(", code)):
        c[klass(r)] += 1
out("  all 10 cells, no-sort:", dict(c), "totals", dict(tot))
# response text instead of extracted code
c = collections.Counter()
for r in main8:
    txt = r["attempts"][-1].get("response") or ""
    if any(m.group(1) != "_" and m.group(2) in (set(CB) - {"sort"}) for m in re.finditer(r"(.)\.(\w+)\s*\(", txt)):
        c[klass(r)] += 1
out("  final response text, no-sort:", dict(c))
c = collections.Counter()
for r in main8:
    txt = r["attempts"][-1].get("response") or ""
    if any(m.group(1) != "_" and m.group(2) in set(CB) for m in re.finditer(r"(.)\.(\w+)\s*\(", txt)):
        c[klass(r)] += 1
out("  final response text, with sort:", dict(c))
# error messages of no-valid finals that have array callbacks
out("\nfinal error details among 'novalid' finals with callback (no-sort set), top:")
det = collections.Counter()
for k, found, r in per:
    if k == "novalid" and found & (set(CB) - {"sort"}):
        det[(r["grade"]["status"], (r["grade"].get("detail") or "")[:70])] += 1
for k, v in det.most_common(12):
    out("  ", v, k)

# feedback mentions truth/tv flags
out("\n== the 4 'feedback mentions truth/tv' flags ==")
for r in rep:
    for i, a in enumerate(r["attempts"]):
        if i == 0:
            continue
        t = T[r["problem"]]["answer"]
        body = a["input"].split("failed:")[1]
        if ("%.4f" % t) in a["input"] or "tv" in body[:50].lower():
            out(r["_rel"], "truth %.4f" % t, "| feedback:", repr(body[:200]))
