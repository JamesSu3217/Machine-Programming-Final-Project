"""Run every reference program with exact enumeration and store the ground truth.

Writes problems/truth.json:
  {problem_id: {"dist": {value: prob}, "answer": <key probability>, "seconds": t}}

"dist" is what candidate programs are graded against. "answer" is the problem's key probability
(its `question`, computed from the distribution with its `query`); it is for people reading the
results and is never shown to the models.

Usage:  python3 build_truth.py [PROBLEM_DIR]

PROBLEM_DIR defaults to problems/; it must hold problems.json and reference/<id>.wppl, and truth.json is written there.
"""
import json
import os
import sys

from grader import run_program

HERE = os.path.dirname(os.path.abspath(__file__))
PROB_DIR = os.path.join(HERE, "problems")


def main():
    prob_dir = sys.argv[1] if len(sys.argv) > 1 else PROB_DIR
    problems = json.load(open(os.path.join(prob_dir, "problems.json"), encoding="utf-8"))
    truth = {}
    ok = True
    for p in problems:
        code = open(os.path.join(prob_dir, "reference", p["id"] + ".wppl"), encoding="utf-8").read()
        r = run_program(code, query=p["query"], timeout=300)
        if not r["ok"]:
            print("%s  FAILED: %s %s" % (p["id"], r["error_type"], r["error"]))
            ok = False
            continue
        truth[p["id"]] = {"dist": r["dist"], "answer": r["query_value"], "seconds": r["seconds"]}
        print("%s  L%d  answer=%.6f  support=%d  %.1fs  %s" % (
            p["id"], p["level"], r["query_value"], len(r["dist"]), r["seconds"], p["title"]))
    json.dump(truth, open(os.path.join(prob_dir, "truth.json"), "w"), indent=1, sort_keys=True)
    print("wrote %s (%d problems)" % (os.path.join(prob_dir, "truth.json"), len(truth)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
