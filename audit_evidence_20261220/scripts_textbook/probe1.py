import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
recs = load_all()
T = truth()
out("== repair records: first attempt ran, odd key values ==")
for r in recs:
    if r["mode"] != "repair" or r["grade"]["status"] == "api_error":
        continue
    a0 = r["attempts"][0]
    if a0["grade"]["status"] in TRY_AGAIN:
        continue
    k = a0.get("key")
    v = (k or {}).get("value")
    odd = k is None or v is None or not isinstance(v, (int, float)) or isinstance(v, bool) or v < -1e-9 or v > 1 + 1e-9
    if odd or a0["grade"]["status"] == "format_mismatch":
        out(r["_rel"], "| first grade:", a0["grade"]["status"], "tv", a0["grade"].get("tv"), "| key:", k, "| truth", T[r["problem"]]["answer"],
            "| top:", (a0["grade"].get("candidate_top") or [])[:2])
out("\n== truth answers outside [0,1] (expectation-type questions) ==")
P = problems()
for i, p in P.items():
    if p.get("variant", "main") == "main" and not (0 <= T[i]["answer"] <= 1):
        out(i, T[i]["answer"], p["question"][:100])
out("\n== final attempts that are api_timeout, or any attempt api_timeout ==")
for r in recs:
    if r["mode"] == "repair":
        sts = [a["grade"]["status"] for a in r["attempts"]]
        if "api_timeout" in sts:
            out(r["_rel"], sts, r["key"])
out("\n== direct records with timeouts / refusal / api_timeout ==")
for r in recs:
    if r["mode"] == "direct" and (r.get("timeouts") or r.get("stop_reason") in ("refusal", "timeout")) and r["_dir"] != "qwen-think":
        out(r["_rel"], "n_calls", r.get("n_calls"), "timeouts", r.get("timeouts"), "stop", r.get("stop_reason"), "grade", r["grade"],
            "resp:", repr((r.get("response") or "")[:300]))
out("\n== qwen-think api_error record ==")
for r in recs:
    if r["grade"]["status"] == "api_error":
        out(r["_rel"], json.dumps({k: v for k, v in r.items() if k != "prompt"}, ensure_ascii=False)[:1500])
out("\n== glm direct cut-off with a number ==")
for r in recs:
    if r["mode"] == "direct" and r.get("stop_reason") in CUT_OFF and r["grade"].get("value") is not None:
        out(r["_rel"], r["grade"], T[r["problem"]]["answer"], "tail:", repr(r["response"][-400:]))
