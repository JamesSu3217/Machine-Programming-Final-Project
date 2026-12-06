"""Post-freeze correction of 12/05 (Yibo): 16 reference programs returned internal names (letters, bag1, x, ...)
instead of the names the problem text asks for in its return_spec, so every WebPPL program that followed the
problem text was graded format_mismatch or wrong_distribution. This changes only how the result is named: each
reference now returns the problem text's names, the query reads those names, and truth.json's distribution keys
follow. The probabilities and every key answer stay the same (checked below before anything is written).

usage (inside task1-textbook/):  python3 -I build_problems/tools/fix_names_1205.py [--write]
Without --write it only runs the corrected references and checks them. With --write it first copies the frozen
files to build_problems/problem_set_frozen_1204/ (once), then writes the corrected problem_set files.
Record: docs/EXPERIMENTS.md section 10, build_problems/problem_set/FROZEN.txt, docs/CONSTRUCTION_PLAN.md section 10.
"""
import hashlib
import json
import os
import shutil
import stat
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "pilot"))
import grader  # noqa: E402

PS = os.path.join(ROOT, "build_problems", "problem_set")
BACKUP = os.path.join(ROOT, "build_problems", "problem_set_frozen_1204")
NAMES_NOTE = "// the names the problem text uses; the result must use them (corrected 12/05, see FROZEN.txt)\n"


def names_line(m):
    return "var NAMES = " + json.dumps(m, separators=(", ", ": ")) + ";   " + NAMES_NOTE


def before_model(m):
    """Insert the NAMES table just before `var model = function() {`."""
    return ("var model = function() {", names_line(m) + "var model = function() {")


S20 = {"A": "Anna", "B": "Ben", "C": "Cara", "D": "Dan", "E": "Ella", "F": "Finn", "G": "Gina", "H": "Hugo"}
S20_2 = {"A": "Copper", "B": "Silver", "C": "Gold", "D": "Bronze", "E": "Nickel", "F": "Platinum", "G": "Brass", "H": "Tin"}
S36 = {"A": "Anchor", "B": "Barrel", "C": "Cellar", "D": "Distillery", "E": "Elm"}
S36_2 = {"A": "Anchor", "B": "Beacon", "C": "Cedar", "D": "Driftwood", "E": "Elm"}
S45_2 = dict(zip("KLMNPQRSTUVWXYZ", ["Alder", "Birch", "Cedar", "Dogwood", "Elm", "Fir", "Grove", "Hazel", "Ivy",
                                     "Juniper", "Laurel", "Maple", "Oak", "Pine", "Willow"]))
S57 = {"A": "Alpha", "B": "Beta", "C": "Gamma", "D": "Delta", "E": "Epsilon"}
S71 = {"A": "Apple Inn", "B": "Harbor House", "C": "Bella Vista", "D": "Dragon Gate", "E": "East Pier"}
S71_2 = {"A": "The Compass", "B": "The Beacon", "C": "The Anchor", "D": "The Driftwood", "E": "The Ember"}
S75_2 = {"A": "Alpha", "B": "Bravo", "C": "Charlie", "D": "Delta"}


def keys(m):
    return lambda v: {m.get(k, k): x for k, x in v.items()}


def field(f, m):
    return lambda v: dict(v, **{f: m[v[f]]})


def value(m):
    return lambda v: m.get(v, v)


# id: (text replacements in the reference, new query or None to keep it, how an old value becomes the new one)
FIX = {
    "S05": ([("return {bag1: sample(makeBag('bag1')), bag2: sample(makeBag('bag2')),\n"
              "          bag3: sample(makeBag('bag3')), bagN: sample(makeBag('bagN')), strength: strength};",
              "// bag1, bag2, bag3, bagN are Maya's, Liam's, Noah's and Zara's bags; the result uses the names the\n"
              "  // problem text uses (corrected 12/05, see FROZEN.txt)\n"
              "  return {maya: sample(makeBag('bag1')), liam: sample(makeBag('bag2')),\n"
              "          noah: sample(makeBag('bag3')), zara: sample(makeBag('bagN')), strength: strength};")],
            'function(v) { return v.maya === "blue" ? 1 : 0; }',
            keys({"bag1": "maya", "bag2": "liam", "bag3": "noah", "bagN": "zara"})),
    "S20": ([before_model(S20), ("return {coin: coin, next: flip(p)};", "return {coin: NAMES[coin], next: flip(p)};")],
            None, field("coin", S20)),
    "S20-2": ([before_model(S20_2), ("return {coin: coin, next: flip(p)};", "return {coin: NAMES[coin], next: flip(p)};")],
              None, field("coin", S20_2)),
    "S28-2": ([("  return name;\n};", "  return name === \"observerModel\" ? \"firstWay\" : \"secondWay\";   " +
                NAMES_NOTE + "};")],
              'function(v) { return v === "firstWay" ? 1 : 0; }',
              value({"observerModel": "firstWay", "skepticalModel": "secondWay"})),
    "S34-2": ([("return {causal_power: cp, background: b};", "return {bloom_power: cp, background: b};   " +
                NAMES_NOTE.rstrip("\n"))],
              "function(v) { return v.bloom_power; }", keys({"causal_power": "bloom_power"})),
    "S36": ([before_model(S36), ("return sample(alice(PARAMS.depth));", "return NAMES[sample(alice(PARAMS.depth))];")],
            'function(v) { return v === "Anchor" ? 1 : 0; }', value(S36)),
    "S36-2": ([before_model(S36_2), ("return sample(alice(PARAMS.depth));", "return NAMES[sample(alice(PARAMS.depth))];")],
              'function(v) { return v === "Anchor" ? 1 : 0; }', value(S36_2)),
    "S45-2": ([before_model(S45_2), ("return {machine: machine, tolerance: tolerance};",
                                     "return {machine: NAMES[machine], tolerance: tolerance};")],
              None, field("machine", S45_2)),
    "S57": ([before_model(S57), ("return sample(learner('green', PARAMS.depth));",
                                 "return NAMES[sample(learner('green', PARAMS.depth))];")],
            'function(v) { return v === "Alpha" ? 1 : 0; }', value(S57)),
    "S57-2": ([before_model(S57), ("return sample(learner('green', PARAMS.depth));",
                                   "return NAMES[sample(learner('green', PARAMS.depth))];")],
              'function(v) { return v === "Alpha" ? 1 : 0; }', value(S57)),
    "S68": ([("return flip(headFirst.N) ? 'N first' : 'N second';",
              "return flip(headFirst.N) ? 'noun first' : 'noun second';   " + NAMES_NOTE.rstrip("\n"))],
            'function(v) { return v === "noun second" ? 1 : 0; }', value({"N first": "noun first", "N second": "noun second"})),
    "S71": ([before_model(S71), ('return restaurantAt(s.loc) !== "" ? restaurantAt(s.loc) : "none";',
                                 'return restaurantAt(s.loc) !== "" ? NAMES[restaurantAt(s.loc)] : "none";')],
            'function(v) { return v === "Harbor House" ? 1 : 0; }', value(S71)),
    "S71-2": ([before_model(S71_2), ('return restaurantAt(s.loc) !== "" ? restaurantAt(s.loc) : "none";',
                                     'return restaurantAt(s.loc) !== "" ? NAMES[restaurantAt(s.loc)] : "none";')],
              'function(v) { return v === "The Beacon" ? 1 : 0; }', value(S71_2)),
    "S73": ([("return {x: x, y: y};", "return {oakridge: x, riverdale: y};   " + NAMES_NOTE.rstrip("\n"))],
            "function(v) { return v.oakridge.years; }", keys({"x": "oakridge", "y": "riverdale"})),
    "S73-2": ([("return {x: x, y: y};", "return {northgate: x, southvale: y};   " + NAMES_NOTE.rstrip("\n"))],
              "function(v) { return v.northgate.years; }", keys({"x": "northgate", "y": "southvale"})),
    "S75-2": ([before_model(S75_2), ("  return round(tanks, 0);\n};",
                                     "  var r = round(tanks, 0);\n"
                                     "  return {left: map(function(t) { return NAMES[t]; }, r.left), rounds: r.rounds};\n};")],
              'function(v) { return v.left.length === 1 && v.left[0] === "Alpha" ? 1 : 0; }',
              lambda v: {"left": [S75_2[t] for t in v["left"]], "rounds": v["rounds"]}),
}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def refs_sha(folder):
    h = hashlib.sha256()
    for n in sorted(os.listdir(folder)):
        if n.endswith(".wppl"):
            h.update(open(os.path.join(folder, n), "rb").read())
    return h.hexdigest()


def main():
    write = "--write" in sys.argv
    pj = json.load(open(os.path.join(PS, "problems.json"), encoding="utf-8"))
    probs = pj["problems"] if isinstance(pj, dict) else pj
    P = {p["id"]: p for p in probs}
    truth = json.load(open(os.path.join(PS, "truth.json"), encoding="utf-8"))
    new_code, new_truth, bad = {}, {}, []
    for pid, (edits, query, convert) in FIX.items():
        path = os.path.join(PS, "reference", pid + ".wppl")
        code = open(path, encoding="utf-8").read()
        if code.rstrip("\n") != P[pid]["reference"].rstrip("\n"):
            bad.append("%s: problems.json reference differs from reference/%s.wppl" % (pid, pid))
        for old, new in edits:
            if code.count(old) != 1:
                bad.append("%s: %r found %d times" % (pid, old[:50], code.count(old)))
                continue
            code = code.replace(old, new)
        q = query or P[pid]["query"]
        r = grader.run_program(code, query=q)
        if not r["ok"]:
            bad.append("%s: corrected reference does not run: %s" % (pid, r["error"]))
            continue
        # the old distribution with its values renamed must equal the new one, and the key answer must not move
        want = {}
        for k, p in truth[pid]["dist"].items():
            ck = grader.canonical(json.dumps(convert(json.loads(k))))
            want[ck] = want.get(ck, 0.0) + p
        tv = grader.tv_distance(want, r["dist"])
        da = abs(r["query_value"] - truth[pid]["answer"])
        text = P[pid]["return_spec"] + " " + P[pid]["description"]
        spec_ok = all(s in text for k in r["dist"] for s in strings(json.loads(k)))
        print("%-6s support %4d  TV vs renamed old %.1e  answer %.10f (old %.10f)  names in problem text: %s"
              % (pid, len(r["dist"]), tv, r["query_value"], truth[pid]["answer"], "yes" if spec_ok else "NO"))
        if tv > 1e-12 or da > 1e-12 or len(want) != len(r["dist"]) or not spec_ok:
            bad.append("%s: corrected reference does not reproduce the old answer under the new names" % pid)
        new_code[pid] = code
        new_truth[pid] = {"dist": r["dist"], "answer": truth[pid]["answer"], "seconds": r["seconds"]}
        P[pid]["query"] = q
        P[pid]["reference"] = code
    if bad:
        print("\n".join(["NOT WRITTEN:"] + bad))
        sys.exit(1)
    print("all %d corrected references check out" % len(FIX))
    if not write:
        return
    if not os.path.exists(BACKUP):
        shutil.copytree(PS, BACKUP)
        for dp, _, fs in os.walk(BACKUP):
            for f in fs:
                os.chmod(os.path.join(dp, f), stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    files = [os.path.join(PS, "problems.json"), os.path.join(PS, "truth.json")] + \
        [os.path.join(PS, "reference", pid + ".wppl") for pid in FIX]
    for f in files:
        os.chmod(f, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)
    for pid, code in new_code.items():
        open(os.path.join(PS, "reference", pid + ".wppl"), "w", encoding="utf-8").write(code)
    truth.update(new_truth)
    json.dump(pj, open(os.path.join(PS, "problems.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(truth, open(os.path.join(PS, "truth.json"), "w", encoding="utf-8"), indent=1, sort_keys=True)
    for f in files:
        os.chmod(f, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    print("written. SHA-256:")
    print(sha(os.path.join(PS, "problems.json")), " problems.json")
    print(sha(os.path.join(PS, "truth.json")), " truth.json")
    print(refs_sha(os.path.join(PS, "reference")), " reference/*.wppl")


def strings(v):
    if isinstance(v, str):
        return [v]
    if isinstance(v, dict):
        return list(v.keys()) + [s for x in v.values() for s in strings(x)]
    if isinstance(v, list):
        return [s for x in v for s in strings(x)]
    return []


if __name__ == "__main__":
    main()
