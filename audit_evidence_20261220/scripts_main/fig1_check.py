import json, sys, os
e1 = os.path.join(sys.argv[1], "task1-textbook", "schemeB-pilot", "results", "e1")
d = json.load(open(os.path.join(e1, "direct", "gpt", "S24-2__0.json"), encoding="utf-8"))
print("DIRECT keys:", list(d.keys()))
for k, v in d.items():
    if k not in ("response", "prompt", "input", "messages"):
        print(" ", k, "=", json.dumps(v)[:300])
txt = d.get("response") or ""
print("--- response (len %d) tail 1500 chars ---" % len(txt)); print(txt[-1500:])
w = json.load(open(os.path.join(e1, "repair", "gpt", "S24-2__0.json"), encoding="utf-8"))
print("\nREPAIR keys:", list(w.keys()))
for k, v in w.items():
    if k != "attempts":
        print(" ", k, "=", json.dumps(v)[:300])
for i, a in enumerate(w["attempts"]):
    print("--- attempt", i, "keys", list(a.keys()))
    print("   grade:", json.dumps(a.get("grade"))[:400]); print("   key:", json.dumps(a.get("key"))[:200]); print("   usage:", a.get("usage"), "stop:", a.get("stop_reason"), "called_at:", a.get("called_at"))
    code = a.get("code") or ""
    print("   code lines:", code.count("\n") + 1)
    for ln in code.split("\n"):
        if "mem(" in ln or "var value" in ln: print("     >", ln.strip()[:120])
    if i > 0: print("   feedback input head:", (a.get("input") or "")[:300].replace("\n", " | "))
