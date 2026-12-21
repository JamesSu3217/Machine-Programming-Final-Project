# Adapted from task1-textbook/pilot/grader.py at ad6db0cad20890794772633adef00b3856d765f1.
"""Grading utilities for the WebPPL pilot.

A program is graded by running it with exact enumeration and comparing its output
distribution with the reference distribution (total variation distance).

Every program must define `var model = function() { ... };` and must not call Infer
on `model` itself; the grader appends the enumeration harness.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

DIST_TAG = "__DIST__"
QUERY_TAG = "__QUERY__"

HARNESS = """
var __d = Infer({method: 'enumerate'}, model);
console.log('__DIST__' + JSON.stringify(map(function(x) { return [JSON.stringify(x), Math.exp(__d.score(x))]; }, __d.support())));
"""

QUERY_HARNESS = """
var __q = %s;
console.log('__QUERY__' + JSON.stringify(expectation(__d, __q)));
"""


def find_webppl():
    """Locate the webppl executable: $WEBPPL, ./node_modules/.bin/webppl, or webppl on PATH."""
    env = os.environ.get("WEBPPL")
    if env:
        return env
    local = os.path.join(HERE, "node_modules", ".bin", "webppl")
    if os.path.exists(local):
        return local
    found = shutil.which("webppl")
    if found:
        return found
    raise RuntimeError("webppl not found. Run setup.sh (npm install) or set WEBPPL=/path/to/webppl")


def canonical(value_json):
    """Canonical string for a returned value, so that {a, b} and {b, a} compare equal."""
    try:
        return json.dumps(json.loads(value_json), sort_keys=True, separators=(",", ":"))
    except Exception:
        return value_json


def _classify_error(stderr, stdout):
    text = (stderr or "") + "\n" + (stdout or "")
    # syntax_error = rejected before running: parse errors, and statements WebPPL does not allow
    # (reassignment -> "Line N: Did you mean var x = ?", for/while loops -> "cpsInnerStatement").
    if re.search(r"SyntaxError|Unexpected token|Line \d+: |cpsInnerStatement", text):
        return "syntax_error"
    if re.search(r"model is not defined|ReferenceError: model", text):
        return "no_model"
    return "runtime_error"


def _short_error(stderr, stdout):
    """One line naming the error, e.g. 'TypeError: dist.score is not a function (line 6)'."""
    text = (stderr or "") + "\n" + (stdout or "")   # WebPPL prints its own runtime errors to stdout
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    # The error itself is printed unindented ("TypeError: ...", "Error: Line 6: ..."); the stack frames,
    # code excerpts and source-map dumps around it are indented, so take the first unindented "...Error: " line.
    msg = next((l for l in lines if re.match(r"[A-Za-z]*Error: ", l)), None)
    if msg is None:
        keep = [l.strip() for l in lines if re.search(r"Error|error|Line \d+", l)]
        msg = keep[-1] if keep else (lines[-1].strip() if lines else "no output")
    if "cpsInnerStatement" in msg:
        loc = re.search(r"start: \{ line: (\d+)", text)
        msg += " (statement WebPPL does not support, e.g. a for/while loop%s)" % (
            ", line " + loc.group(1) if loc else "")
    elif "Line " not in msg:
        # line in the candidate program (the temp file is named tmp*.wppl; harness lines come after the code)
        loc = re.search(r"[/\\]tmp[^/\\\s:]*\.wppl:(\d+)", text)
        if loc:
            msg += " (line %s)" % loc.group(1)
    return msg[:300]


def run_program(code, query=None, timeout=60):
    """Run a WebPPL program that defines `model`.

    query: optional WebPPL function of the returned value; its expectation under the output
    distribution is returned as query_value (build_truth.py uses it for each problem's key probability).

    Returns a dict: {ok, dist, query_value, error_type, error, seconds}
    dist maps canonical value strings to probabilities.
    """
    src = code + "\n" + HARNESS
    if query:
        src += QUERY_HARNESS % query
    fd, path = tempfile.mkstemp(suffix=".wppl")
    with os.fdopen(fd, "w") as f:
        f.write(src)
    t0 = time.time()
    try:
        p = subprocess.run([find_webppl(), path], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "dist": None, "query_value": None, "error_type": "timeout",
                "error": "timed out after %ss" % timeout, "seconds": timeout}
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
    secs = round(time.time() - t0, 2)
    dist, qv = None, None
    for line in p.stdout.splitlines():
        if line.startswith(DIST_TAG):
            raw = json.loads(line[len(DIST_TAG):])
            dist = {}
            for k, v in raw:
                ck = canonical(k)
                dist[ck] = dist.get(ck, 0.0) + v
        elif line.startswith(QUERY_TAG):
            qv = json.loads(line[len(QUERY_TAG):])
    if dist is None:
        return {"ok": False, "dist": None, "query_value": None,
                "error_type": _classify_error(p.stderr, p.stdout),
                "error": _short_error(p.stderr, p.stdout), "seconds": secs}
    return {"ok": True, "dist": dist, "query_value": qv, "error_type": None, "error": None, "seconds": secs}


def tv_distance(p, q):
    keys = set(p) | set(q)
    return 0.5 * sum(abs(p.get(k, 0.0) - q.get(k, 0.0)) for k in keys)


def grade_program(ref_dist, code, tol=1e-3, timeout=60):
    """Grade a candidate program against a reference distribution.

    status is one of: pass, wrong_distribution, format_mismatch, syntax_error,
    runtime_error, no_model, timeout, no_code.
    """
    if not code or not code.strip():
        return {"status": "no_code", "tv": None, "detail": "no code extracted"}
    r = run_program(code, timeout=timeout)
    if not r["ok"]:
        return {"status": r["error_type"], "tv": None, "detail": r["error"], "seconds": r["seconds"]}
    cand = r["dist"]
    # A Boolean query needs only the unrounded mass of true from this same run.
    probability = None
    if cand and set(cand) <= {"true", "false"}:
        probability = min(1.0, max(0.0, cand.get("true", 0.0)))
    tv = tv_distance(ref_dist, cand)
    # Repair eligibility depends on output type alone, even at target 0 or 1.
    if probability is None:
        status = "format_mismatch"
    elif tv < tol:
        status = "pass"
    else:
        status = "wrong_distribution"
    sample_vals = sorted(cand.items(), key=lambda kv: -kv[1])[:4]
    return {"probability": probability, "status": status, "tv": round(tv, 6), "detail": None, "seconds": r["seconds"],
            "candidate_top": [[k, round(v, 6)] for k, v in sample_vals]}


# ---------------------------------------------------------------- extraction

FENCE = re.compile(r"```[ \t]*([A-Za-z0-9_+-]*)[ \t]*\n(.*?)```", re.S)


def extract_code(text):
    """Pick the last fenced code block that defines `model`; fall back to the last block."""
    if not text:
        return ""
    blocks = [(lang.lower(), body) for lang, body in FENCE.findall(text)]
    with_model = [b for _, b in blocks if re.search(r"\bmodel\b", b)]
    if with_model:
        return with_model[-1].strip()
    if blocks:
        return blocks[-1][1].strip()
    if "var model" in text:
        return text[text.index("var model"):].strip()
    return ""
