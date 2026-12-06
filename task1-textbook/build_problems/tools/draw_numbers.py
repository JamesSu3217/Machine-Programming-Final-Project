"""Choose new numbers for a fact list (CONSTRUCTION_PLAN.md section 5, step 3). Rules only, fixed random seed.

usage (inside task1-textbook/):  python3 -I build_problems/tools/draw_numbers.py S07 [S08 ...] [--redo]

For every param whose value is still empty, numbers are drawn at random (random generator seeded with the
config's random_seed and the seed id) until all of these hold:
  - each probability lies on the grid 0.05, 0.10, ..., 0.95; "simplex" lists sum to 1 with every entry >= 0.05,
    except the entries listed in the param's "zero_at", which stay 0 (values impossible in the source);
    integers lie in their [min, max];
  - every changed number differs from the source's number;
  - no probability is exactly 0.5 (an easy symmetry), plus the fact list's own number_rules.constraints;
  - directions are kept (Yibo, 2026-11-23): every probability stays on the source's side of 0.5 (a source value of
    exactly 0.5 may go either way), and the pairs in number_rules.order keep the source's order strictly. Claude
    writes those pairs by one rule: two probabilities of the same event under conditions that differ in one factor
    only, whenever the source's two values differ by at least one grid step, 0.05 (closer values count as equal;
    bif.py writes the pairs for the bnlearn tables);
  - the key answer (the reference program's query with the new numbers) differs from the answer with the
    source's numbers by at least 20% (relative). Seeds that are scaled up skip this rule, because the scaled
    problem has no textbook original to be remembered; a fact list can also set min_relative_change itself.
    When the source's numbers are too big to enumerate, the fact list states the source's key answer
    (number_rules.source_answer, with source_answer_note saying how it was computed).
  - the key answer is not one a model could give without working the problem out (rule of 2026-12-04): no simple
    guess (0, 0.5, 1, the asked event's prior, a uniform guess, a well-known long-run value; see guesses.py) would
    be graded correct, that is, lie within max(0.0005, 2% of the key answer) of it. This holds for every problem,
    scaled seeds and second instances of another size included.
A second instance of the same size as the first (number_rules.differ_from_first, 77 x 2, 2026-11-30) draws all
its numbers again: the whole set must not equal the first instance's, and the key answer must also differ from the
first instance's by at least 20% (single numbers may repeat the first instance's). A second instance of another size keeps the numbers it shares with the first
(already filled in) and draws only the new ones.
Probability params linked by order rules are drawn as a group: in a random order, each number gets a random value
inside the range the rules still allow, and the ranges of the others are narrowed after each choice (the group
starts over when one range becomes empty, or when a param equals the source's number); a broken constraint or
answer rule draws everything again. The chosen values are written into the fact
list, with a short record under "numbers_log" (draws = rounds of the whole set; rejected_reasons counts both kinds).
"""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import guesses

SAFE = {"abs": abs, "min": min, "max": max, "sum": sum, "len": len, "round": round, "set": set}


def grid(cfg):
    step = cfg["probability_grid"]
    n0, n1 = round(cfg["probability_min"] / step), round(cfg["probability_max"] / step)
    return [round(k * step, 10) for k in range(n0, n1 + 1)]


EPS = 1e-9
PROB_KINDS = ("probability", "probabilities", "simplex")


def flat(v):
    return v if isinstance(v, list) else [v]


def side(src):
    """+1 if the source's probability is above 0.5, -1 if below, 0 if it is exactly 0.5, an impossible 0, or a number
    the scaled-up problem adds (no source number)."""
    if src is None or src == 0 or abs(src - 0.5) < EPS:
        return 0
    return 1 if src > 0.5 else -1


def entry_options(cfg, src, lo, hi):
    """Grid values allowed for one probability: strictly between lo and hi (from the order rules), on the source's
    side of 0.5 (Yibo, 2026-11-23), and never 0.5 itself."""
    s = side(src)
    return [g for g in grid(cfg) if g > lo + EPS and g < hi - EPS and abs(g - 0.5) > EPS
            and (s == 0 or (g > 0.5) == (s > 0))]


def draw(rng, p, cfg, bounds=None):
    """One random value for a param, or None when no value fits. bounds: {entry index: (lo, hi)}."""
    kind = p["kind"]
    if kind == "integer":
        return rng.randint(p["min"], p["max"])
    bounds = bounds or {}
    src = flat(p["original"])
    opts = [entry_options(cfg, s, *bounds.get(i, (-1.0, 2.0))) for i, s in enumerate(src)]
    if kind in ("probability", "probabilities"):
        if any(not o for o in opts):
            return None
        vals = [rng.choice(o) for o in opts]
        return vals[0] if kind == "probability" else vals
    if kind != "simplex":
        raise ValueError(kind)
    step = cfg["probability_grid"]
    zero_at = set(p.get("zero_at") or [])           # entries that are impossible in the source stay 0
    free = [i for i in range(len(src)) if i not in zero_at]
    units = {i: [round(g / step) for g in opts[i]] for i in free}
    if any(not units[i] for i in free):
        return None
    order = free[:]
    rng.shuffle(order)
    out, left = [0.0] * len(src), round(1 / step)
    for j, i in enumerate(order):               # fill the entries one by one so that the rest can still sum to 1
        rest = order[j + 1:]
        if not rest:
            if left not in units[i]:
                return None
            out[i] = round(left * step, 10)
            return out
        lo_rest, hi_rest = sum(min(units[r]) for r in rest), sum(max(units[r]) for r in rest)
        choices = [u for u in units[i] if lo_rest <= left - u <= hi_rest]
        if not choices:
            return None
        u = rng.choice(choices)
        out[i] = round(u * step, 10)
        left -= u


def parse_ref(ref):
    """"name" or "name[2]" -> (name, index or None)."""
    name, _, rest = ref.partition("[")
    return name, (int(rest.rstrip("]")) if rest else None)


def order_rules(f):
    """number_rules.order as a list of (smaller ref, larger ref): [a, "<", b] or [a, ">", b]."""
    out = []
    for a, op, b in (f.get("number_rules") or {}).get("order", []):
        out.append((parse_ref(a), parse_ref(b)) if op == "<" else (parse_ref(b), parse_ref(a)))
    return out


def entry(values, ref):
    v = values[ref[0]]
    return v[ref[1]] if ref[1] is not None else v


def components(todo, rules):
    """Groups of params that are linked by order rules (drawn together)."""
    parent = {n: n for n in todo}
    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for (a, _), (b, _) in rules:
        if a in parent and b in parent:
            parent[find(a)] = find(b)
    groups = {}
    for n in todo:
        groups.setdefault(find(n), []).append(n)
    return {n: groups[find(n)] for n in todo}


def draw_group(rng, f, group, values, fixed_known, rules, cfg, originals, reasons, restarts=500):
    """Draw the probability params of one group (params linked by order rules) in units of the grid step.

    Every entry starts with the range its own rules allow (inside [0.05, 0.95], on the source's side of 0.5,
    0 where zero_at says so). Then, in a random order, each entry still open gets a random value inside its range,
    and after each choice the ranges of the other entries are narrowed so that the order rules (smaller < larger)
    and the row sums (a simplex sums to 1) can still hold. If some range becomes empty, the group starts over.
    An integer param is drawn on its own (it never takes part in order rules)."""
    import math
    if len(group) == 1 and f["params"][group[0]]["kind"] == "integer":
        n = group[0]
        for _ in range(restarts):
            values[n] = draw(rng, f["params"][n], cfg)
            why = own_rules(n, f["params"][n], values[n], originals[n])
            if why is None:
                return True
            reasons[why] = reasons.get(why, 0) + 1
        return False
    step = cfg["probability_grid"]
    total = round(1 / step)
    u_min, u_max = round(cfg["probability_min"] / step), round(cfg["probability_max"] / step)
    half = total / 2.0
    var, lo0, hi0, sums, holes = {}, [], [], [], set()
    for n in group:
        p = f["params"][n]
        src = flat(p["original"])
        zero = set(p.get("zero_at") or [])
        ids = []
        for i, s in enumerate(src):
            var[(n, i)] = len(lo0)
            ids.append(len(lo0))
            if i in zero:
                lo0.append(0), hi0.append(0)
                continue
            lo, hi, sd = u_min, u_max, side(s)
            if sd > 0:
                lo = max(lo, math.floor(half) + 1)
            elif sd < 0:
                hi = min(hi, math.ceil(half) - 1)
            else:
                holes.add(len(lo0))                   # source exactly 0.5: any side, but never 0.5 itself
            lo0.append(lo), hi0.append(hi)
        if p["kind"] == "simplex":
            sums.append(ids)
    pairs = []
    for a, b in rules:
        ia, ib = var.get((a[0], a[1] or 0)), var.get((b[0], b[1] or 0))
        if ia is not None and ib is not None:
            pairs.append((ia, ib))
        elif ia is not None and b[0] in fixed_known:  # bound from a number that is not drawn here
            hi0[ia] = min(hi0[ia], math.floor(entry(values, b) / step - EPS))
        elif ib is not None and a[0] in fixed_known:
            lo0[ib] = max(lo0[ib], math.floor(entry(values, a) / step + EPS) + 1)

    def narrow(lo, hi):
        changed = True
        while changed:
            changed = False
            for a, b in pairs:
                if hi[a] > hi[b] - 1:
                    hi[a], changed = hi[b] - 1, True
                if lo[b] < lo[a] + 1:
                    lo[b], changed = lo[a] + 1, True
            for ids in sums:
                slo, shi = sum(lo[i] for i in ids), sum(hi[i] for i in ids)
                for i in ids:
                    nl, nh = max(lo[i], total - (shi - hi[i])), min(hi[i], total - (slo - lo[i]))
                    if (nl, nh) != (lo[i], hi[i]):
                        lo[i], hi[i], changed = nl, nh, True
            if any(lo[i] > hi[i] for i in range(len(lo))):
                return False
        return True

    for _ in range(restarts):
        lo, hi = lo0[:], hi0[:]
        if not narrow(lo, hi):
            reasons["no numbers can keep every order rule"] = reasons.get("no numbers can keep every order rule", 0) + 1
            return False
        order = list(range(len(lo)))
        rng.shuffle(order)
        ok = True
        for k in order:
            if lo[k] == hi[k]:
                continue
            choices = [u for u in range(lo[k], hi[k] + 1) if not (k in holes and u * 2 == total)]
            if not choices:
                ok = False
                break
            lo[k] = hi[k] = rng.choice(choices)
            if not narrow(lo, hi):
                ok = False
                break
        if ok and any(k in holes and lo[k] * 2 == total for k in range(len(lo))):
            ok = False
        if not ok:
            reasons["no room left by the order rules"] = reasons.get("no room left by the order rules", 0) + 1
            continue
        for n in group:
            p = f["params"][n]
            vals = [round(lo[var[(n, i)]] * step, 10) for i in range(len(flat(p["original"])))]
            values[n] = vals[0] if p["kind"] == "probability" else vals
        bad = [own_rules(n, f["params"][n], values[n], originals[n]) for n in group]
        bad = [b for b in bad if b]
        if not bad:
            return True
        for b in bad:
            reasons[b] = reasons.get(b, 0) + 1
    return False


def own_rules(name, p, value, original):
    """The rules that concern one param alone: it differs from the source and contains no 0.5."""
    if value == original:
        return "equals the source's number"
    if p["kind"] in ("probability", "probabilities", "simplex") and any(abs(x - 0.5) < 1e-12 for x in flat(value)):
        return "contains 0.5"
    return None


def joint_rules(f, values):
    """The rules that link several params (the fact list's own constraints)."""
    for expr in (f.get("number_rules") or {}).get("constraints", []):
        if not eval(expr, {"__builtins__": SAFE}, dict(values)):
            return "constraint failed: " + expr
    return None


def choose(seed_id, redo=False):
    f = C.load_facts(seed_id)
    cfg = C.config()["number_rules"]
    todo = [n for n, p in f["params"].items() if p["kind"] != "fixed" and (redo or p.get("value") is None)]
    if not todo:
        print("%s  all numbers already chosen (use --redo to draw again)" % seed_id)
        return True
    originals = C.param_values(f, "original")
    rule = (f.get("number_rules") or {}).get("min_relative_change", "default")
    min_change = (None if f["track"] == "hard_scaled" else cfg["min_relative_change"]) if rule == "default" else rule
    base = None
    given = (f.get("number_rules") or {}).get("source_answer")
    if min_change is not None and given is not None:
        base = float(given)            # the source's sizes are too big to enumerate; the fact list states the answer
    elif min_change is not None:
        r0 = C.run_reference(seed_id, originals, query=C.query_of(f, originals))
        if not r0["ok"]:
            sys.exit("%s  reference program fails with the source's numbers: %s %s" % (seed_id, r0["error_type"], r0["error"]))
        base = r0["query_value"]
    previous, first_answer = None, None
    if (f.get("number_rules") or {}).get("differ_from_first"):
        # a second instance of the same size as the first: every number is drawn again, the whole set must not be the
        # first instance's, and the key answer must differ from the first instance's by the same 20% (2026-11-30)
        first = C.base_seed(seed_id)
        previous = C.param_values(C.load_facts(first))
        first_answer = json.load(open(os.path.join(C.ANSWERS, first + ".json"), encoding="utf-8"))["answer"]
        if f["number_rules"].get("min_change_from_first", "default") is None:
            first_answer = None        # no numbers can keep this rule with the others (stated in differ_from_first_note)
    rng = random.Random(int(C.hkey(C.config()["random_seed"], "numbers", seed_id), 16))
    reasons = {}
    rules = order_rules(f)
    for (a, _), (b, _) in rules:
        if a not in f["params"] or b not in f["params"]:
            sys.exit("%s  number_rules.order names an unknown param" % seed_id)
    group_of = components(todo, rules)
    not_drawn = [n for n in f["params"] if n not in todo]
    for k in range(1, cfg["max_draws"] + 1):
        values = dict(originals)
        for n in not_drawn:
            if f["params"][n]["kind"] != "fixed":
                values[n] = f["params"][n]["value"]
        done = set()
        for n in f["params"]:
            if n in todo and n not in done:
                group = group_of[n]
                if not draw_group(rng, f, group, values, not_drawn, rules, cfg, originals, reasons):
                    print("%s  no values found for %s that keep every rule; reasons: %s" % (seed_id, ", ".join(group[:6]), reasons))
                    return False
                done.update(group)
        why = joint_rules(f, values)
        if why is None and previous is not None and all(values[n] == previous[n] for n in todo):
            why = "same numbers as the first instance"
        if why is None and first_answer is not None:
            r = C.run_reference(seed_id, values, query=C.query_of(f, values))
            if not r["ok"]:
                why = "reference fails: %s" % r["error"]
            else:
                denom = abs(first_answer) if abs(first_answer) > 1e-12 else 1.0
                if abs(r["query_value"] - first_answer) / denom < cfg["min_relative_change"]:
                    why = "answer changes by less than %.0f%% from the first instance's" % (100 * cfg["min_relative_change"])
        if why is None and min_change is not None:
            r = C.run_reference(seed_id, values, query=C.query_of(f, values))
            if not r["ok"]:
                why = "reference fails: %s" % r["error"]
            else:
                denom = abs(base) if abs(base) > 1e-12 else 1.0
                change = abs(r["query_value"] - base) / denom
                if change < min_change:
                    why = "answer changes by only %.0f%%" % (100 * change)
        if why is None:
            # the simple-guess rule (2026-12-04) holds for every problem, so the answer is always computed here
            r = C.run_reference(seed_id, values, query=C.query_of(f, values))
            if not r["ok"]:
                why = "reference fails: %s" % r["error"]
            else:
                why = guesses.rule_failure(seed_id, f, values, r["query_value"], r["dist"])
        if why is None:
            for n in todo:
                f["params"][n]["value"] = values[n]
            new_ans = r["query_value"]
            f["numbers_log"] = {"time": C.now(), "draws": k, "min_relative_change": min_change, "order_rules": len(rules),
                                "answer_with_source_numbers": base, "answer_with_new_numbers": new_ans,
                                "answer_of_first_instance": first_answer, "simple_guess_rule": True,
                                "rejected_reasons": reasons}
            C.save_facts(seed_id, f)
            chosen = {n: values[n] for n in todo} if len(todo) <= 6 else "%d params" % len(todo)
            print("%s  chose %s after %d draw(s)%s" % (seed_id, chosen, k,
                  ("; answer %.6g -> %.6g" % (base, new_ans)) if base is not None else "; answer %.6g" % new_ans))
            return True
        reasons[why.split(":")[0]] = reasons.get(why.split(":")[0], 0) + 1
    print("%s  no numbers found in %d draws; reasons: %s" % (seed_id, cfg["max_draws"], reasons))
    return False


def main():
    ids = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not ids:
        sys.exit(__doc__)
    ok = all([choose(sid, redo="--redo" in sys.argv) for sid in ids])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
