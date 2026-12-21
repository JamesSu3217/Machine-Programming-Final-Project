import collections, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np
recs = load_all(); P = problems(); T = truth()
main = [p for p in P.values() if p.get("variant", "main") == "main"]
ls = sorted(((len(p["return_spec"]), p["id"]) for p in main), reverse=True)
out("return_spec length (chars): median %d, max %d; description median %d" % (np.median([l for l, _ in ls]), ls[0][0], np.median([len(p["description"]) for p in main])))
for l, i in ls[:5]:
    out("  ", i, l, "|", P[i]["return_spec"][:420])
# return_spec content that is not in the description: quoted tokens / identifiers
out("\n== gemini direct calls with billed output > 16000 and not cut off ==")
for r in recs:
    if r["_dir"] == "gemini" and r["mode"] == "direct":
        o = usage_tokens(r["usage"])[1]
        if o > 16000:
            out("  ", r["_file"], r.get("stop_reason"), json.dumps(r["usage"])[:300])
out("\n== gemini usage key variants ==")
out(collections.Counter(tuple(sorted(r["usage"].keys())) for r in recs if r["_dir"].startswith("gemini") and r["mode"] == "direct"))
out("\n== direct: same problem, identical usage AND latency across samples ==")
by = collections.defaultdict(list)
for r in recs:
    if r["mode"] == "direct" and r.get("usage"):
        by[(r["_dir"], r["problem"], json.dumps(r["usage"], sort_keys=True), r.get("latency_s"))].append(r)
for k, v in by.items():
    if len(v) > 1:
        out("  ", k[0], k[1], [x["_file"] for x in v], "latency", k[3], "same response:", v[0]["response"] == v[1]["response"], "resp len", [len(x["response"] or "") for x in v], "stop", [x.get("stop_reason") for x in v])
# mock / non-real models
out("\nmodel names in records:", sorted(set(r["model"] for r in recs)), "| model_ids:", sorted(set(str(r.get("model_id")) for r in recs)))
# appendix prompt vs code prompt
import importlib.util
app = open(os.path.join(AUD, "wt_main", "Report", "sections", "appendix.tex"), encoding="utf-8").read()
out("appendix contains '`flip(p)` (true with probability p)':", "`flip(p)` (true with probability p)" in app, "| contains '`flip(p)`, `uniformDraw':", "`flip(p)`, `uniformDraw" in app)
r0 = next(r for r in recs if r["mode"] == "repair")
out("record prompt contains '`flip(p)` (true with probability p)':", "`flip(p)` (true with probability p)" in r0["prompt"])
# GPT-off: mean output tokens and share of direct answers under 300 tokens
for d in ("gpt", "claude", "deepseek", "glm"):
    o = [usage_tokens(r["usage"])[1] for r in recs if r["_dir"] == d and r["mode"] == "direct"]
    out("%s-off direct output tokens: mean %.0f median %.0f max %d" % (d, np.mean(o), np.median(o), max(o)))
