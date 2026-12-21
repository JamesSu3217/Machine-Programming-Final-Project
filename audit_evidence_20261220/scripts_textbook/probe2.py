"""JS array-callback statistics, regrade details, thinking-token checks, feedback-loop invariants."""
import collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
recs = [r for r in load_all() if r["grade"]["status"] != "api_error"]
T = truth(); P = problems()
rep = [r for r in recs if r["mode"] == "repair"]
main8 = [r for r in rep if fam_think(r["_dir"])[0] in MAIN4]
out("main-8 repair records:", len(main8))

# ---------------- final-program classes as in results.tex: correct distribution / no valid result / run and wrong
def klass(r):
    s = r["grade"]["status"]
    if s == "pass":
        return "correct_dist"
    if s == "wrong_distribution":
        return "ran_wrong_dist"
    return "no_valid"          # TRY_AGAIN statuses + format_mismatch
cl = collections.Counter(klass(r) for r in main8)
out("classes:", dict(cl), "| final statuses:", dict(collections.Counter(r["grade"]["status"] for r in main8)))

def strip_comments(code):
    code = re.sub(r"/\*.*?\*/", " ", code or "", flags=re.S)
    code = re.sub(r"//[^\n]*", " ", code)
    return code

PATS = {
    "A: .map/.filter/.reduce/.forEach/.some/.every/.find/.findIndex/.sort/.flatMap/.reduceRight (":
        r"\.(map|filter|reduce|forEach|some|every|find|findIndex|sort|flatMap|reduceRight)\s*\(",
    "B: A without sort": r"\.(map|filter|reduce|forEach|some|every|find|findIndex|flatMap|reduceRight)\s*\(",
    "C: .map/.filter/.reduce/.forEach (": r"\.(map|filter|reduce|forEach)\s*\(",
    "D: C + some/every/find": r"\.(map|filter|reduce|forEach|some|every|find)\s*\(",
    "E: method followed by function literal": r"\.(map|filter|reduce|forEach|some|every|find|findIndex|sort|flatMap|reduceRight)\s*\(\s*function",
}
for name, pat in PATS.items():
    rx = re.compile(pat)
    for strip in (False, True):
        c = collections.Counter()
        for r in main8:
            code = r["attempts"][-1].get("code") or ""
            if strip:
                code = strip_comments(code)
            # exclude lodash-style '_.map(' which WebPPL supports
            hits = [m for m in rx.finditer(code) if not code[max(0, m.start() - 1):m.start()] == "_"]
            if hits:
                c[klass(r)] += 1
        out("%-95s strip_comments=%s -> correct %d/%d | no valid %d/%d | ran wrong %d/%d" % (
            name, strip, c["correct_dist"], cl["correct_dist"], c["no_valid"], cl["no_valid"], c["ran_wrong_dist"], cl["ran_wrong_dist"]))

# which correct-dist finals contain an array callback (pattern A)
rx = re.compile(PATS["A: .map/.filter/.reduce/.forEach/.some/.every/.find/.findIndex/.sort/.flatMap/.reduceRight ("])
out("\ncorrect-distribution final programs matching pattern A:")
for r in main8:
    code = r["attempts"][-1].get("code") or ""
    hits = [m for m in rx.finditer(code) if code[max(0, m.start() - 1):m.start()] != "_"]
    if hits and klass(r) == "correct_dist":
        m = hits[0]
        out("  ", r["_rel"], "|", repr(code[max(0, m.start() - 60):m.end() + 60]))

# code presence in records (results.tex says dice program sources are not in released records; textbook ones are)
out("\nrepair attempts with code==None or empty:", sum(1 for r in rep for a in r["attempts"] if not a.get("code")),
    "of", sum(len(r["attempts"]) for r in rep), "| statuses of those:", dict(collections.Counter(a["grade"]["status"] for r in rep for a in r["attempts"] if not a.get("code"))))

# ---------------- feedback-loop invariants
out("\n== feedback-loop invariants (all repair records incl. gemini/qwen) ==")
viol = collections.Counter()
for r in rep:
    at = r["attempts"]
    for i, a in enumerate(at):
        s = a["grade"]["status"]
        last = i == len(at) - 1
        if not last and s not in TRY_AGAIN:
            viol["non-final attempt has a ran status (%s)" % s] += 1
        if last and s in TRY_AGAIN and len(at) < 3:
            viol["stopped early on a failing program"] += 1
        if i > 0:
            exp_prefix = "I ran your program with WebPPL 0.9.15 (exact enumeration on `model`) and it failed:\n\n"
            if not a["input"].startswith(exp_prefix):
                viol["feedback input does not start with template"] += 1
            prev = at[i - 1]["grade"]
            det = prev.get("detail") or prev["status"]
            if prev["status"] == "timeout":
                det = "The program did not finish within the time limit (it may enumerate too many possibilities)."
            if prev["status"] == "no_code":
                det = "I could not find a code block with your program in the reply."
            if det not in a["input"]:
                viol["feedback input lacks previous error text"] += 1
            # does feedback leak the truth?
            t = T[r["problem"]]["answer"]
            if ("%.4f" % t) in a["input"] or "tv" in a["input"].lower().split("failed:")[1][:50]:
                viol["feedback mentions truth/tv"] += 1
        if s not in TRY_AGAIN and a.get("key") is None:
            viol["ran attempt without key"] += 1
        if s in TRY_AGAIN and a.get("key") is not None:
            viol["failed attempt with key"] += 1
    if len(at) > 3:
        viol["more than 3 attempts"] += 1
out(dict(viol) or "no violations")
out("attempt statuses, all attempts:", dict(collections.Counter(a["grade"]["status"] for r in rep for a in r["attempts"])))
out("WebPPL exec seconds: max over attempts that ran:", max(a["grade"].get("seconds") or 0 for r in rep for a in r["attempts"] if a["grade"]["status"] not in TRY_AGAIN),
    "| timeouts recorded seconds:", dict(collections.Counter(a["grade"].get("seconds") for r in rep for a in r["attempts"] if a["grade"]["status"] == "timeout")))

# ---------------- regrade_1205 details
out("\n== regrade_1205 ==")
FIXED = "S05 S20 S20-2 S28-2 S34-2 S36 S36-2 S45-2 S57 S57-2 S68 S71 S71-2 S73 S73-2 S75-2".split()
rg = [r for r in rep if "regraded_1205" in r]
out("records with regraded_1205:", len(rg), "| problems outside FIXED:", sorted(set(r["problem"] for r in rg) - set(FIXED)))
fx = [r for r in rep if r["problem"] in FIXED]
out("records of the 16 problems:", len(fx), "| not regraded:", len(fx) - len(rg), "| final status of not-regraded:",
    dict(collections.Counter(r["grade"]["status"] for r in fx if "regraded_1205" not in r)))
tr = collections.Counter(); top_diff = 0
for r in rg:
    o = r["regraded_1205"]
    tr[(o["grade"]["status"], r["grade"]["status"], (o["key"] or {}).get("status"), r["key"]["status"])] += 1
    if o["grade"].get("candidate_top") != r["grade"].get("candidate_top"):
        top_diff += 1
out("transitions (old grade, new grade, old key, new key):")
for k, v in sorted(tr.items(), key=lambda kv: -kv[1]):
    out("   %4d  %s" % (v, k))
out("regraded records whose candidate_top changed:", top_diff)
byprob = collections.defaultdict(lambda: [0, 0, 0])
for r in rg:
    if fam_think(r["_dir"])[0] in MAIN4:
        o = r["regraded_1205"]
        b = byprob[r["problem"]]
        b[0] += 1; b[1] += (o["key"] or {}).get("status") == "pass"; b[2] += r["key"]["status"] == "pass"
out("per problem (main 8 cells): regraded n, key pass before, key pass after")
for i in FIXED:
    out("   %-6s %s  tier %s" % (i, byprob[i], P[i]["tier"]))
# old key values for flipped records
ov = collections.Counter()
for r in rg:
    o = r["regraded_1205"]
    if (o["key"] or {}).get("status") != "pass" and r["key"]["status"] == "pass":
        ov[str((o["key"] or {}).get("value"))[:8]] += 1
out("old key values of records that flipped to pass:", dict(ov.most_common(8)))
# other problems: wrong finals that look like naming problems (ran, key value 0 or None, all candidate keys disjoint from truth)
out("\n== final programs that ran, key not pass: by status and key value pattern (all 10 full cells) ==")
c = collections.Counter(); susp = []
for r in rep:
    s = r["grade"]["status"]
    if s in TRY_AGAIN or r["key"]["status"] == "pass":
        continue
    v = r["key"].get("value")
    pat = "None" if v is None else ("0" if v == 0 else ("1" if v == 1 else "other"))
    c[(s, pat)] += 1
    if s == "format_mismatch" or (pat in ("None", "0") and (r["grade"].get("tv") or 0) >= 0.999):
        susp.append(r)
out(dict(c))
out("suspect (format_mismatch, or tv>=0.999 with key 0/None):", len(susp))
for r in susp:
    out("  ", r["_rel"], r["grade"]["status"], "tv", r["grade"].get("tv"), "key", r["key"].get("value"), "truth", round(T[r["problem"]]["answer"], 5),
        "| cand:", json.dumps((r["grade"].get("candidate_top") or [])[:2], ensure_ascii=False)[:160], "| truth keys:", list(T[r["problem"]]["dist"])[:2])

# ---------------- thinking tokens by cell
out("\n== reasoning/thinking tokens by cell (direct records) ==")
for d in sorted(set(r["_dir"] for r in recs)):
    rs = [r for r in recs if r["_dir"] == d and r["mode"] == "direct" and r.get("usage")]
    def think(u):
        if "input_tokens" in u:
            return (u.get("output_tokens_details") or {}).get("thinking_tokens")
        rt = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
        if rt is None:
            p, cc = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
            hid = max(u.get("total_tokens", p + cc) - p - cc, 0)
            return hid if hid else None
        return rt
    ts = [think(r["usage"]) for r in rs]
    known = [t for t in ts if t is not None]
    out("%-15s n=%d thinking reported in %d; nonzero in %d; mean thinking=%.0f; mean billed output=%.0f; usage key variants=%d" % (
        d, len(rs), len(known), sum(1 for t in known if t), (sum(known) / len(known)) if known else 0,
        sum(usage_tokens(r["usage"])[1] for r in rs) / max(1, len(rs)),
        len(set(tuple(sorted(r["usage"].keys())) for r in rs))))
out("\n== same for repair (all attempts) ==")
for d in sorted(set(r["_dir"] for r in rep)):
    us = [a["usage"] for r in rep if r["_dir"] == d for a in r["attempts"] if a.get("usage")]
    def think(u):
        if "input_tokens" in u:
            return (u.get("output_tokens_details") or {}).get("thinking_tokens")
        rt = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
        if rt is None:
            p, cc = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
            hid = max(u.get("total_tokens", p + cc) - p - cc, 0)
            return hid if hid else None
        return rt
    ts = [think(u) for u in us]
    known = [t for t in ts if t is not None]
    out("%-15s calls=%d thinking reported in %d; nonzero in %d; mean thinking=%.0f; attempts without usage=%d" % (
        d, len(us), len(known), sum(1 for t in known if t), (sum(known) / len(known)) if known else 0,
        sum(1 for r in rep if r["_dir"] == d for a in r["attempts"] if not a.get("usage"))))

# ---------------- "Runs" column candidates
out("\n== 'Runs' column candidates ==")
for d in sorted(set(r["_dir"] for r in rep)):
    rs = [r for r in rep if r["_dir"] == d]
    a = sum(r["attempts"][0]["grade"]["status"] not in TRY_AGAIN for r in rs)
    b = sum(r["attempts"][0]["grade"]["status"] not in TRY_AGAIN and r["attempts"][0]["grade"]["status"] != "format_mismatch" for r in rs)
    c2 = sum(r["attempts"][0]["grade"]["status"] not in TRY_AGAIN and (r["attempts"][0].get("key") or {}).get("value") is not None for r in rs)
    out("%-15s first ran %d (%.1f) | ran & not format_mismatch %d (%.1f) | ran & key value not None %d (%.1f) | first-attempt format_mismatch %d, final format_mismatch %d" % (
        d, a, 100 * a / 362, b, 100 * b / 362, c2, 100 * c2 / 362,
        sum(r["attempts"][0]["grade"]["status"] == "format_mismatch" for r in rs), sum(r["grade"]["status"] == "format_mismatch" for r in rs)))
