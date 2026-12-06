"""Reference answers and problem size (CONSTRUCTION_PLAN.md section 5, steps 6 and 7; section 3).

usage (inside task1-textbook/):  python3 -I build_problems/tools/answers.py S07 [S08 ...]

For each seed, with the numbers chosen in its fact list:
  1. runs the WebPPL reference program reference/<seed>.wppl (it reads its numbers from PARAMS) with exact
     enumeration: the output distribution is the answer every tested model is graded against, and the fact
     list's query gives the key answer;
  2. runs the independent Python solution verify/<seed>.py (a function solve(params) returning the exact
     distribution as {canonical JSON of the value: Fraction}); both must agree (total variation below 1e-9);
  3. measures the size: the hand-computation number from the fact list's knobs (the category's formula), and,
     as a sanity check only, the enumeration work of the reference program (paths, pruned paths, inner leaves);
  4. basic seeds get T1 (no mem, recursion, intervention or nested inference) or T2; hard seeds get T4 when the
     hand-computation number reaches their category's line in config.json ("t4_line", 300 for every category,
     set 2026-11-24), otherwise T3.
Writes build_problems/answers/<seed>.json.
"""
import importlib.util, json, os, re, subprocess, sys, tempfile
from fractions import Fraction
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

METRICS = os.path.join(C.ROOT, "survey", "metrics_prototype")


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def python_solution(seed_id, values):
    path = os.path.join(C.VERIFY, seed_id + ".py")
    spec = importlib.util.spec_from_file_location("verify_" + seed_id, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    dist = mod.solve(values)
    z = sum(dist.values())
    return {C_key(k): Fraction(v) / z for k, v in dist.items()}


def C_key(k):
    try:
        return canon(json.loads(k))
    except (TypeError, ValueError):
        return k


def enumeration_work(seed_id, values):
    src = (open(os.path.join(METRICS, "pre.wppl"), encoding="utf-8").read() + C.reference_code(seed_id, values) + "\n"
           + open(os.path.join(METRICS, "post.wppl"), encoding="utf-8").read())
    fd, path = tempfile.mkstemp(suffix=".wppl")
    with os.fdopen(fd, "w") as f:
        f.write(src)
    try:
        p = subprocess.run([C.grader.find_webppl(), path, "--require", "./wcount"], cwd=METRICS,
                           capture_output=True, text=True, timeout=600)
    finally:
        os.unlink(path)
    m = re.search(r"METRIC (\{.*\})", p.stdout)
    return json.loads(m.group(1)) if m else {"error": (p.stderr or p.stdout)[-300:]}


def auto_features(code):
    # dp.cache is the standard way to cache inner Infer calls (CONSTRUCTION_PLAN.md section 3), not the problem's mem
    return {"mem": bool(re.search(r"\bmem\(", code)),
            "nested": len(re.findall(r"\bInfer\(", code)) > 0}


def run(seed_id):
    f = C.load_facts(seed_id)
    values = C.param_values(f)
    if any(v is None for v in values.values()):
        sys.exit("%s  numbers not chosen yet" % seed_id)
    out = {"seed": seed_id, "time": C.now(), "values": values}
    r = C.run_reference(seed_id, values, query=C.query_of(f, values), timeout=600)
    if not r["ok"]:
        out.update(status="error", error="%s: %s" % (r["error_type"], r["error"]))
        save(seed_id, out)
        print("%s  reference program failed: %s" % (seed_id, out["error"]))
        return False
    py = python_solution(seed_id, values)
    keys = set(py) | set(r["dist"])
    tv = 0.5 * sum(abs(float(py.get(k, 0)) - r["dist"].get(k, 0.0)) for k in keys)
    knobs = C.knob_values(f, values)
    a, b = {"compute": ("hidden_combinations", "evidence"), "nested": ("normalizations", "table_cells"),
            "process": ("steps", "states")}[f["category"]]
    hand = int(round(knobs[a] * knobs[b]))
    code = open(os.path.join(C.REFERENCE, seed_id + ".wppl"), encoding="utf-8").read()
    auto = auto_features(code)
    warn = [k for k in auto if auto[k] != f["features"][k]]
    if f["track"] == "basic":
        tier = "T2" if any(f["features"].values()) else "T1"
    else:
        tier = "T4" if hand >= C.config()["t4_line"][f["category"]] else "T3"
    out.update(status="ok" if tv < 1e-9 else "mismatch", dist=r["dist"], answer=r["query_value"],
               python_dist={k: str(v) for k, v in py.items()}, tv_webppl_python=tv, seconds=r["seconds"],
               hand_computation=hand, knobs=knobs, enumeration_work=enumeration_work(seed_id, values),
               features=f["features"], feature_warnings=warn, tier=tier, target_tier=f.get("target_tier") or None)
    save(seed_id, out)
    print("%s  %s  answer=%.6g  support=%d  tv=%.2g  hand=%d  enum=%s  tier=%s%s" % (
        seed_id, out["status"], out["answer"], len(r["dist"]), tv, hand,
        out["enumeration_work"].get("total", "?"), tier + ("" if not f.get("target_tier") or f["target_tier"] == tier
                                                           else " (target %s)" % f["target_tier"]),
        ("  check features: " + ", ".join(warn)) if warn else ""))
    return out["status"] == "ok"


def save(seed_id, out):
    os.makedirs(C.ANSWERS, exist_ok=True)
    json.dump(out, open(os.path.join(C.ANSWERS, seed_id + ".json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def main():
    ids = sys.argv[1:]
    if not ids:
        sys.exit(__doc__)
    ok = all([run(s) for s in ids])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
