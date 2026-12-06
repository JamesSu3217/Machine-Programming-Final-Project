"""bnlearn seeds: turn a network file (.bif) into a fact list, a WebPPL reference program and a Python check.

usage (inside task1-textbook/):
  python3 -I build_problems/tools/bif.py info S44
  python3 -I build_problems/tools/bif.py make S44 [--force]
  python3 -I build_problems/tools/bif.py make S44-2           # second instance (see SECOND_RULE)
  python3 -I build_problems/tools/bif.py make S44 --query PKC=HIGH --evidence Akt=HIGH,Jnk=LOW [--force]   # tests only

info: size of the network (variables, numbers, starting causes = nodes without parents, end nodes = nodes
  without children) and, for each starting cause, the size of the problem that observes all end nodes.
make: writes facts/<seed>.json, reference/<seed>.wppl and verify/<seed>.py.
  The question follows the rule Yibo chose on 2026-11-23: every end node is observed, and the problem asks for the
  probability of one value of one starting cause (the classic use of these networks: from observed results back
  to a cause). Which cause, which value of it, and the observed value of each end node are drawn with the fixed
  random seed of config.json; observed values that are impossible together are drawn again. When observing every
  end node would take more than 2^22 enumeration paths (the limit of T4 in PLAN.md; insurance and alarm), the
  network is cut by the rule Yibo chose on 2026-11-28: the end nodes are put in an order drawn with the same seed,
  the asked variable's descendants first, and observed one by one; one whose observation would pass 2^22 paths
  is skipped and the next one is tried. The
  network and its tables are not changed, so the answer is the exact answer of the source network given those
  observations.
  --query/--evidence give the question by hand, for tests only: the fact list is then marked "TEST ONLY" and
  facts.py check refuses it.
  Observations that cannot change the answer are not made (Yibo, 2026-12-04): an end node is observed only when it
  is d-connected to the asked variable given the other observations (whatever value it is seen to take, the answer
  would otherwise stay the same, as for S44's Jnk, P38 and Akt, which lie in another part of the network). For a hard
  seed, when the drawn starting cause cannot reach the T3/T4 line this way, the cause is drawn again (another random
  stream) among the starting causes that can; when none can (sachs), the one with the largest problem is taken.
  The problem keeps only the variables the question depends on: the asked and observed variables and all their
  ancestors. Dropping the others does not change the answer, and the dropped ones are listed in the fact
  list's changes.
Problem text: the writer writes everything except the probability tables, and puts a line [TABLES] where they
belong; story.py replaces that line with the tables, written by tables_text() below from the fact list (Yibo,
2026-11-23), so no table number is copied by a model.

Numbers: each row of each table becomes one param. A row with a 1 in it (a fixed logical rule, like "either" in
asia) is kind "fixed"; a row with some 0s keeps those 0s ("zero_at") and draw_numbers.py redraws only the other
entries; every other row is redrawn in full, keeping each probability on its side of 0.5 and, for two rows whose
conditions differ in one parent only, the source's order of each value's probability (number_rules.order). The verify file solves the problem by variable elimination in
fractions (bn_exact.py); the WebPPL program samples the variables in order and scores the observed ones.
"""
import json, os, random, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import bn_exact as B


MAX_PATHS = 2 ** 22          # exact enumeration limit of T4 (PLAN.md section 3)
RULE = ("every end node (no children) that can change the answer is observed and the problem asks for one value of one "
        "starting cause (no parents); the cause, its value and the observed values are drawn with random seed %s "
        "(bif.py, rule chosen by Yibo on 2026-11-23; end nodes that cannot change the answer are left out since "
        "2026-12-04)")
CUT_RULE = ("the problem asks for one value of one starting cause (no parents), drawn with random seed %s; the network "
            "is too big to observe every end node (no children), so the end nodes are put in an order drawn with the "
            "same seed, the asked variable's descendants first, and observed one by one, skipping any whose observation "
            "would make the problem need more than 2^22 enumeration paths, or that cannot change the answer; the observed "
            "values are drawn with the same seed (bif.py, rules chosen by Yibo on 2026-11-23, 2026-11-28 and 2026-12-04)")

REDRAW_RULE = ("; the starting cause first drawn, %s, cannot reach the T3/T4 line (%d) with the end nodes that can change "
               "its answer (at most %d), so the cause is drawn again among those that can (%s) (Yibo, 2026-12-04)")
LARGEST_RULE = ("; no starting cause can reach the T3/T4 line (%d) with the end nodes that can change its answer (%s), "
                "so the one with the largest problem is asked about (Yibo, 2026-12-04)")


def network(seed_id):
    s = C.seeds()[C.base_seed(seed_id)]
    if s["source"] != "bnlearn":
        sys.exit("%s is not a bnlearn seed" % seed_id)
    return s, B.parse_bif(os.path.join(C.ROOT, s["file"]))


def card(net, nodes):
    n = 1
    for v in nodes:
        n *= len(net["values"][v])
    return n


def children(net, v):
    return [c for c in net["order"] if v in net["parents"][c]]


def roots(net):
    return [v for v in net["order"] if not net["parents"][v]]


def leaves(net):
    return [v for v in net["order"] if not children(net, v)]


def d_connected(net, x, given):
    """The variables d-connected to x given the observed set (reachability as in Koller & Friedman, algorithm 3.1)."""
    given = set(given)
    anc, todo = set(), list(given)
    while todo:
        y = todo.pop()
        if y not in anc:
            anc.add(y)
            todo += net["parents"][y]
    out, seen, todo = set(), set(), [(x, "up")]
    while todo:
        y, d = todo.pop()
        if (y, d) in seen:
            continue
        seen.add((y, d))
        if y not in given:
            out.add(y)
        if d == "up" and y not in given:
            todo += [(p, "up") for p in net["parents"][y]] + [(c, "down") for c in children(net, y)]
        elif d == "down":
            if y not in given:
                todo += [(c, "down") for c in children(net, y)]
            if y in anc:
                todo += [(p, "up") for p in net["parents"][y]]
    return out


def useful(net, query, observed):
    """The observed variables that can change the answer: each must be d-connected to the asked variable given the
    others (Yibo, 2026-12-04). Dropping one that is not leaves the answer exactly the same."""
    obs = list(observed)
    changed = True
    while changed:
        changed = False
        for e in list(obs):
            if e not in d_connected(net, query, [x for x in obs if x != e]):
                obs.remove(e)
                changed = True
    return obs


def sizes(net, query, evidence):
    keep = B.ancestors(net, [query] + list(evidence))
    hidden = [v for v in keep if v != query and v not in evidence]
    return keep, card(net, hidden)


def info(seed_id):
    s, net = network(seed_id)
    nums = sum(len(r) for v in net["order"] for r in net["probs"][v])
    print("%s  %s: %d variables, %d table rows, %d numbers, all combinations %.3g" % (
        seed_id, s["file"], len(net["order"]), sum(len(net["rows"][v]) for v in net["order"]), nums,
        card(net, net["order"])))
    print("  starting causes (no parents): %s" % ", ".join(roots(net)))
    print("  end nodes (no children): %s" % ", ".join(leaves(net)))
    for r in roots(net):
        keep, hid = sizes(net, r, leaves(net))
        print("  ask about %s, observe every end node: %d variables in the problem, hidden combinations %d, "
              "hand computation %d" % (r, len(keep), hid, hid * len(leaves(net))))


def descendants(net, v):
    out, todo = set(), [v]
    while todo:
        for c in children(net, todo.pop()):
            if c not in out:
                out.add(c)
                todo.append(c)
    return out


def observed_leaves(seed_id, net, query):
    """(end nodes to observe, cut?): every end node; or, when that needs more than MAX_PATHS enumeration paths
    (insurance, alarm), the cut rule Yibo chose on 2026-11-28: the end nodes in an order drawn with the fixed seed,
    the asked variable's descendants first, added one by one; one that would pass MAX_PATHS is skipped and the next
    is tried."""
    every = leaves(net)
    nq = len(net["values"][query])
    use = useful(net, query, every)          # end nodes that cannot change the answer are not observed (2026-12-04)
    if sizes(net, query, use)[1] * nq <= MAX_PATHS:
        return use, False
    rng = random.Random(int(C.hkey(C.config()["random_seed"], "bif-cut", seed_id), 16))
    order = every[:]
    rng.shuffle(order)
    below = descendants(net, query)
    order = [v for v in order if v in below] + [v for v in order if v not in below]
    chosen = add_in_order(net, query, order, lambda cand: sizes(net, query, cand)[1] * nq <= MAX_PATHS)
    return [v for v in every if v in chosen], True      # empty when no useful end node fits (checked by the caller)


def add_in_order(net, query, order, fits):
    """End nodes added one by one in the given order: one that cannot change the answer, or whose observation would
    break fits(), is skipped (Yibo, 2026-11-28 and 2026-12-04). Observing an end node can only open paths, so a node
    skipped as useless may become useful after a later one; the pass is repeated until nothing more is added."""
    chosen, changed = [], True
    while changed:
        changed = False
        for v in order:
            if v in chosen:
                continue
            cand = chosen + [v]
            if v in useful(net, query, cand) and fits(cand):
                chosen = cand
                changed = True
    return chosen


def hand_size(seed_id, net, query):
    """Hand computation of the first-instance problem that asks about this starting cause."""
    observed, _ = observed_leaves(seed_id, net, query)
    return sizes(net, query, observed)[1] * len(observed)


def rule_question(seed_id, net):
    """(query, query value, evidence, rule text) by the rule (see the module text)."""
    seed = C.config()["random_seed"]
    rng = random.Random(int(C.hkey(seed, "bif-question", seed_id), 16))
    query = rng.choice(roots(net))
    qval = rng.choice(net["values"][query])
    extra = ""
    s = C.seeds()[C.base_seed(seed_id)]
    if s["track"].startswith("hard"):
        line = C.config()["t4_line"][s["category"]]
        hand = {r: hand_size(seed_id, net, r) for r in roots(net)}
        if hand[query] < line:
            first = query
            able = [r for r in roots(net) if hand[r] >= line]
            if able:
                rng = random.Random(int(C.hkey(seed, "bif-question-redraw", seed_id), 16))
                query = rng.choice(able)
                qval = rng.choice(net["values"][query])
                extra = REDRAW_RULE % (first, line, hand[first], ", ".join(able))
            else:
                query = max(roots(net), key=lambda r: hand[r])       # ties: the first in the network's order
                rng = random.Random(int(C.hkey(seed, "bif-question-redraw", seed_id), 16))
                qval = rng.choice(net["values"][query])
                extra = LARGEST_RULE % (line, ", ".join("%s %d" % (r, hand[r]) for r in roots(net)))
    observed, cut = observed_leaves(seed_id, net, query)    # for networks that need no cut, the draws are as before
    if not observed:
        sys.exit("%s  no end node that can change the answer fits within %d enumeration paths" % (seed_id, MAX_PATHS))
    for _ in range(1000):
        evidence = {v: rng.choice(net["values"][v]) for v in observed}
        try:
            B.solve(net, net["probs"], query, evidence)         # impossible observations divide by zero
        except ZeroDivisionError:
            continue
        keep, hidden = sizes(net, query, evidence)
        paths = hidden * len(net["values"][query])
        if paths > MAX_PATHS:
            sys.exit("%s  the problem needs %.3g enumeration paths (limit %d)" % (seed_id, paths, MAX_PATHS))
        return query, qval, evidence, (CUT_RULE if cut else RULE) % seed + extra
    sys.exit("%s  no possible combination of observed values found" % seed_id)


SECOND_RULE = ("second instance (77 x 2, Yibo 2026-11-30): the same asked variable and value as the first instance; "
               "the end nodes (no children) are put in an order drawn with random seed %s, the asked variable's "
               "descendants first, and observed one by one, skipping any whose observation would bring the hand "
               "computation (hidden combinations x observed variables) to the T3/T4 line (%d) or above, or that cannot "
               "change the answer (2026-12-04); an end node the first instance also observed keeps its observed value, "
               "the others are drawn with the same seed; at least one observed end node must be able to change the "
               "answer, otherwise the size cannot go down and the second instance keeps the first instance's size with "
               "all numbers drawn again")


def second_question(iid, net):
    """(query, query value, evidence, rule text) for the second instance of a bnlearn hard seed whose first instance
    is T4: the same question, fewer observed end nodes, so that the problem falls below the T3/T4 line."""
    first = C.load_facts(C.base_seed(iid))["bnlearn"]
    if C.assignments()[iid]["target_tier"] != "T3":
        sys.exit("%s  only second instances that go down to T3 are written by this rule" % iid)
    seed = C.config()["random_seed"]
    line = C.config()["t4_line"][C.seeds()[C.base_seed(iid)]["category"]]
    query, qval = first["query"], first["query_value"]
    rng = random.Random(int(C.hkey(seed, "bif-cut", iid), 16))
    every = leaves(net)
    order = every[:]
    rng.shuffle(order)
    below = descendants(net, query)
    order = [v for v in order if v in below] + [v for v in order if v not in below]
    chosen = add_in_order(net, query, order, lambda cand: sizes(net, query, cand)[1] * len(cand) < line)
    if not chosen:
        # with no observation that can change the answer, the answer is the asked variable's own table entry; then the
        # size cannot go down, and the second instance keeps the size (instance2.py --redraw)
        sys.exit("%s  no end node that can change the answer can be observed under the T3/T4 line: the size cannot go "
                 "down; make the second instance with instance2.py copy %s --redraw" % (iid, C.base_seed(iid)))
    observed = [v for v in every if v in chosen]
    rng = random.Random(int(C.hkey(seed, "bif-question", iid), 16))
    for _ in range(1000):
        evidence = {v: first["evidence"][v] if v in first["evidence"] else rng.choice(net["values"][v]) for v in observed}
        try:
            B.solve(net, net["probs"], query, evidence)
        except ZeroDivisionError:
            continue
        return query, qval, evidence, SECOND_RULE % (seed, line)
    sys.exit("%s  no possible combination of observed values found" % iid)


def tables_text(f):
    """The probability tables of a bnlearn fact list as Markdown tables, numbers filled in. This is what story.py
    puts in place of the writer's [TABLES] line."""
    net, values = f["bnlearn"]["structure"], C.param_values(f)
    out = ["In each table below, a row gives the probabilities of the variable's values for one combination of "
           "the values of the variables it depends on directly."]
    for v in f["bnlearn"]["kept"]:
        pars = net["parents"][v]
        dep = "it depends on no other variable" if not pars else "it depends on %s" % listing(pars)
        head = pars + ["%s = %s" % (v, x) for x in net["values"][v]]
        out += ["", "Probabilities for %s (%s):" % (v, dep), "",
                "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        for row, name in zip(net["rows"][v], f["bnlearn"]["rows"][v]):
            out.append("| " + " | ".join(list(row) + [C.fmt_number(x) for x in values[name]]) + " |")
    return "\n".join(out)


# ------------------------------------------------------------------ writing the files

def ident(text):
    return re.sub(r"\W", "_", text)


def row_params(net, nodes):
    """{node: [param name per row]} and the params dict (kind, original, zero_at)."""
    names, params = {}, {}
    for v in nodes:
        names[v] = []
        for k, (row, ps) in enumerate(zip(net["rows"][v], net["probs"][v]), 1):
            name = ident(v) if not row else "%s_%d" % (ident(v), k)
            names[v].append(name)
            if any(p == 1 for p in ps):
                params[name] = {"kind": "fixed", "original": ps}
            elif any(p == 0 for p in ps):
                params[name] = {"kind": "simplex", "original": ps, "zero_at": [i for i, p in enumerate(ps) if p == 0]}
            else:
                params[name] = {"kind": "simplex", "original": ps}
    if len(params) != sum(len(x) for x in names.values()):
        sys.exit("param names collide")
    return names, params


def order_pairs(sub, names, params):
    """The order rules for draw_numbers.py (Yibo, 2026-11-23): for each variable and each of its values, two rows of
    its table whose conditions differ in one parent only keep the source's order of that value's probability,
    whenever the two source numbers differ by at least one grid step (0.05): closer numbers count as equal, since
    on the 0.05 grid they are the same number. Fixed rows and impossible (0) entries are left out."""
    import itertools
    out = []
    for v in sub["order"]:
        rows = sub["rows"][v]
        for a, b in itertools.combinations(range(len(rows)), 2):
            if sum(x != y for x, y in zip(rows[a], rows[b])) != 1:
                continue
            na, nb = names[v][a], names[v][b]
            if params[na]["kind"] == "fixed" or params[nb]["kind"] == "fixed":
                continue
            pa, pb = params[na]["original"], params[nb]["original"]
            for i in range(len(pa)):
                if pa[i] == 0 or pb[i] == 0 or abs(pa[i] - pb[i]) < C.config()["number_rules"]["probability_grid"] - 1e-9:
                    continue
                out.append(["%s[%d]" % (na, i), "<" if pa[i] < pb[i] else ">", "%s[%d]" % (nb, i)])
    return out


def quote(value):
    """Value labels that are not plain words are written in double quotes (child has values like <5 and 5-12)."""
    return value if re.fullmatch(r"[A-Za-z_]\w*", value) else '"%s"' % value


def listing(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def make_facts(seed_id, s, net, sub, names, params, query, qval, evidence, dropped, question_rule):
    a = C.assignments()[seed_id]
    facts = []
    n = 0

    def add(text, **extra):
        nonlocal n
        n += 1
        facts.append(dict({"id": "F%d" % n, "text": text}, **extra))

    add("The problem is about these variables: %s. Each variable takes exactly one of its listed values." % (
        ", ".join(sub["order"])))
    for v in sub["order"]:
        vals = listing([quote(x) for x in sub["values"][v]])
        pars = sub["parents"][v]
        dep = ("its probabilities do not depend on any other variable" if not pars else
               "its probabilities depend directly on %s, and on nothing else" % listing(pars))
        add("%s takes one of the values %s; %s." % (v, vals, dep))
    add("The variables take their values one at a time, each after the variables it depends on directly: each takes "
        "its value with the probabilities listed below for the values those variables took, independently of how "
        "every other variable's value came about.")
    for v in sub["order"]:
        for row, name in zip(sub["rows"][v], names[v]):
            cond = "" if not row else "If %s, then " % listing(["%s is %s" % (p, quote(x)) for p, x in zip(sub["parents"][v], row)])
            parts = ["%s with probability {%s[%d]}" % (quote(x), name, i) for i, x in enumerate(sub["values"][v])]
            add("%s%s is %s." % (cond, v, listing(parts)), table=v)   # no capital letter: it would rename the variable
    add("It is observed that %s." % listing(["%s is %s" % (e, quote(x)) for e, x in evidence.items()]))
    labels = sorted({x for v in sub["order"] for x in sub["values"][v] if C.numbers_in(x)})
    question = "Given these observations, what is the probability that %s is %s?" % (query, quote(qval))
    vals = ", ".join(json.dumps(x) for x in sub["values"][query])
    keep, hidden = sizes(net, query, evidence)
    zero_rows = [n_ for n_, p in params.items() if p.get("zero_at")]
    fixed_rows = [n_ for n_, p in params.items() if p["kind"] == "fixed"]
    changes = [{"kind": "renumber",
                "what": "every probability in the tables is replaced by a new one"
                        + ("; rows that state a fixed rule (one value has probability 1) are kept: %s" % ", ".join(fixed_rows) if fixed_rows else "")
                        + ("; values that are impossible in the source (probability 0) stay impossible: %s" % ", ".join(zero_rows) if zero_rows else ""),
                "why": "numbers are always replaced (CONSTRUCTION_PLAN.md section 5, step 3); fixed rules and "
                       "impossible values are part of the network's structure, not its numbers"},
               {"kind": "other",
                "what": "the source is a network without a question; the question asks about %s given observed values of %s" % (
                    query, listing(list(evidence))),
                "why": "the observed variables, their values, the variable asked about and the value whose probability "
                       "is asked are chosen by a fixed rule, not by hand (%s)" % question_rule}]
    if dropped:
        changes.append({"kind": "truncate",
                        "what": "only the variables the question depends on are kept (the asked and observed variables "
                                "and their ancestors); left out: %s" % ", ".join(dropped),
                        "why": "variables that are neither observed, asked about, nor ancestors of these do not change "
                               "the answer; leaving them out keeps the problem small enough to compute exactly"})
    out = {"seed": C.base_seed(seed_id), "title": "%s network (bnlearn)" % s["heading"] if s.get("heading") else "%s network" % C.base_seed(seed_id),
           "category": s["category"], "track": s["track"], "target_tier": a["target_tier"],
           "params": params, "number_rules": {"order": order_pairs(sub, names, params)}, "facts": facts,
           "question": {"id": "Q", "text": question},
           "return_spec": "the value of %s: one of the strings %s" % (query, vals),
           "query": "function(v) { return v === %s ? 1 : 0; }" % json.dumps(qval),
           "changes": changes,
           "knobs": {"hidden_combinations": hidden, "evidence": len(evidence)},
           "features": {"mem": False, "recursion": False, "intervention": False, "nested": False},
           "bnlearn": {"file": s["file"], "question_rule": question_rule, "query": query, "query_value": qval, "evidence": evidence,
                       "kept": sub["order"], "dropped": dropped, "rows": names,
                       "structure": {k: sub[k] for k in ("values", "parents", "rows")}}}
    if labels:
        out["labels"] = labels
    return out


def make_reference(seed_id, s, sub, names, query, evidence):
    lines = ["// %s %s: generated by build_problems/tools/bif.py from %s." % (seed_id, s["cand_id"], s["file"]),
             "// Numbers come from PARAMS (written in front of this file by the tools). Variables are sampled",
             "// parents first; an observed variable is not sampled but scored with the probability of its observed value.",
             "var model = function() {"]
    for v in sub["order"]:
        vs = json.dumps(sub["values"][v])
        pars = sub["parents"][v]
        if not pars:
            ps = "PARAMS.%s" % names[v][0]
        else:
            table = ", ".join("%s: PARAMS.%s" % (json.dumps("|".join(r)), n) for r, n in zip(sub["rows"][v], names[v]))
            ps = "{%s}[[%s].join('|')]" % (table, ", ".join(ident(p) for p in pars))
        if v in evidence:
            lines.append("  factor(Categorical({ps: %s, vs: %s}).score(%s));" % (ps, vs, json.dumps(evidence[v])))
            lines.append("  var %s = %s;" % (ident(v), json.dumps(evidence[v])))
        else:
            lines.append("  var %s = categorical({ps: %s, vs: %s});" % (ident(v), ps, vs))
    lines += ["  return %s;" % ident(query), "};", ""]
    return "\n".join(lines)


def make_verify(seed_id, s, sub, names, query, evidence):
    net = {k: sub[k] for k in ("order", "values", "parents", "rows")}
    return '''"""%s %s: exact answer by variable elimination in fractions (generated by bif.py; see bn_exact.py).
It shares only the network description with the WebPPL program, not its code."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import bn_exact

NET = json.loads(%r)
ROWS = json.loads(%r)
QUERY = %r
EVIDENCE = json.loads(%r)


def solve(params):
    net = dict(NET, probs=None)
    tables = {v: [params[name] for name in ROWS[v]] for v in NET["order"]}
    dist = bn_exact.solve(net, tables, QUERY, EVIDENCE)
    return {json.dumps(v): p for v, p in dist.items()}
''' % (seed_id, s["cand_id"], json.dumps(net), json.dumps(names), query, json.dumps(evidence))


def parse_pairs(text):
    out = {}
    for part in (text or "").split(","):
        if part.strip():
            k, _, v = part.partition("=")
            out[k.strip()] = v.strip()
    return out


def make(seed_id, query_arg=None, evidence_arg=None, force=False):
    s, net = network(seed_id)
    if query_arg is None and C.instance_no(seed_id) > 1:
        query, qval, evidence, question_rule = second_question(seed_id, net)
    elif query_arg is None:
        query, qval, evidence, question_rule = rule_question(seed_id, net)
    else:
        q = parse_pairs(query_arg)
        if len(q) != 1:
            sys.exit("--query needs exactly one VARIABLE=VALUE")
        (query, qval), = q.items()
        evidence = parse_pairs(evidence_arg)
        question_rule = "TEST ONLY: question given by hand on the command line"
    for v, x in [(query, qval)] + list(evidence.items()):
        if v not in net["values"] or x not in net["values"][v]:
            sys.exit("%s=%s is not a variable and value of this network" % (v, x))
    if query in evidence:
        sys.exit("the variable asked about cannot be observed")
    for path in (C.fact_path(seed_id), os.path.join(C.REFERENCE, seed_id + ".wppl"), os.path.join(C.VERIFY, seed_id + ".py")):
        if os.path.exists(path) and not force:
            sys.exit("%s exists (use --force to write it again)" % os.path.relpath(path, C.ROOT))
    keep, hidden = sizes(net, query, evidence)
    sub = B.restrict(net, keep)
    dropped = [v for v in net["order"] if v not in keep]
    names, params = row_params(sub, sub["order"])
    dist = B.solve(net, net["probs"], query, evidence)          # with the source's numbers: the observation must be possible
    facts = make_facts(seed_id, s, net, sub, names, params, query, qval, evidence, dropped, question_rule)
    if C.instance_no(seed_id) > 1:
        # keep the numbers the first instance already chose for the same table rows; only new rows are drawn, and,
        # as for scaled seeds, without the 20% rule (the smaller question is not the first instance's question)
        first = C.load_facts(C.base_seed(seed_id))
        facts = dict({"seed": facts["seed"], "instance": seed_id}, **{k: v for k, v in facts.items() if k != "seed"})
        kept = 0
        for name, p in facts["params"].items():
            q = first["params"].get(name)
            if q is not None and q["original"] == p["original"] and q.get("value") is not None and p["kind"] != "fixed":
                p["value"] = q["value"]
                kept += 1
        facts["number_rules"]["min_relative_change"] = None
        facts["changes"].append({
            "kind": "shrink",
            "what": "fewer end nodes are observed than in the first instance (%d of %d)" % (len(evidence), len(first["bnlearn"]["evidence"])),
            "why": "this is the seed's second instance, which must fall on the other side of the T3/T4 line (hand computation "
                   "below %d) by a fixed rule (%s); numbers of table rows the first instance also has are kept (%d rows)" % (
                       C.config()["t4_line"][s["category"]], question_rule, kept)})
    os.makedirs(C.FACTS, exist_ok=True)
    os.makedirs(C.REFERENCE, exist_ok=True)
    os.makedirs(C.VERIFY, exist_ok=True)
    C.save_facts(seed_id, facts)
    open(os.path.join(C.REFERENCE, seed_id + ".wppl"), "w", encoding="utf-8").write(make_reference(seed_id, s, sub, names, query, evidence))
    open(os.path.join(C.VERIFY, seed_id + ".py"), "w", encoding="utf-8").write(make_verify(seed_id, s, sub, names, query, evidence))
    print("%s  wrote fact list (%d facts, %d params), reference and verify; %d of %d variables kept; hidden "
          "combinations %d x %d observed = hand computation %d; answer with the source's numbers P(%s=%s) = %.6g" % (
              seed_id, len(facts["facts"]), len(params), len(keep), len(net["order"]), hidden, len(evidence),
              hidden * len(evidence), query, qval, float(dist[qval])))
    r = C.run_reference(seed_id, C.param_values(facts, "original"), query=facts["query"])
    if not r["ok"]:
        sys.exit("%s  the reference program fails with the source's numbers: %s %s" % (seed_id, r["error_type"], r["error"]))
    tv = 0.5 * sum(abs(float(dist[x]) - r["dist"].get(json.dumps(x), 0.0)) for x in dist)
    print("%s  WebPPL with the source's numbers agrees with the exact solution: %s (difference %.2g)" % (
        seed_id, "yes" if tv < 1e-9 else "NO", tv))
    return tv < 1e-9


def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] not in ("info", "make"):
        sys.exit(__doc__)
    if args[0] == "info":
        for sid in args[1:]:
            info(sid)
        return
    opts = {}
    for i, a in enumerate(args):
        if a in ("--query", "--evidence") and i + 1 < len(args):
            opts[a] = args[i + 1]
    ok = make(args[1], opts.get("--query"), opts.get("--evidence"), force="--force" in args)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
