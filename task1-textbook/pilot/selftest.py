"""Check that the environment, reference answers and grader all work (no API keys needed).

Usage:  python3 selftest.py
"""
import json
import os
import shutil
import subprocess
import sys

import grader

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, cond, detail=""):
    print("  [%s] %s %s" % ("ok" if cond else "FAIL", name, detail))
    if not cond:
        FAILS.append(name)


def main():
    print("1. webppl")
    try:
        exe = grader.find_webppl()
        v = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
        check("webppl found", True, "%s (%s)" % (exe, v.split()[0] if v else "?"))
    except Exception as e:
        check("webppl found", False, str(e))
        return 1

    problems = json.load(open(os.path.join(HERE, "problems", "problems.json"), encoding="utf-8"))
    truth = json.load(open(os.path.join(HERE, "problems", "truth.json"), encoding="utf-8"))
    ref = lambda pid: open(os.path.join(HERE, "problems", "reference", pid + ".wppl"), encoding="utf-8").read()

    print("2. every reference program reproduces the stored ground truth")
    for p in problems:
        g = grader.grade_program(truth[p["id"]]["dist"], ref(p["id"]))
        check(p["id"], g["status"] == "pass", "tv=%s" % g.get("tv"))

    print("3. the grader catches typical mistakes")
    wrong = {
        "P02 forgot condition (runs, wrong)": ("P02", ref("P02").replace("condition(positiveMammogram);", ""), "wrong_distribution"),
        "P13 conditioned instead of intervened": ("P13", ref("P13").replace(
            "var cough = true;",
            "var cough = (cold && flip(0.5)) || (lungDisease && flip(0.5)) || flip(0.001); condition(cough);"),
            "wrong_distribution"),
        "P10 forgot mem": ("P10", ref("P10").replace("mem(function(block) { return flip(0.4); })",
                                                     "function(block) { return flip(0.4); }"), "wrong_distribution"),
        "P03 wrong return format": ("P03", ref("P03").replace("return {cancer: cancer, cold: cold};",
                                                              "return [cancer, cold];"), "format_mismatch"),
        "P01 syntax error": ("P01", "var model = function() { var x = flip(0.5) var y = 1; return x; };", "syntax_error"),
        "P01 no model defined": ("P01", "var notModel = function() { return flip(0.5); };", "no_model"),
        "P04 same model, different style": ("P04", """var model = function() {
  var fair = bernoulli({p: 0.8});
  var hw = bernoulli({p: 0.8});
  var pPass = fair && hw ? 0.9 : fair ? 0.4 : hw ? 0.6 : 0.2;
  condition(!flip(pPass));
  return {examFair: fair, doesHomework: hw};
};""", "pass"),
    }
    for name, (pid, code, expected) in wrong.items():
        g = grader.grade_program(truth[pid]["dist"], code)
        check(name, g["status"] == expected, "-> %s (tv=%s)" % (g["status"], g.get("tv")))

    print("   error messages name the cause")
    errors = {
        "observe on a function": ("var model = function() { observe(uniformDraw, 'a'); return flip(0.5); };",
                                  "runtime_error", "is not a function"),
        "for loop": ("var model = function() { for (var i = 0; i < 2; i++) { flip(0.5); } return flip(0.5); };",
                     "syntax_error", "for/while loop"),
        "reassignment": ("var model = function() { var x; x = flip(0.5); return x; };",
                         "syntax_error", "Did you mean var"),
        "WebPPL runtime error (printed to stdout)": ("var model = function() { return any([true]) || flip(0.5); };",
                                                     "runtime_error", "Cannot read properties of undefined"),
    }
    for name, (code, status, text) in errors.items():
        g = grader.grade_program(truth["P01"]["dist"], code)
        check(name, g["status"] == status and text in (g.get("detail") or ""), "-> %s: %s" % (g["status"], g.get("detail")))

    print("4. code extraction")
    reply = "Here is the model.\n```javascript\nvar helper = 1;\n```\nFinal version:\n```js\nvar model = function() { return flip(0.5); };\n```"
    check("picks the last block that defines model", grader.extract_code(reply).startswith("var model"))
    check("empty reply gives no code", grader.extract_code("") == "")

    print("5. end-to-end run with offline mock models")
    out = os.path.join(HERE, "results", "_selftest")
    shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, "run_eval.py"), "--models", "mock-perfect,mock-noisy",
                        "--out", out, "--jobs", "4"], capture_output=True, text=True, timeout=1800)
    check("run_eval.py exits cleanly", r.returncode == 0, r.stderr[-300:])
    recs = []
    for d in ("mock-perfect", "mock-noisy"):
        folder = os.path.join(out, d)
        for fn in (os.listdir(folder) if os.path.isdir(folder) else []):
            recs.append(json.load(open(os.path.join(folder, fn), encoding="utf-8")))
    perfect = [x for x in recs if x["model"] == "mock-perfect"]
    noisy = [x for x in recs if x["model"] == "mock-noisy"]
    check("mock-perfect scores 100%", perfect and all(x["grade"]["status"] == "pass" for x in perfect),
          "(%d items)" % len(perfect))
    check("mock-noisy is mostly graded wrong", noisy and sum(x["grade"]["status"] == "pass" for x in noisy) < len(noisy) / 2,
          "(%d/%d pass)" % (sum(x["grade"]["status"] == "pass" for x in noisy), len(noisy)))
    r2 = subprocess.run([sys.executable, os.path.join(HERE, "run_eval.py"), "--models", "mock-perfect,mock-noisy",
                         "--out", out], capture_output=True, text=True, timeout=600)
    check("rerunning into the same folder skips finished items", "-> 0 calls to make" in r2.stdout,
          r2.stdout.splitlines()[1] if len(r2.stdout.splitlines()) > 1 else r2.stderr[-300:])
    shutil.rmtree(out, ignore_errors=True)

    print("6. reworded problem text (problems/variants/)")
    import run_eval
    for vf in sorted(os.listdir(os.path.join(HERE, "problems", "variants"))):
        name = vf[:-len(".json")]
        try:
            vp = run_eval.load_problems(name)
            ok = [p["id"] for p in vp] == [p["id"] for p in problems] and all(
                v["description"] != p["description"] for v, p in zip(vp, problems))
            check("%s covers all problems and rewords every description" % name, ok)
        except SystemExit as e:
            check("%s loads" % name, False, str(e))
    out = os.path.join(HERE, "results", "_selftest_variant")
    shutil.rmtree(out, ignore_errors=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, "run_eval.py"), "--models", "mock-perfect", "--variant",
                        "scenario", "--problems", "P05,P16", "--out", out], capture_output=True, text=True, timeout=600)
    recs = [json.load(open(os.path.join(out, "mock-perfect", fn), encoding="utf-8"))
            for fn in (os.listdir(os.path.join(out, "mock-perfect")) if os.path.isdir(os.path.join(out, "mock-perfect")) else [])]
    check("a scenario run records its variant and sends the reworded text",
          len(recs) == 2 and all(x["variant"] == "scenario" and ("cleaning robot" in x["prompt"] or "smarter teacher" in x["prompt"])
                                 for x in recs), r.stderr[-300:])
    r2 = subprocess.run([sys.executable, os.path.join(HERE, "run_eval.py"), "--models", "mock-perfect",
                         "--problems", "P05,P16", "--out", out], capture_output=True, text=True, timeout=600)
    check("continuing that folder with the original text is refused", r2.returncode != 0 and "use a new --out" in (r2.stderr + r2.stdout))
    shutil.rmtree(out, ignore_errors=True)

    print()
    print("ALL CHECKS PASSED" if not FAILS else "%d CHECK(S) FAILED: %s" % (len(FAILS), ", ".join(FAILS)))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
