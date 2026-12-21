import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
trials = json.load(open(os.path.join(HERE, "_trials.json"), encoding="utf-8"))
T = truth(); P = problems()
for pid in sys.argv[1:]:
    out("=== %s oracle %.6f tier %s writer %s checkers %s ===" % (pid, T[pid]["answer"], P[pid]["tier"], P[pid]["writer"], P[pid]["checkers"]))
    out("Q:", P[pid]["question"])
    out("return_spec:", P[pid]["return_spec"])
    for r in trials:
        if r["problem_id"] != pid:
            continue
        out("  %-9s %-3s s%d | direct %-12s %-10s | webppl %-10s final=%-18s key=%s n_att=%s" % (
            r["model"], r["thinking"], r["sample"], r["direct_status"], ("%.6g" % r["direct_value"]) if r["direct_value"] is not None else "-",
            r.get("webppl_state", "-"), r.get("webppl_final_status", "-"),
            ("%.6g" % r["webppl_final_value"]) if r.get("webppl_final_value") is not None else "-", r.get("n_attempts", "-")))
