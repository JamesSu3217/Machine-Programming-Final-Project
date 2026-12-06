"""Simple guesses (CONSTRUCTION_PLAN.md section 5, rule of 2026-12-04): a problem's key answer must not be one that a
model could give without working the problem out.

usage (inside task1-textbook/):
  python3 -I build_problems/tools/guesses.py check all            # every main and sweep problem in problem_set/
  python3 -I build_problems/tools/guesses.py check S07 S72-2      # some problems (their current fact lists)

A direct answer is graded correct when it lies within max(0.0005, 2% of the true value) of the key answer
(schemeB-pilot/run_b.py). A problem breaks the rule when one of these guesses would be graded correct:
  - the numbers 0, 0.5 and 1;
  - the prior: the key answer of the same program with the observations taken out, that is, every statement of
    `model`'s own body that calls condition, observe or factor, directly, through a function passed to it (mapData,
    map, ...), or through a function defined in model's body for that purpose (S37's observePull). Nested listeners
    whose observation sits inside the inference they sample from (S01, S55, S57) have their prior written in PRIOR
    below; it is uniform over the asked variable's values there;
  - uniform: when the key answer is the probability of an event about a returned value that is a single string,
    number or boolean, the share of the possible values (the support of the prior, or of the answer when nothing is
    observed) for which the event holds, as if every value were equally likely;
  - the long-run value of a process with a well-known limit, written in LIMIT below (S56: Polya's urn, where the
    share of black balls tends to a Beta distribution).
The E4 versions keep the textbook's numbers (Yibo, 2026-12-03) and are not checked.

draw_numbers.py calls rule_failure() for every set of numbers it draws, so new numbers keep this rule.
"""
import json, os, re, sys
from fractions import Fraction
from math import comb
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

TOL_REL, TOL_ABS = 0.02, 0.0005
OBS = re.compile(r"\b(condition|observe|factor)\s*\(")
INDICATOR = re.compile(r"\?\s*1\s*:\s*0")


def passes(guess, answer):
    """Would this guess be graded correct as a direct answer?"""
    return abs(guess - answer) <= max(TOL_ABS, TOL_REL * abs(answer))


# ---------------------------------------------------------------- priors and limits that need a hand-written rule

def _uniform_prior(n):
    return lambda values: Fraction(1, n)


PRIOR = {   # base seed -> (what the prior is, function of the params giving the prior of the asked event)
    "S01": ("the listener's prior over the 3 worlds is uniform", _uniform_prior(3)),
    "S55": ("the pragmatic listener's prior over the 2 readings is uniform", _uniform_prior(2)),
    "S57": ("the learner's prior over the 5 dice is uniform", _uniform_prior(5)),
}


def _polya_limit(values):
    # more than half of n draws black, n -> infinity: P(Beta(b, w) > 1/2) = P(Binomial(b + w - 1, 1/2) <= b - 1)
    b, w = int(values["black0"]), int(values["white0"])
    n = b + w - 1
    return Fraction(sum(comb(n, k) for k in range(b)), 2 ** n)


LIMIT = {
    "S56": ("Polya's urn: the share of black balls tends to Beta(black0, white0), so the probability tends to "
            "P(Beta > 1/2)", _polya_limit),
}


# ---------------------------------------------------------------- taking the observations out of model

def _scan(code, start, end, on_char):
    """Walk code[start:end] skipping strings and // comments; on_char(i, c) sees the other characters."""
    i, q = start, None
    while i < end:
        c = code[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c == q:
                q = None
        elif code.startswith("//", i):
            j = code.find("\n", i)
            i = end if j < 0 else j
            continue
        elif c in "\"'":
            q = c
        else:
            if on_char(i, c):
                return i
        i += 1
    return None


def model_body(code):
    m = re.search(r"var\s+model\s*=\s*function\s*\(\s*\)\s*\{", code)
    if not m:
        return None
    depth = [1]

    def on(i, c):
        if c == "{":
            depth[0] += 1
        elif c == "}":
            depth[0] -= 1
            return depth[0] == 0
        return False
    end = _scan(code, m.end(), len(code), on)
    return None if end is None else (m.end(), end)


def statements(code, start, end):
    """Spans of the top-level statements in code[start:end] (ends at ';', or at a closing '}' that ends a line)."""
    out, state = [], {"depth": 0, "s": start}

    def on(i, c):
        if c in "([{":
            state["depth"] += 1
        elif c in ")]}":
            state["depth"] -= 1
            if state["depth"] == 0 and c == "}":
                rest = code[i + 1:end]
                line_rest = rest.split("\n", 1)[0].strip()
                after = rest.lstrip()
                if line_rest == "" and not after.startswith(("else", ")", ".", ",", ";")):
                    out.append((state["s"], i + 1))
                    state["s"] = i + 1
        elif c == ";" and state["depth"] == 0:
            out.append((state["s"], i + 1))
            state["s"] = i + 1
        return False
    _scan(code, start, end, on)
    if code[state["s"]:end].strip():
        out.append((state["s"], end))
    return out


def strip_observations(code):
    """(program without model's observations, removed statements), or (None, []) when there is no model."""
    b = model_body(code)
    if b is None:
        return None, []
    start, end = b
    spans = statements(code, start, end)
    bare = [re.sub(r"//[^\n]*", "", code[s:e]).strip() for s, e in spans]
    observers = set()
    for t in bare:      # functions defined in model's body that observe (S37's observePull)
        m = re.match(r"var\s+(\w+)\s*=\s*function\b", t)
        if m and OBS.search(t):
            observers.add(m.group(1))
    removed, pieces, last = [], [], start
    for (s, e), t in zip(spans, bare):
        direct = OBS.search(t) and not re.match(r"(var|return|if)\b", t)
        via = re.match(r"(\w+)\s*\(", t) and re.match(r"(\w+)\s*\(", t).group(1) in observers
        if direct or via:
            removed.append(t)
            pieces.append(code[last:s])
            last = e
    pieces.append(code[last:])
    return code[:start] + "".join(pieces), removed


# ---------------------------------------------------------------- the guesses of one problem

def _scalar(key):
    v = json.loads(key)
    return not isinstance(v, (dict, list))


def guesses(seed_id, f, values, answer, answer_dist=None):
    """[{name, value, note}] for a problem with these numbers and this key answer."""
    base = C.base_seed(seed_id)
    out = [{"name": "constant", "value": g, "note": ""} for g in (0.0, 0.5, 1.0)]
    query = C.query_of(f, values)
    prior_dist = None
    if base in PRIOR:
        note, fn = PRIOR[base]
        out.append({"name": "prior", "value": float(fn(values)), "note": note})
    else:
        code, removed = strip_observations(C.reference_code(seed_id, values))
        if code is not None and removed:
            r = C.grader.run_program(code, query=query, timeout=600)
            if r["ok"]:
                prior_dist = r["dist"]
                out.append({"name": "prior", "value": r["query_value"],
                            "note": "observations taken out: " + " | ".join(t[:80] for t in removed)})
            else:
                out.append({"name": "prior", "value": None, "note": "the program without its observations fails: %s %s" % (
                    r["error_type"], r["error"])})
    support_dist = prior_dist or (answer_dist if not any(g["name"] == "prior" for g in out) else None)
    if support_dist and INDICATOR.search(query) and all(_scalar(k) for k in support_dist):
        vals = [json.loads(k) for k in support_dist if support_dist[k] > 0]
        prog = "var model = function() { return uniformDraw(%s); };" % json.dumps(vals)
        r = C.grader.run_program(prog, query=query, timeout=120)
        if r["ok"]:
            out.append({"name": "uniform", "value": r["query_value"],
                        "note": "%d possible values, each as likely" % len(vals)})
    if base in LIMIT:
        note, fn = LIMIT[base]
        out.append({"name": "limit", "value": float(fn(values)), "note": note})
    for g in out:
        g["passes"] = g["value"] is not None and passes(g["value"], answer)
    return out


def rule_failure(seed_id, f, values, answer, answer_dist=None):
    """None, or a short reason naming the guesses that would be graded correct."""
    bad = [g for g in guesses(seed_id, f, values, answer, answer_dist) if g["passes"]]
    if not bad:
        return None
    return "answer equals a simple guess: " + ", ".join("%s %.4g" % (g["name"], g["value"]) for g in bad)


# ---------------------------------------------------------------- command line

def check(ids):
    bad = 0
    for sid in ids:
        f = C.load_facts(sid)
        values = C.param_values(f)
        a = json.load(open(os.path.join(C.ANSWERS, sid + ".json"), encoding="utf-8"))
        ans = a["answer"]
        gs = guesses(sid, f, values, ans, a.get("dist"))
        hit = [g for g in gs if g["passes"]]
        bad += bool(hit)
        shown = ", ".join("%s %.4g%s" % (g["name"], g["value"], " <-" if g["passes"] else "")
                          for g in gs if g["name"] != "constant" and g["value"] is not None)
        flag = "FAIL" if hit else "ok  "
        print("%s %-7s answer %-10.5g %s%s" % (flag, sid, ans, shown,
              ("  | passes: " + ", ".join(g["name"] for g in hit)) if hit else ""))
        for g in gs:
            if g["name"] == "prior" and g["value"] is None:
                print("        prior not computed: %s" % g["note"])
    print("%d of %d problems break the rule" % (bad, len(ids)))
    return bad == 0


def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] != "check":
        sys.exit(__doc__)
    if args[1] == "all":
        ps = json.load(open(os.path.join(C.BUILD, "problem_set", "problems.json"), encoding="utf-8"))
        ids = [p["id"] for p in ps if p.get("variant", "main") in ("main", "sweep")]
    else:
        ids = args[1:]
    check(ids)


if __name__ == "__main__":
    main()
