"""Re-run selected blocks of an inventory with a fixed Infer override (handles Infer({model: f}))
and, for blocks that use the agents library, with the webppl-agents prelude."""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
WEBPPL, INV, AGENTS = sys.argv[1], sys.argv[2], open(sys.argv[3]).read()
PRE = "var __noop = function() { return null; };\n"
ENUM = ("var __Infer = Infer;\nvar Infer = function(a, b) { var m = b ? b : (a.model ? a.model : a);"
        " return __Infer({method: 'enumerate'}, m); };\n")
def prep(code, enum, agents):
    c = re.sub(r"\bviz(\.\w+)*\s*\(", "__noop(", code)
    c = re.sub(r"\beditor\.put\s*\(", "__noop(", c)
    c = re.sub(r"\bprint\s*\(", "display(", c)
    return (AGENTS if agents else "") + "\n" + PRE + (ENUM if enum else "") + c + "\n;console.log('__DONE__');\n"
def run(code):
    with tempfile.NamedTemporaryFile("w", suffix=".wppl", delete=False) as f:
        f.write(code); p = f.name
    try:
        r = subprocess.run([WEBPPL, p], capture_output=True, text=True, timeout=30)
        text = r.stdout + "\n" + r.stderr
        if "__DONE__" in r.stdout and r.returncode == 0: return "ok", ""
        m = re.search(r"^[A-Za-z]*Error: .*$", text, re.M)
        return "error", (m.group(0) if m else text.strip().splitlines()[-1] if text.strip() else "no output")[:200]
    except subprocess.TimeoutExpired:
        return "timeout", ""
    finally:
        os.unlink(p)
rows = [json.loads(l) for l in open(INV)]
def need(b):
    if b["enum"] in ("skipped", "ok"): return False
    return "model was not specified" in b["enum_err"] or re.search(r"makeGridWorld|makeBandit|makeMDPAgent|makePOMDPAgent", b["code"]) is not None
def work(b):
    ag = re.search(r"makeGridWorld|makeBandit|makeMDPAgent|makePOMDPAgent|simulateMDP|simulatePOMDP", b["code"]) is not None
    b["asis"], b["asis_err"] = run(prep(b["code"], False, ag))
    b["enum"], b["enum_err"] = run(prep(b["code"], True, ag))
    b["rerun"] = True
    return b
todo = [b for b in rows if need(b)]
print("re-running", len(todo))
with ThreadPoolExecutor(8) as ex:
    list(ex.map(work, todo))
with open(INV, "w") as f:
    for b in rows: f.write(json.dumps(b, ensure_ascii=False) + "\n")
from collections import Counter
print(Counter((b["asis"], b["enum"]) for b in todo))
