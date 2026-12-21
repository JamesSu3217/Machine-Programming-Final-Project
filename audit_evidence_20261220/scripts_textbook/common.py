"""Shared loader for the textbook E1 audit. Read-only on wt_yibo; cache lives next to this script."""
import glob, json, os, pickle, re, sys

AUD = r"C:\Users\DELL\AppData\Local\Temp\claude\s\395540767351\scratchpad\audit"
TB = os.path.join(AUD, "wt_yibo", "task1-textbook")
E1 = os.path.join(TB, "schemeB-pilot", "results", "e1")
PS = os.path.join(TB, "build_problems", "problem_set")
PS0 = os.path.join(TB, "build_problems", "problem_set_frozen_1204")
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "_records.pkl")

FAMS = ["claude", "gpt", "deepseek", "glm", "gemini", "qwen"]
MAIN4 = ["claude", "gpt", "deepseek", "glm"]
RUN_ERRORS = {"syntax_error", "runtime_error", "no_model", "timeout", "no_code"}
TRY_AGAIN = RUN_ERRORS | {"api_timeout"}
CUT_OFF = {"length", "max_tokens"}


def out(*a):
    sys.stdout.buffer.write((" ".join(str(x) for x in a) + "\n").encode("utf-8"))


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def problems():
    P = load_json(os.path.join(PS, "problems.json"))
    return {p["id"]: p for p in P}


def truth():
    return load_json(os.path.join(PS, "truth.json"))


def load_all(force=False):
    if os.path.exists(CACHE) and not force:
        with open(CACHE, "rb") as f:
            return pickle.load(f)
    recs = []
    for mode in ("direct", "repair"):
        for d in sorted(os.listdir(os.path.join(E1, mode))):
            for p in sorted(glob.glob(os.path.join(E1, mode, d, "*.json"))):
                r = load_json(p)
                r["_dir"] = d
                r["_file"] = os.path.basename(p)
                r["_rel"] = os.path.relpath(p, TB).replace("\\", "/")
                r["_size"] = os.path.getsize(p)
                recs.append(r)
    with open(CACHE, "wb") as f:
        pickle.dump(recs, f)
    return recs


def tol(t):
    return max(0.0005, 0.02 * abs(t))


# ---- independent re-implementation of the direct-answer extraction (NOT a copy of run_b.extract_answer)
_NUM = r"[-+]?(?:\d[\d,]*\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def _to_float(s):
    s = s.replace(",", "").strip()
    try:
        return float(s)
    except ValueError:
        return None


def my_extract(text):
    """Last 'FINAL ANSWER:' line -> first number-like token on it (fraction a/b, percent, or decimal)."""
    if not text:
        return None
    idxs = [m.end() for m in re.finditer(r"final answer\s*[:\uFF1A]", text, re.I)]
    for i in reversed(idxs):
        line = text[i:].split("\n", 1)[0]
        line = line.replace("*", " ").replace("$", " ").replace("\\(", " ").replace("\\)", " ").replace("`", " ")
        m = re.search(r"(%s)\s*/\s*(%s)" % (_NUM, _NUM), line)
        m0 = re.search(_NUM, line)
        if m0 is None:
            continue
        if m and m.start() == m0.start():
            a, b = _to_float(m.group(1)), _to_float(m.group(2))
            if a is not None and b:
                return a / b
        v = _to_float(m0.group(0))
        if v is None:
            continue
        rest = line[m0.end():].lstrip()
        if rest.startswith("%") or rest.startswith("\\%"):
            return v / 100.0
        return v
    return None


def my_grade(t, v):
    if v is None:
        return "no_answer"
    return "pass" if abs(v - t) <= tol(t) else "wrong_answer"


# ---- project's extraction, copied verbatim from schemeB-pilot/run_b.py lines 137-163 (pure functions)
NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def parse_number(s):
    s = s.strip().rstrip(".").replace(",", "")
    m = re.fullmatch(r"(%s)\s*/\s*(%s)" % (NUM, NUM), s)
    if m:
        return float(m.group(1)) / float(m.group(2))
    m = re.fullmatch(r"(%s)\s*%%" % NUM, s)
    if m:
        return float(m.group(1)) / 100.0
    if re.fullmatch(NUM, s):
        return float(s)
    return None


def proj_extract(text):
    if not text:
        return None
    for hit in reversed(re.findall(r"FINAL ANSWER\s*[:：]\s*\**\s*([^\n*]+)", text, re.I)):
        m = re.search(r"(%s\s*/\s*%s|%s\s*%%|%s)" % (NUM, NUM, NUM, NUM), hit)
        if m:
            v = parse_number(m.group(1))
            if v is not None:
                return v
    return None


# ---- token accounting, mirroring pilot/costs.py split_usage (re-implemented)
def usage_tokens(u):
    """(input incl. cached, billed output incl. hidden thinking)."""
    if not u:
        return (0, 0)
    if "input_tokens" in u:
        return (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0),
                u.get("output_tokens", 0))
    p, c = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    hidden = max(u.get("total_tokens", p + c) - p - c, 0)
    return (p, c + hidden)


PRICES = None


def price(model_id):
    global PRICES
    if PRICES is None:
        PRICES = load_json(os.path.join(TB, "prices.json"))["models"]
    return PRICES[model_id]


def call_cost(model_id, u):
    if not u:
        return 0.0
    i, o = usage_tokens(u)
    p = price(model_id)
    return (i * p["input"] + o * p["output"]) / 1e6


def fam_think(d):
    return (d[:-6], "on") if d.endswith("-think") else (d, "off")
