"""Generic inventory of WebPPL code blocks: extract, tag, and run each block twice
(as written, and with every Infer forced to exact enumeration).

usage: python3 survey.py <probmods2 dir> <webppl executable> <out.jsonl>
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

WEBPPL, OUT, PRELUDE = sys.argv[1], sys.argv[2], (open(sys.argv[3]).read() if sys.argv[3] != "-" else "")
SOURCES = sys.argv[4:]
TIMEOUT = 30

FENCE = re.compile(r"^(~~~+|```+)\s*([\w.]*)\s*$")
HEAD = re.compile(r"^(#+)\s+(.*)")

CONT = re.compile(r"\b(gaussian|Gaussian|beta|Beta|exponential|Exponential|gamma|Gamma|dirichlet|Dirichlet|"
                  r"DiagCovGaussian|MultivariateGaussian|laplace|Laplace|logistic|cauchy|Cauchy|"
                  r"tensor|Tensor|T\.\w+|LogitNormal|logitNormal|KDE)\b|\buniform\(|\bUniform\(")
INF_DISC = re.compile(r"\b(poisson|Poisson|geometric|Geometric)\b")


def blocks(path, kind):
    out, cur, lang, head, start = [], None, "", "", 0
    for i, line in enumerate(open(path, encoding="utf-8").read().splitlines(), 1):
        m = FENCE.match(line)
        if cur is None:
            h = HEAD.match(line)
            if h:
                head = h.group(2).strip()
            if m:
                cur, lang, start = [], m.group(2), i
        elif m and not m.group(2):
            out.append({"file": kind + "/" + os.path.basename(path), "kind": kind, "line": start,
                        "lang": lang, "heading": head, "code": "\n".join(cur)})
            cur = None
        else:
            cur.append(line)
    return out


def features(code):
    n_infer = len(re.findall(r"\bInfer\s*\(", code))
    methods = sorted(set(re.findall(r"method\s*:\s*['\"](\w+)['\"]", code)))
    return {
        "n_infer": n_infer,
        "methods": methods,
        "continuous": bool(CONT.search(code)),
        "infinite_discrete": bool(INF_DISC.search(code)),
        "nested": n_infer >= 2 or bool(re.search(r"return\s+Infer\s*\(", code)),
        "mem": "mem(" in code,
        "condition": bool(re.search(r"\b(condition|observe|factor)\s*\(", code)),
        "editor": "editor." in code,
        "physics": "physics." in code or "worldWidth" in code,
        "placeholder": bool(re.search(r"\.\.\.(?!\w)|\bTODO\b|your code", code, re.I)),
        "lines": code.count("\n") + 1,
    }


PRE_ENUM = """var __Infer = Infer;
var Infer = function(a, b) { return __Infer({method: 'enumerate'}, b ? b : a); };
"""


def prep(code, enum):
    c = re.sub(r"\bviz(\.\w+)*\s*\(", "__noop(", code)
    c = re.sub(r"\beditor\.put\s*\(", "__noop(", c)
    c = re.sub(r"\bprint\s*\(", "display(", c)
    pre = "var __noop = function() { return null; };\n" + (PRE_ENUM if enum else "")
    return PRELUDE + "\n" + pre + c + "\n;console.log('__DONE__');\n"


def run(code):
    with tempfile.NamedTemporaryFile("w", suffix=".wppl", delete=False) as f:
        f.write(code)
        p = f.name
    try:
        r = subprocess.run([WEBPPL, p], capture_output=True, text=True, timeout=TIMEOUT)
        text = r.stdout + "\n" + r.stderr
        if "__DONE__" in r.stdout and r.returncode == 0:
            return "ok", ""
        m = re.search(r"^[A-Za-z]*Error: .*$", text, re.M)
        return "error", (m.group(0) if m else text.strip().splitlines()[-1] if text.strip() else "no output")[:200]
    except subprocess.TimeoutExpired:
        return "timeout", ""
    finally:
        os.unlink(p)


def work(b):
    b.update(features(b["code"]))
    if b["lang"] in ("norun", ".norun") or b["physics"] or b["n_infer"] == 0:
        b["asis"], b["asis_err"], b["enum"], b["enum_err"] = "skipped", "", "skipped", ""
        return b
    b["asis"], b["asis_err"] = run(prep(b["code"], False))
    b["enum"], b["enum_err"] = run(prep(b["code"], True))
    return b


allb = []
for s in SOURCES:
    label, path = s.split("=", 1)
    files = [path] if path.endswith(".md") else sorted(os.path.join(path, f) for f in os.listdir(path) if f.endswith(".md"))
    for fp in files:
        allb += blocks(fp, label)
for i, b in enumerate(allb):
    b["id"] = i
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(work, allb))
with open(OUT, "w", encoding="utf-8") as f:
    for b in res:
        f.write(json.dumps(b, ensure_ascii=False) + "\n")
print("blocks:", len(res))
