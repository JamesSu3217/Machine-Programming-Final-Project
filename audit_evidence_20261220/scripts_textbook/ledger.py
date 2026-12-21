"""Task 1: run ledger for every (mode, model dir) under results/e1."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

recs = load_all()
P = problems()
main = {i: p for i, p in P.items() if p.get("variant", "main") == "main"}
planned = {(i, k) for i, p in main.items() for k in range(3 if p["tier"] in ("T3", "T4") else 1)}
out("records:", len(recs), "planned (problem,sample) per cell:", len(planned), "main problems:", len(main))

cells = collections.defaultdict(list)
for r in recs:
    cells[(r["mode"], r["_dir"])].append(r)

keysets = collections.Counter()
for r in recs:
    keysets[(r["mode"], tuple(sorted(k for k in r if not k.startswith("_"))))] += 1
out("\n== top-level key sets ==")
for k, v in sorted(keysets.items(), key=lambda kv: -kv[1]):
    out(v, k)
akeys = collections.Counter()
for r in recs:
    for a in r.get("attempts") or []:
        akeys[tuple(sorted(a))] += 1
out("attempt key sets:", dict(akeys))

out("\n== per cell ==")
for (mode, d), rs in sorted(cells.items()):
    got = collections.Counter((r["problem"], r["sample"]) for r in rs)
    dup = [k for k, v in got.items() if v > 1]
    miss = sorted(planned - set(got))
    extra = sorted(set(got) - planned)
    fname_bad = [r["_file"] for r in rs if r["_file"] != "%s__%d.json" % (r["problem"], r["sample"])]
    dir_bad = [r["_file"] for r in rs if r["model"] != d or r["mode"] != mode]
    probs = set(r["problem"] for r in rs)
    times = []
    for r in rs:
        if mode == "direct":
            if r.get("called_at"):
                times.append(r["called_at"])
            times += [t["called_at"] for t in r.get("timeouts") or []]
        else:
            times += [a["called_at"] for a in r["attempts"] if a.get("called_at")]
    st = collections.Counter(r["grade"]["status"] for r in rs)
    stop = collections.Counter()
    for r in rs:
        if mode == "direct":
            stop[r.get("stop_reason")] += 1
        else:
            for a in r["attempts"]:
                stop[a.get("stop_reason")] += 1
    out("\n[%s / %s] files=%d problems=%d dup=%d missing=%d extra=%d fname_mismatch=%d dir_mismatch=%d" % (
        mode, d, len(rs), len(probs), len(dup), len(miss), len(extra), len(fname_bad), len(dir_bad)))
    out("  model_id:", dict(collections.Counter(r.get("model_id") for r in rs)),
        "problem_set:", dict(collections.Counter(r.get("problem_set") for r in rs)),
        "temperature:", dict(collections.Counter(str(r.get("temperature")) for r in rs)))
    if mode == "repair":
        out("  max_retries:", dict(collections.Counter(r.get("max_retries") for r in rs)),
            "n_attempts:", dict(sorted(collections.Counter(r.get("n_attempts") for r in rs).items())),
            "n_attempts==len(attempts):", all(r.get("n_attempts") == len(r["attempts"]) for r in rs),
            "seeded:", sum(bool(a.get("seeded_from")) for r in rs for a in r["attempts"]),
            "regraded_1205:", sum("regraded_1205" in r for r in rs))
        out("  key status:", dict(collections.Counter((r.get("key") or {}).get("status") for r in rs)))
    else:
        out("  n_calls:", dict(collections.Counter(r.get("n_calls") for r in rs)),
            "records with timeouts:", sum(bool(r.get("timeouts")) for r in rs),
            "timeouts total:", sum(len(r.get("timeouts") or []) for r in rs))
    out("  grade.status:", dict(st))
    out("  stop_reason (per call):", dict(stop))
    out("  called_at range:", min(times) if times else None, "->", max(times) if times else None)
    if miss:
        mp = sorted(set(i for i, _ in miss))
        out("  missing problems: %d ids, first %s last %s; done problems last: %s" % (len(mp), mp[:3], mp[-3:], sorted(probs)[-3:]))
        # partially done problems
        part = [i for i in probs if any((i, k) in planned and (i, k) not in got for k in range(3))]
        out("  partially done problems:", part)
    lv = collections.Counter(r["level"] for r in rs)
    out("  level counts:", dict(sorted(lv.items())))
    # level/category vs problem set
    bad_meta = [r["_file"] for r in rs if r["problem"] in P and (r["level"] != P[r["problem"]]["level"] or r.get("category") != P[r["problem"]]["category"])]
    out("  level/category mismatch vs problems.json:", len(bad_meta))

# max tokens observed
out("\n== max billed output tokens per call, by dir ==")
mx = collections.defaultdict(int)
for r in recs:
    calls = [r] if r["mode"] == "direct" else r["attempts"]
    for c in calls:
        o = usage_tokens(c.get("usage"))[1]
        mx[(r["mode"], r["_dir"])] = max(mx[(r["mode"], r["_dir"])], o)
for k, v in sorted(mx.items()):
    out(k, v)

# cut-off calls: output tokens distribution
out("\n== calls with stop_reason in length/max_tokens: output tokens min/max by dir ==")
co = collections.defaultdict(list)
for r in recs:
    calls = [r] if r["mode"] == "direct" else r["attempts"]
    for c in calls:
        if c.get("stop_reason") in CUT_OFF:
            co[(r["mode"], r["_dir"])].append(usage_tokens(c.get("usage"))[1])
for k, v in sorted(co.items()):
    out(k, len(v), min(v), max(v))

# prompt identity checks
out("\n== prompt checks ==")
DT = ("Answer the following probability question. You may reason step by step, but do not write or run any code.\n\n"
      "Problem:\n{description}\n\nQuestion: {question}\n\nGive the answer as a decimal number with at least 4 significant digits.\n"
      "End your reply with a final line of the form:\nFINAL ANSWER: <number>")
bad = 0; nd = 0
for r in recs:
    if r["mode"] == "direct":
        nd += 1
        p = P[r["problem"]]
        if r["prompt"] != DT.format(description=p["description"], question=p["question"]):
            bad += 1
out("direct prompts != template(description, question from current problems.json):", bad, "of", nd)
bad = 0; nr = 0; leak = 0; first_in = 0
for r in recs:
    if r["mode"] == "repair":
        nr += 1
        p = P[r["problem"]]
        if p["description"] not in r["prompt"] or ("must be: " + p["return_spec"]) not in r["prompt"]:
            bad += 1
        if r["attempts"][0]["input"] != r["prompt"]:
            first_in += 1
        if p["reference"][:200] in r["prompt"] or p["query"] in r["prompt"]:
            leak += 1
out("repair prompts lacking description/return_spec:", bad, "of", nr, "| first attempt input != prompt:", first_in, "| prompts containing reference/query text:", leak)
# does the answer value literally appear in the prompt?
T = truth()
hit = collections.Counter()
for i, p in main.items():
    a = T[i]["answer"]
    for nd_ in (4, 5, 6):
        s = ("%." + str(nd_) + "f") % a
        if s in p["description"] or s in p["question"] or s in p["return_spec"]:
            hit[i] += 1
out("main problems whose rounded answer string (4-6 dp) appears in description/question/return_spec:", dict(hit))
