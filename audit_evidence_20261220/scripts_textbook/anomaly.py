"""Task 4: anomaly scan over every record + samples for manual review."""
import collections, json, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
recs = [r for r in load_all() if r["grade"]["status"] != "api_error"]
T = truth(); P = problems()
D = [r for r in recs if r["mode"] == "direct"]
R = [r for r in recs if r["mode"] == "repair"]
out("direct records:", len(D), "repair records:", len(R))

# ---- 1. direct: empty / None responses
emp = [r for r in D if not (r.get("response") or "").strip()]
out("\n[1] direct with empty/None response:", len(emp), dict(collections.Counter((r["_dir"], r["grade"]["status"], r.get("stop_reason")) for r in emp)))
bad = [r for r in emp if r["grade"]["status"] == "pass"]
out("    ... of which graded pass:", len(bad))

# ---- 2. FINAL ANSWER hit lines: clean vs messy
HIT = re.compile(r"FINAL ANSWER\s*[:：]\s*\**\s*([^\n*]+)", re.I)
CLEAN = re.compile(r"^\s*[\$\\\(\[\{`~≈=]*\s*(%s)\s*(%%|\\%%)?\s*[\)\]\}`\.\$]*\s*$" % NUM)
CLEANFRAC = re.compile(r"^\s*(%s)\s*/\s*(%s)\s*$" % (NUM, NUM))
messy = []; nhits = collections.Counter(); multi_diff = []
for r in D:
    txt = r.get("response") or ""
    hits = HIT.findall(txt)
    nhits[min(len(hits), 3)] += 1
    if not hits:
        continue
    last = hits[-1]
    if not (CLEAN.match(last) or CLEANFRAC.match(last)):
        messy.append((r, last))
    if len(hits) > 1:
        vals = [proj_extract("FINAL ANSWER: " + h) for h in hits]
        if len(set(v for v in vals)) > 1:
            multi_diff.append((r, hits))
out("\n[2] number of 'FINAL ANSWER:' hits per direct response (3 = 3+):", dict(nhits))
out("    last hit line not a clean number/percent/fraction:", len(messy), dict(collections.Counter(r["grade"]["status"] for r, _ in messy)))
for r, last in messy:
    t = T[r["problem"]]["answer"]
    out("    %-55s %-12s saved=%s truth=%.6g | hit=%r" % (r["_rel"].split("e1/")[1], r["grade"]["status"], r["grade"].get("value"), t, last[:140]))
out("    responses with several FINAL ANSWER lines giving different values:", len(multi_diff))
for r, hits in multi_diff:
    out("    %-55s %s saved=%s truth=%.6g hits=%r" % (r["_rel"].split("e1/")[1], r["grade"]["status"], r["grade"].get("value"), T[r["problem"]]["answer"], [h[:40] for h in hits]))

# ---- 3. no number extracted although the reply ended normally
nn = [r for r in D if r["grade"].get("value") is None and r.get("stop_reason") not in CUT_OFF and r["grade"]["status"] != "api_timeout"]
out("\n[3] direct: no number, reply not cut off, not timeout:", len(nn), dict(collections.Counter(r["_dir"] for r in nn)))
LIB = re.compile(r"(final answer|answer is|answer:|≈|approximately|\\boxed)", re.I)
for r in nn:
    txt = r.get("response") or ""
    tail = txt[-260:].replace("\n", " ⏎ ")
    out("    %-45s stop=%s len=%d truth=%.5g tier=%s | tail: %s" % (r["_rel"].split("e1/")[1], r.get("stop_reason"), len(txt), T[r["problem"]]["answer"], P[r["problem"]]["tier"], tail))

# ---- 4. borderline direct grades
out("\n[4] borderline direct answers (abs_error within [0.5*tol, 2*tol])")
bl = []
for r in D:
    v = r["grade"].get("value")
    if v is None:
        continue
    t = T[r["problem"]]["answer"]; e = abs(v - t); tl = tol(t)
    if 0.5 * tl <= e <= 2 * tl:
        bl.append((r, v, t, e, tl))
out("    count:", len(bl), dict(collections.Counter(r["grade"]["status"] for r, *_ in bl)))
for r, v, t, e, tl in sorted(bl, key=lambda x: x[3] / x[4]):
    out("    %-45s %-12s value=%.6g truth=%.6g err=%.3g tol=%.3g ratio=%.2f" % (r["_rel"].split("e1/")[1], r["grade"]["status"], v, t, e, tl, e / tl))
# abs_error consistency
badabs = [r for r in D if r["grade"].get("value") is not None and abs(abs(r["grade"]["value"] - T[r["problem"]]["answer"]) - r["grade"]["abs_error"]) > 1e-6]
out("    direct records whose saved abs_error != |value - truth(current truth.json)| (>1e-6):", len(badabs))
badabs = [r for r in R for a in r["attempts"] if a.get("key") and a["key"].get("value") is not None and abs(abs(a["key"]["value"] - T[r["problem"]]["answer"]) - a["key"]["abs_error"]) > 1e-6]
out("    repair attempts whose saved key abs_error != |value - truth| (>1e-6):", len(badabs))
# near-miss wrong answers that look like rounding (direct wrong with relative error < 5%)
nm = [(r, r["grade"]["value"], T[r["problem"]]["answer"]) for r in D if r["grade"]["status"] == "wrong_answer" and abs(r["grade"]["value"] - T[r["problem"]]["answer"]) <= 0.05 * abs(T[r["problem"]]["answer"])]
out("    direct wrong answers within 5%% relative error: %d of %d wrong" % (len(nm), sum(r["grade"]["status"] == "wrong_answer" for r in D)))
# scale errors: percent given without % sign (value ~ 100*truth) or value>1 for a probability
sc = [(r, r["grade"]["value"], T[r["problem"]]["answer"]) for r in D if r["grade"]["status"] == "wrong_answer" and T[r["problem"]]["answer"] <= 1
      and abs(r["grade"]["value"] / 100.0 - T[r["problem"]]["answer"]) <= tol(T[r["problem"]]["answer"])]
out("    direct wrong answers that would be right if divided by 100 (percent without sign):", len(sc), [(r["_rel"].split("e1/")[1], v, t) for r, v, t in sc])

# ---- 5. WebPPL: key pass but distribution not pass; dist pass but key not
out("\n[5] WebPPL finals: key pass but whole distribution not pass (all 10 cells)")
for r in R:
    if r["key"]["status"] == "pass" and r["grade"]["status"] != "pass":
        out("    %-45s grade=%s tv=%s key=%.6g truth=%.6g | top=%s" % (r["_rel"].split("e1/")[1], r["grade"]["status"], r["grade"].get("tv"), r["key"]["value"], T[r["problem"]]["answer"],
            json.dumps((r["grade"].get("candidate_top") or [])[:2], ensure_ascii=False)[:150]))
out("    dist pass but key not pass:")
for r in R:
    if r["key"]["status"] != "pass" and r["grade"]["status"] == "pass":
        out("    %-45s grade=%s seconds=%s key=%s" % (r["_rel"].split("e1/")[1], r["grade"]["status"], r["grade"].get("seconds"), r["key"]))
# tv consistency: pass => tv<1e-3
out("    finals with status pass and tv>=1e-3:", sum(1 for r in R if r["grade"]["status"] == "pass" and r["grade"]["tv"] >= 1e-3),
    "| wrong_distribution with tv<1e-3:", sum(1 for r in R if r["grade"]["status"] == "wrong_distribution" and r["grade"]["tv"] < 1e-3))
out("    near-threshold TV (1e-4..1e-2) among finals:", [(r["_rel"].split("e1/")[1], r["grade"]["status"], r["grade"]["tv"]) for r in R if r["grade"].get("tv") is not None and 1e-4 <= r["grade"]["tv"] <= 1e-2])
# WebPPL borderline key
bk = [(r["_rel"].split("e1/")[1], r["key"]["status"], r["key"]["value"], T[r["problem"]]["answer"]) for r in R if r["key"].get("value") is not None
      and 0.25 * tol(T[r["problem"]]["answer"]) <= abs(r["key"]["value"] - T[r["problem"]]["answer"]) <= 2 * tol(T[r["problem"]]["answer"])]
out("    WebPPL final key values with error in [0.25*tol, 2*tol]:", len(bk))
for b in bk:
    out("      ", b)
# code extraction: responses with several code blocks, or code not equal to a fenced block
multi = 0; nofence = 0
FENCE = re.compile(r"```[ \t]*([A-Za-z0-9_+-]*)[ \t]*\n(.*?)```", re.S)
for r in R:
    for a in r["attempts"]:
        bl_ = FENCE.findall(a.get("response") or "")
        multi += len(bl_) > 1
        nofence += (len(bl_) == 0 and bool(a.get("code")))
out("    attempts whose response has >1 fenced block:", multi, "| code extracted without any closed fence:", nofence)
# truncated WebPPL replies
out("    repair attempts cut off at output limit:", [(r["_rel"].split("e1/")[1], i, a["grade"]["status"]) for r in R for i, a in enumerate(r["attempts"]) if a.get("stop_reason") in CUT_OFF])

# ---- 6. random sample for manual review
rng = random.Random(20261220)
main_d = [r for r in D if fam_think(r["_dir"])[0] in MAIN4]
pas = sorted([r for r in main_d if r["grade"]["status"] == "pass"], key=lambda r: r["_rel"])
wr = sorted([r for r in main_d if r["grade"]["status"] == "wrong_answer"], key=lambda r: r["_rel"])
na = sorted([r for r in main_d if r["grade"]["status"] == "no_answer"], key=lambda r: r["_rel"])
samp = rng.sample(pas, 12) + rng.sample(wr, 10) + rng.sample(na, 6)
out("\n[6] manual-review sample, direct (seed 20261220; 12 pass + 10 wrong_answer + 6 no_answer from the 8 main cells)")
for r in samp:
    txt = r.get("response") or ""
    out("  --- %s | status=%s saved_value=%s truth=%.6g tol=%.3g stop=%s out_tok=%s" % (r["_rel"].split("e1/")[1], r["grade"]["status"], r["grade"].get("value"), T[r["problem"]]["answer"], tol(T[r["problem"]]["answer"]), r.get("stop_reason"), usage_tokens(r.get("usage"))[1]))
    out("      Q:", P[r["problem"]]["question"][:160])
    out("      tail:", repr(txt[-300:]))
main_r = sorted([r for r in R if fam_think(r["_dir"])[0] in MAIN4], key=lambda r: r["_rel"])
rp = rng.sample([r for r in main_r if r["key"]["status"] == "pass"], 6) + rng.sample([r for r in main_r if r["key"]["status"] == "wrong_answer"], 6) + rng.sample([r for r in main_r if r["key"]["status"] == "no_answer"], 4)
out("\n[6b] manual-review sample, WebPPL (6 key pass + 6 wrong_answer + 4 no_answer)")
for r in rp:
    out("  --- %s | attempts=%s | final grade=%s tv=%s detail=%s | key=%s truth=%.6g" % (r["_rel"].split("e1/")[1], [a["grade"]["status"] for a in r["attempts"]], r["grade"]["status"], r["grade"].get("tv"), (r["grade"].get("detail") or "")[:90], r["key"], T[r["problem"]]["answer"]))
    out("      return_spec:", P[r["problem"]]["return_spec"][:200])
    out("      query:", P[r["problem"]]["query"])
    out("      top:", json.dumps((r["grade"].get("candidate_top") or [])[:3], ensure_ascii=False)[:260])
    out("      truth top:", json.dumps(sorted(T[r["problem"]]["dist"].items(), key=lambda kv: -kv[1])[:3], ensure_ascii=False)[:260])
    code = r["attempts"][-1].get("code") or ""
    out("      code tail:", repr(code[-260:]))
