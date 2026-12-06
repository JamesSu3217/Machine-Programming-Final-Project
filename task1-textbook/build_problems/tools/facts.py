"""Check and show fact lists (build_problems/facts/<seed>.json).

usage (inside task1-textbook/):
  python3 -I build_problems/tools/facts.py check S07 [S08 ...]   # or "all"
  python3 -I build_problems/tools/facts.py show S07              # the fact list as the writer will see it

A fact list holds the whole content of one problem; the story is written from it and both reference solutions
follow it. Format (JSON, standard library only):
  seed, title, category, track, target_tier   copied from bench/seeds/seeds.csv and assignments.csv
  instance    (second instances only) the instance id, e.g. "S23-2"; "seed" is then still "S23"
  params      {name: {"kind": ..., "original": ..., "value": ...}}
              kind "probability" (one number in [0, 1]), "probabilities" (a list of independent ones),
              "simplex" (a list that sums to 1), "integer" (with "min" and "max"), or "fixed" (never changed).
              "original" is the source's number, "value" the chosen one (filled by draw_numbers.py). A number that a
              scaled-up problem adds (it has no source) has "original": null (or a list of nulls); it is drawn with no
              side-of-0.5 rule and no "differs from the source" rule.
  facts       [{"id": "F1", "text": "..."}]; numbers appear only as placeholders {name} or {name[0]}
  question    {"id": "Q", "text": "..."}: the question the story ends with
  return_spec what the program written by a tested model must return (shown only in the WebPPL condition)
  query       WebPPL function of the returned value whose expectation is the key answer, e.g. function(v) { return v ? 1 : 0; };
              it may use placeholders like {n} (filled in with the chosen numbers), never PARAMS
  changes     [{"kind": "scale|renumber|discretize|truncate|shrink|other", "what": "...", "why": "..."}]: every
              deliberate difference from the source, with its reason (the writer's check against the source uses it)
  knobs       numbers for the hand-computation formula of the category (CONSTRUCTION_PLAN.md section 3), or
              expressions in the params like "{floors} ** {passengers}" when they depend on drawn numbers:
              compute {"hidden_combinations", "evidence"}, nested {"normalizations", "table_cells"},
              process {"steps", "states"}
  features    {"mem", "recursion", "intervention", "nested"}: true/false, decides T1 or T2 for basic seeds
  number_rules (optional) {"constraints": ["p != q", ...] (with "constraints_note" when a constraint was added to rule
              out a degenerate draw), "min_relative_change": 0.2 or null,
              "source_answer": the key answer with the source's numbers, only when those are too big to enumerate,
              "source_answer_note": how it was computed,
              "order": [["passHw", ">", "passNoHw"], ["p[0]", "<", "q[0]"], ...]: pairs whose source order is kept
              (two probabilities of the same event under conditions that differ in one factor only),
              "differ_from_first": true for a second instance of the same size as the first: every number is drawn
              again, the whole set must not equal the first instance's, and the key answer must differ from the
              first instance's by at least 20% (2026-11-30); "min_change_from_first": null drops the last part for a
              fact list where no numbers can keep it together with the other rules, with "differ_from_first_note" saying why}
  source_extra (optional) more source material shown in the check against the source: [{"file": path under
              task1-textbook, "lines": [first, last] (optional), "why": ...}] or [{"title", "text", "why"}]
  labels      (optional) value names that contain digits (child network: "<5", "5-12"); the number checks skip them
  A "simplex" param may list "zero_at": positions that are 0 in the source and stay 0 (impossible values).
  bnlearn seeds get their fact list from bif.py, which also adds a "bnlearn" field (file, question, kept rows).
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

KINDS = {"probability", "probabilities", "simplex", "integer", "fixed"}
CHANGE_KINDS = {"scale", "renumber", "discretize", "truncate", "shrink", "other"}
KNOBS = {"compute": ("hidden_combinations", "evidence"), "nested": ("normalizations", "table_cells"),
         "process": ("steps", "states")}
FEATURES = ("mem", "recursion", "intervention", "nested")
PLACEHOLDER = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)(?:\[(\d+)\])?\}")


def problems(seed_id):
    """List of problems with the fact list of one seed (empty = fine)."""
    out = []
    f = C.load_facts(seed_id)
    s = C.seeds()[C.base_seed(seed_id)]
    a = C.assignments()[seed_id]
    for key in ("seed", "title", "category", "track", "params", "facts", "question", "return_spec", "query",
                "changes", "knobs", "features"):
        if key not in f:
            out.append("missing field %s" % key)
    if out:
        return out
    if f["seed"] != C.base_seed(seed_id) or f.get("instance", f["seed"]) != seed_id:
        out.append("seed is %s and instance %s, but the file is %s" % (f["seed"], f.get("instance", f["seed"]), seed_id))
    for key in ("category", "track"):
        if f[key] != s[key]:
            out.append("%s is %s but seeds.csv says %s" % (key, f[key], s[key]))
    if (f.get("target_tier") or "") != a["target_tier"]:
        out.append("target_tier is %r but assignments.csv says %r" % (f.get("target_tier"), a["target_tier"]))
    for name, p in f["params"].items():
        if p.get("kind") not in KINDS:
            out.append("param %s: unknown kind %r" % (name, p.get("kind")))
        if "original" not in p:
            out.append("param %s: no original value" % name)
        if p.get("zero_at") and (p.get("kind") != "simplex" or any(p["original"][i] != 0 for i in p["zero_at"])):
            out.append("param %s: zero_at must point at 0 entries of a simplex" % name)
        if p.get("kind") == "integer" and not ("min" in p and "max" in p):
            out.append("param %s: integer needs min and max" % name)
    ids = [x.get("id") for x in f["facts"]] + [f["question"].get("id")]
    if len(set(ids)) != len(ids):
        out.append("fact ids are not unique")
    used = set()
    texts = [x["text"] for x in f["facts"]] + [f["question"]["text"]]
    for t in texts:
        for m in PLACEHOLDER.finditer(t):
            used.add(m.group(1))
            if m.group(1) not in f["params"]:
                out.append("placeholder {%s} has no param" % m.group(1))
        stray = [n for n in C.numbers_in(C.strip_labels(PLACEHOLDER.sub("", t), f.get("labels"))) if n not in ("0", "1")]
        if stray:
            out.append("number(s) %s written directly in %r; use a param (kind fixed if it never changes)" % (stray, t[:60]))
    nr = f.get("number_rules") or {}
    for rule in nr.get("order", []):
        try:
            a, op, b = rule
            refs = []
            for ref in (a, b):
                name, _, rest = ref.partition("[")
                v = f["params"][name]["original"]
                refs.append(v[int(rest.rstrip("]"))] if rest else v)
            if op not in ("<", ">") or not (refs[0] < refs[1] if op == "<" else refs[0] > refs[1]):
                out.append("order rule %s does not hold for the source's numbers" % rule)
        except (KeyError, ValueError, IndexError, TypeError):
            out.append("order rule %s names an unknown param or entry" % (rule,))
    if nr.get("source_answer") is not None and not nr.get("source_answer_note"):
        out.append("number_rules.source_answer needs a source_answer_note saying how it was computed")
    if "PARAMS" in f["query"]:
        out.append("the query must not use PARAMS (it also runs on the tested models' programs); use placeholders")
    for m in PLACEHOLDER.finditer(f["query"]):
        if m.group(1) not in f["params"]:
            out.append("placeholder {%s} in the query has no param" % m.group(1))
    for name in f["params"]:
        if name not in used:
            out.append("param %s is not used in any fact" % name)
    for c in f["changes"]:
        if c.get("kind") not in CHANGE_KINDS or not c.get("what") or not c.get("why"):
            out.append("change %r needs kind (%s), what and why" % (c, "/".join(sorted(CHANGE_KINDS))))
    for k in KNOBS[f["category"]]:
        v = f["knobs"].get(k)
        if isinstance(v, str):
            for m in PLACEHOLDER.finditer(v):
                if m.group(1) not in f["params"]:
                    out.append("knobs.%s uses {%s}, which is not a param" % (k, m.group(1)))
            try:
                if C.knob_values(f, C.param_values(f, "original"))[k] < 1:
                    out.append("knobs.%s is below 1 with the source's numbers" % k)
            except Exception as e:
                out.append("knobs.%s cannot be computed: %s" % (k, e))
        elif isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
            out.append("knobs.%s must be a positive number (or an expression in the params) for category %s; an average "
                       "table size may be a decimal so that the product equals the summed table sizes" % (k, f["category"]))
    for k in FEATURES:
        if not isinstance(f["features"].get(k), bool):
            out.append("features.%s must be true or false" % k)
    if (f.get("bnlearn") or {}).get("question_rule", "").startswith("TEST ONLY"):
        out.append("the question was given by hand for a test; make it again with bif.py make (no --query)")
    out += number_problems(f)
    if not os.path.exists(os.path.join(C.REFERENCE, seed_id + ".wppl")):
        out.append("missing reference/%s.wppl" % seed_id)
    if not os.path.exists(os.path.join(C.VERIFY, seed_id + ".py")):
        out.append("missing verify/%s.py" % seed_id)
    return out


def number_problems(f):
    """Once numbers are chosen: do they keep every rule of draw_numbers.py? (an independent re-check)"""
    out = []
    cfg = C.config()["number_rules"]
    step, pmin, pmax = cfg["probability_grid"], cfg["probability_min"], cfg["probability_max"]
    vals = {}
    for name, p in f["params"].items():
        v = p.get("value")
        if p["kind"] == "fixed":
            vals[name] = p["original"]
            continue
        if v is None:
            return []                                   # not drawn yet
        vals[name] = v
        if p["kind"] == "integer":
            if not (p["min"] <= v <= p["max"]) or v == p["original"]:
                out.append("param %s: %s is outside [%s, %s] or equals the source" % (name, v, p["min"], p["max"]))
            continue
        src, new = (p["original"], v) if isinstance(v, list) else ([p["original"]], [v])
        if new == src:
            out.append("param %s equals the source's numbers" % name)
        zero = set(p.get("zero_at") or [])
        for i, (s, x) in enumerate(zip(src, new)):
            if i in zero:
                if x != 0:
                    out.append("param %s[%d] should stay 0" % (name, i))
                continue
            if not (pmin - 1e-9 <= x <= pmax + 1e-9) or abs(x / step - round(x / step)) > 1e-6 or abs(x - 0.5) < 1e-9:
                out.append("param %s[%d] = %s is off the grid, outside [%s, %s] or 0.5" % (name, i, x, pmin, pmax))
            if s is not None and abs(s - 0.5) > 1e-9 and (x > 0.5) != (s > 0.5):
                out.append("param %s[%d] = %s is on the other side of 0.5 than the source's %s" % (name, i, x, s))
        if p["kind"] == "simplex" and abs(sum(new) - 1) > 1e-9:
            out.append("param %s does not sum to 1" % name)
    if (f.get("number_rules") or {}).get("differ_from_first") and os.path.exists(C.fact_path(C.base_seed(f.get("instance", f["seed"])))):
        prev = C.param_values(C.load_facts(f["seed"]))
        if all(vals.get(n) == prev.get(n) for n, p in f["params"].items() if p["kind"] != "fixed"):
            out.append("every number equals the first instance's")
    import draw_numbers                                 # the fact list's own constraints, even when nothing was drawn
    why = draw_numbers.joint_rules(f, vals)
    if why:
        out.append(why)
    for a, op, b in (f.get("number_rules") or {}).get("order", []):
        def get(ref):
            name, _, rest = ref.partition("[")
            return vals[name][int(rest.rstrip("]"))] if rest else vals[name]
        if not (get(a) < get(b) if op == "<" else get(a) > get(b)):
            out.append("order rule %s %s %s is broken by the chosen numbers" % (a, op, b))
    return out


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("check", "show"):
        sys.exit(__doc__)
    ids = sys.argv[2:]
    if ids == ["all"]:
        ids = sorted(n[:-5] for n in os.listdir(C.FACTS) if n.endswith(".json"))
    if sys.argv[1] == "show":
        for sid in ids:
            print(C.render_facts(C.load_facts(sid), with_changes=True))
        return
    bad = 0
    for sid in ids:
        pr = problems(sid)
        bad += bool(pr)
        print("%s  %s" % (sid, "ok" if not pr else "PROBLEMS"))
        for p in pr:
            print("    - " + p)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
