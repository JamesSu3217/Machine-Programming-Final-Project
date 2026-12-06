"""Re-grade the saved WebPPL programs of the 16 problems whose reference names were corrected on 12/05
(build_problems/problem_set/FROZEN.txt, build_problems/tools/fix_names_1205.py). No model is called.

usage (inside schemeB-pilot/):  python3 regrade_1205.py results/e1 [--write]

Only a program's final attempt can need it: run_b.py asks again only after a program that did not run (or a request
that timed out), and those statuses do not depend on the reference, so the conversation up to the final program is
the same under either grading. That program is run again with the same settings run_b.py used (tolerance 1e-3,
60 s); its four most likely values must come out exactly as recorded, otherwise the record is left alone and listed.
Changed records keep the old grade and key in "regraded_1205". Before writing, the record files are copied once to
<run>_before_fix_1205/repair/<setting>/.
"""
import concurrent.futures as cf
import glob
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
import grader  # noqa: E402

PS = os.path.join(HERE, "..", "build_problems", "problem_set")
FIXED = "S05 S20 S20-2 S28-2 S34-2 S36 S36-2 S45-2 S57 S57-2 S68 S71 S71-2 S73 S73-2 S75-2".split()
TRY_AGAIN = {"syntax_error", "runtime_error", "no_model", "timeout", "no_code", "api_timeout"}   # as in run_b.py
TOL, TIMEOUT = 1e-3, 60
NOTE = "reference names corrected 12/05 (build_problems/problem_set/FROZEN.txt); grade and key before that"


def grade_value(truth, value):   # as in run_b.py
    if value is None:
        return {"status": "no_answer", "value": None, "abs_error": None}
    err = abs(value - truth)
    return {"status": "pass" if err <= max(0.0005, 0.02 * abs(truth)) else "wrong_answer", "value": value,
            "abs_error": round(err, 6)}


def regrade(code, problem, truth):
    grade = grader.grade_program(truth["dist"], code, tol=TOL, timeout=TIMEOUT)
    r = grader.run_program(code, query=problem["query"], timeout=TIMEOUT)
    return grade, grade_value(truth["answer"], r["query_value"] if r["ok"] else None)


def main():
    run = sys.argv[1].rstrip("/")
    write = "--write" in sys.argv
    pj = json.load(open(os.path.join(PS, "problems.json"), encoding="utf-8"))
    P = {p["id"]: p for p in (pj["problems"] if isinstance(pj, dict) else pj)}
    truth = json.load(open(os.path.join(PS, "truth.json"), encoding="utf-8"))
    paths = [p for pid in FIXED for p in glob.glob(os.path.join(run, "repair", "*", pid + "__*.json"))]
    jobs, kept = {}, 0
    for path in sorted(paths):
        rec = json.load(open(path, encoding="utf-8"))
        if rec["grade"]["status"] == "api_error" or "regraded_1205" in rec:
            kept += 1
            continue
        last = rec["attempts"][-1]
        if last["grade"]["status"] in TRY_AGAIN:
            kept += 1           # did not run: nothing to compare with the reference
            continue
        jobs[path] = rec
    print("%d records of the 16 problems; %d final programs to run again, %d unchanged (did not run)"
          % (len(paths), len(jobs), kept))
    out, odd = {}, []
    with cf.ThreadPoolExecutor(max(2, os.cpu_count() or 4)) as ex:
        futs = {ex.submit(regrade, rec["attempts"][-1]["code"], P[rec["problem"]], truth[rec["problem"]]): path
                for path, rec in jobs.items()}
        for f in cf.as_completed(futs):
            path = futs[f]
            old = jobs[path]["attempts"][-1]["grade"]
            grade, key = f.result()
            if grade.get("candidate_top") != old.get("candidate_top"):
                odd.append((path, old.get("candidate_top"), grade.get("candidate_top") or grade.get("detail")))
                continue
            out[path] = (grade, key)
    changes = {}
    for path, (grade, key) in out.items():
        rec = jobs[path]
        a = rec["attempts"][-1]
        k = (rec["model"], a["grade"]["status"], grade["status"], (a["key"] or {}).get("status"), key["status"])
        changes[k] = changes.get(k, 0) + 1
    print("setting | old status -> new status | old key -> new key | records")
    for k in sorted(changes):
        print("%-15s %-18s -> %-18s %-12s -> %-12s %d" % (k + (changes[k],)))
    if odd:
        print("%d programs did not reproduce their recorded output; left unchanged:" % len(odd))
        for o in odd:
            print("  ", o)
    if not write:
        return
    backup_root = run + "_before_fix_1205"
    for path, (grade, key) in out.items():
        rec = jobs[path]
        b = os.path.join(backup_root, "repair", os.path.basename(os.path.dirname(path)), os.path.basename(path))
        if not os.path.exists(b):
            os.makedirs(os.path.dirname(b), exist_ok=True)
            shutil.copy2(path, b)
        a = rec["attempts"][-1]
        rec["regraded_1205"] = {"note": NOTE, "grade": a["grade"], "key": a["key"]}
        a["grade"], a["key"] = grade, key
        rec["grade"], rec["key"] = grade, key
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=1, ensure_ascii=False)
    print("written: %d records (originals in %s)" % (len(out), backup_root))


if __name__ == "__main__":
    main()
