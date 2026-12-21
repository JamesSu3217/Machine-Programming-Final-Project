import json, sys
def trunc(o, n=300):
    if isinstance(o, str):
        return o if len(o) <= n else o[:n] + "...[%d chars]" % len(o)
    if isinstance(o, dict):
        return {k: trunc(v, n) for k, v in o.items()}
    if isinstance(o, list):
        return [trunc(v, n) for v in o]
    return o
for p in sys.argv[2:]:
    r = json.load(open(p, encoding="utf-8"))
    sys.stdout.buffer.write((json.dumps(trunc(r, int(sys.argv[1])), indent=1, ensure_ascii=False) + "\n=========\n").encode("utf-8"))
