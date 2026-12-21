"""Timeline, drop-16 robustness, six-model pooling, E1_REPORT 7.2 breakdown, misc checks."""
import collections, json, os, re, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np
recs = load_all()
trials = json.load(open(os.path.join(HERE, "_trials.json"), encoding="utf-8"))
T = truth(); P = problems()

out("== [1] call start times per cell, by hour (local -05:00), counting every call incl. retries/timeouts ==")
for mode in ("direct", "repair"):
    for d in sorted(set(r["_dir"] for r in recs if r["mode"] == mode)):
        h = collections.Counter(); first = collections.Counter()
        for r in recs:
            if r["mode"] != mode or r["_dir"] != d:
                continue
            ts = []
            if mode == "direct":
                ts += [t["called_at"] for t in r.get("timeouts") or []]
                if r.get("called_at"):
                    ts.append(r["called_at"])
            else:
                ts += [a["called_at"] for a in r["attempts"] if a.get("called_at")]
            for t in ts:
                h[t[5:13]] += 1
            if ts:
                first[min(ts)[5:13]] += 1
        out("%-7s %-15s records by hour of first call: %s" % (mode, d, dict(sorted(first.items()))))
out("dates seen:", sorted(set((r.get("called_at") or "")[:10] for r in recs if r["mode"] == "direct") | set(a["called_at"][:10] for r in recs if r["mode"] == "repair" for a in r["attempts"])))
# within a repair record, attempts in time order?
bad = sum(1 for r in recs if r["mode"] == "repair" and [a["called_at"] for a in r["attempts"]] != sorted(a["called_at"] for a in r["attempts"]))
out("repair records whose attempts are not in time order:", bad)
# gap between attempts > 1h (suggests a resumed item) -- cannot happen by code unless a long wait
gaps = []
for r in recs:
    if r["mode"] == "repair" and len(r["attempts"]) > 1:
        ts = [a["called_at"] for a in r["attempts"]]
        if ts[-1][:13] != ts[0][:13] and (int(ts[-1][11:13]) - int(ts[0][11:13])) >= 2:
            gaps.append((r["_rel"].split("e1/")[1], ts))
out("repair records whose first and last attempt are >=2 clock hours apart:", len(gaps), gaps[:5])

out("\n== [2] robustness: drop the 16 corrected problems from both methods ==")
FIXED = set("S05 S20 S20-2 S28-2 S34-2 S36 S36-2 S45-2 S57 S57-2 S68 S71 S71-2 S73 S73-2 S75-2".split())
def boot(rs, a="webppl_final_correct", b="direct_correct", sd=11):
    seeds = sorted(set(r["seed"] for r in rs)); idx = {s: i for i, s in enumerate(seeds)}
    n = np.zeros(len(seeds)); d = np.zeros(len(seeds))
    for r in rs:
        n[idx[r["seed"]]] += 1; d[idx[r["seed"]]] += r[a] - r[b]
    rng = np.random.default_rng(sd); dr = rng.integers(0, len(n), size=(10000, len(n)))
    st = 100 * d[dr].sum(1) / n[dr].sum(1)
    return 100 * d.sum() / n.sum(), np.percentile(st, 2.5), np.percentile(st, 97.5)
for f in FAMS:
    for th in ("off", "on"):
        rs = [r for r in trials if r["model"] == f and r["thinking"] == th and "webppl_final_correct" in r]
        if not rs:
            continue
        keep = [r for r in rs if r["problem_id"] not in FIXED]
        b = boot(keep); b4 = boot([r for r in keep if r["tier"] == "T4"])
        out("%s-%s n kept=%d | direct %.1f webppl %.1f | delta %+.1f [%.1f, %.1f] | T4 delta %+.1f [%.1f, %.1f]" % (
            f, th, len(keep), 100 * np.mean([r["direct_correct"] for r in keep]), 100 * np.mean([r["webppl_final_correct"] for r in keep]),
            b[0], b[1], b[2], b4[0], b4[1], b4[2]))

out("\n== [3] thinking-off pooling: 4 main vs 5 (with Qwen) vs 6 (with Gemini-low) ==")
for name, fams in (("4 main", MAIN4), ("4 main + qwen", MAIN4 + ["qwen"]), ("all 6", FAMS)):
    rs = [r for r in trials if r["model"] in fams and r["thinking"] == "off" and "webppl_final_correct" in r]
    out("%-14s n=%d direct=%d (%.1f%%) first=%d (%.1f%%) final=%d (%.1f%%)" % (name, len(rs), sum(r["direct_correct"] for r in rs), 100 * np.mean([r["direct_correct"] for r in rs]),
        sum(r["webppl_first_correct"] for r in rs), 100 * np.mean([r["webppl_first_correct"] for r in rs]),
        sum(r["webppl_final_correct"] for r in rs), 100 * np.mean([r["webppl_final_correct"] for r in rs])))

out("\n== [4] WebPPL outcome breakdown per cell (E1_REPORT 7.2 columns) ==")
out("cell | fed back | recovered (key pass) | recovered (dist pass) | never ran | ran, wrong_distribution & key wrong | format_mismatch & key wrong | other wrong | attempts/item")
for f in FAMS:
    for th in ("off", "on"):
        rs = [r for r in trials if r["model"] == f and r["thinking"] == th and "webppl_final_correct" in r]
        if not rs:
            continue
        fed = [r for r in rs if r["fed_back"]]
        wrong = [r for r in rs if not r["webppl_final_correct"]]
        nr = sum(r["webppl_state"] == "never_ran" for r in wrong)
        wd = sum(r["webppl_final_status"] == "wrong_distribution" for r in wrong)
        fm = sum(r["webppl_final_status"] == "format_mismatch" for r in wrong)
        out("%s-%s | %d | %d | %d | %d | %d | %d | %d | %.2f" % (f, th, len(fed), sum(r["webppl_final_correct"] for r in fed),
            sum(r["webppl_final_status"] == "pass" for r in fed), nr, wd, fm, len(wrong) - nr - wd - fm, np.mean([r["n_attempts"] for r in rs])))

out("\n== [5] thinking on minus off (same problems), point estimates ==")
for f in MAIN4:
    a = {th: [r for r in trials if r["model"] == f and r["thinking"] == th] for th in ("off", "on")}
    for k in ("direct_correct", "webppl_final_correct"):
        out("%s %s: off %.1f -> on %.1f (%+.1f) | T4 %+.1f" % (f, k, 100 * np.mean([r[k] for r in a["off"]]), 100 * np.mean([r[k] for r in a["on"]]),
            100 * (np.mean([r[k] for r in a["on"]]) - np.mean([r[k] for r in a["off"]])),
            100 * (np.mean([r[k] for r in a["on"] if r["tier"] == "T4"]) - np.mean([r[k] for r in a["off"] if r["tier"] == "T4"]))))

out("\n== [6] misc ==")
AD = os.path.join(TB, "build_problems", "answers")
tv = [(load_json(os.path.join(AD, f)).get("tv_webppl_python"), f) for f in sorted(os.listdir(AD))]
out("answers/*.json tv_webppl_python: n=%d, None=%d, max=%s" % (len(tv), sum(1 for t, _ in tv if t is None), max((t, f) for t, f in tv if t is not None)))
st = collections.Counter(load_json(os.path.join(AD, f)).get("status") for f in os.listdir(AD))
out("answers status:", dict(st))
main = [p for p in P.values() if p.get("variant", "main") == "main"]
qin = sum(1 for p in main if p["question"].strip() in p["description"])
out("main problems whose 'question' string appears verbatim in 'description':", qin, "of", len(main))
notin = [p["id"] for p in main if p["question"].strip() not in p["description"]]
out("   not verbatim:", notin[:40])
for i in notin[:6]:
    out("   ", i, "| Q:", P[i]["question"][:150], "| desc tail:", P[i]["description"][-230:].replace("\n", " "))
tot = collections.defaultdict(float)
for r in trials:
    if r["model"] in MAIN4:
        tot[r["model"]] += r["direct_cost"] + r.get("webppl_cost", 0)
out("list-price cost of the 8 main cells by family:", {k: round(v, 2) for k, v in tot.items()}, "total $%.2f" % sum(tot.values()))
# cut-off WebPPL attempts and what happened next
out("WebPPL attempts cut off at the output limit, and the record's final key status:")
for r in recs:
    if r["mode"] == "repair":
        for i, a in enumerate(r["attempts"]):
            if a.get("stop_reason") in CUT_OFF:
                out("   ", r["_rel"].split("e1/")[1], "attempt", i + 1, "of", len(r["attempts"]), a["grade"]["status"], "-> final key", r["key"]["status"])
# qwen direct records that needed a second call after a timeout
q = [r for r in recs if r["mode"] == "direct" and r["_dir"] not in ("qwen-think",) and r.get("timeouts")]
out("direct records (complete cells) with a timed-out first call and a later reply:", len(q), dict(collections.Counter((r["_dir"], r["grade"]["status"]) for r in q)))
# sample-count per problem tier
c = collections.Counter()
for r in trials:
    if r["model"] == "claude" and r["thinking"] == "off":
        c[(r["tier"], r["sample"])] += 1
out("claude-off trials by (tier, sample):", dict(sorted(c.items())))
# identical-response check: any two direct records in one cell with identical response text (cache/duplication)?
dup = 0; dupex = []
by = collections.defaultdict(list)
for r in recs:
    if r["mode"] == "direct" and (r.get("response") or "").strip() and len(r["response"]) > 200:
        by[(r["_dir"], r["response"])].append(r["_file"])
for k, v in by.items():
    if len(v) > 1:
        dup += 1; dupex.append((k[0], v))
out("direct: identical long responses within a cell (possible duplication):", dup, dupex[:5])
by = collections.defaultdict(list)
for r in recs:
    if r["mode"] == "repair":
        a = r["attempts"][0]
        if a.get("response") and len(a["response"]) > 200:
            by[(r["_dir"], r["problem"], a["response"])].append(r["_file"])
dups = [(k[0], v) for k, v in by.items() if len(v) > 1]
out("repair: identical first responses for the same problem within a cell (different samples):", len(dups), collections.Counter(d for d, _ in dups).most_common())
# identical usage+latency duplicates across samples (would indicate copied records)
by = collections.defaultdict(list)
for r in recs:
    if r["mode"] == "direct" and r.get("usage"):
        by[(r["_dir"], r["problem"], json.dumps(r["usage"], sort_keys=True), r.get("latency_s"))].append(r["_file"])
out("direct: same problem, identical usage AND latency across samples:", sum(1 for v in by.values() if len(v) > 1))
