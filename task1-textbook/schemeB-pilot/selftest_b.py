"""Offline checks for the scheme-B scripts (no API keys needed).

Usage:  python3 selftest_b.py
"""
import glob
import json
import os
import shutil
import subprocess
import sys

import run_b

HERE = os.path.dirname(os.path.abspath(__file__))
FAILS = []


def check(name, cond, detail=""):
    print("  [%s] %s %s" % ("ok" if cond else "FAIL", name, detail))
    if not cond:
        FAILS.append(name)


def recs(out, mode, model):
    return [json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(out, mode, model, "*.json")))]


def main():
    print("1. reading direct answers")
    cases = [("so the answer is 0.0776.\nFINAL ANSWER: 0.0776", 0.0776), ("FINAL ANSWER: **1/9**", 1 / 9),
             ("FINAL ANSWER: 7.76%", 0.0776), ("FINAL ANSWER: 0.5\n...\nFinal answer: 0.4484", 0.4484),
             ("FINAL ANSWER: $0.625$", 0.625), ("The answer is 0.3", None)]
    for text, want in cases:
        got = run_b.extract_answer(text)
        check(repr(text[-24:]), (got is None and want is None) or (got is not None and want is not None and abs(got - want) < 1e-9),
              "-> %s" % got)
    check("2% tolerance", run_b.grade_value(0.4484, 0.452)["status"] == "pass"
          and run_b.grade_value(0.4484, 0.46)["status"] == "wrong_answer")
    check("tolerance floor 0.0005", run_b.grade_value(0.0001, 0.0005)["status"] == "pass")

    print("2. end-to-end with offline mock models")
    out = os.path.join(HERE, "results", "_selftest")
    shutil.rmtree(out, ignore_errors=True)
    cmd = [sys.executable, os.path.join(HERE, "run_b.py"), "--models", "mock-b-perfect,mock-b-fix", "--out", out,
           "--jobs", "4"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    check("run_b.py exits cleanly", r.returncode == 0, r.stderr[-400:])
    dp, df = recs(out, "direct", "mock-b-perfect"), recs(out, "direct", "mock-b-fix")
    rp, rf = recs(out, "repair", "mock-b-perfect"), recs(out, "repair", "mock-b-fix")
    check("16 items per mode and model", all(len(x) == 16 for x in (dp, df, rp, rf)), [len(x) for x in (dp, df, rp, rf)])
    check("perfect direct answers pass", all(x["grade"]["status"] == "pass" for x in dp))
    check("wrong direct answers fail", all(x["grade"]["status"] == "wrong_answer" for x in df))
    check("perfect programs pass on the first attempt",
          all(x["n_attempts"] == 1 and x["grade"]["status"] == "pass" and x["key"]["status"] == "pass" for x in rp))
    check("broken programs are fixed after one round of feedback",
          all(x["n_attempts"] == 2 and x["attempts"][0]["grade"]["status"] == "syntax_error"
              and x["grade"]["status"] == "pass" and x["key"]["status"] == "pass" for x in rf))
    check("the error message is sent back", all("Did you mean var" in x["attempts"][1]["input"] for x in rf))
    check("summary.md written", os.path.exists(os.path.join(out, "summary.md")))

    r2 = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    check("rerunning into the same folder skips finished items", "0 tasks to run" in r2.stdout,
          r2.stdout.splitlines()[1] if len(r2.stdout.splitlines()) > 1 else r2.stderr[-300:])
    shutil.rmtree(out, ignore_errors=True)

    print("3. the hard problem set (hard/)")
    hard = json.load(open(os.path.join(HERE, "hard", "problems.json"), encoding="utf-8"))
    htruth = json.load(open(os.path.join(HERE, "hard", "truth.json"), encoding="utf-8"))
    check("every hard problem has a reference file and a stored answer",
          all(os.path.exists(os.path.join(HERE, "hard", "reference", p["id"] + ".wppl")) and p["id"] in htruth for p in hard))
    check("problems.json and reference/*.wppl agree", all(
        p["reference"].strip() == open(os.path.join(HERE, "hard", "reference", p["id"] + ".wppl"), encoding="utf-8").read().strip()
        for p in hard))
    v = subprocess.run([sys.executable, "-I", os.path.join(HERE, "hard", "verify.py")], capture_output=True, text=True, timeout=300)
    check("independent Python solutions confirm every hard answer (hard/verify.py)",
          v.returncode == 0 and "ALL ANSWERS CONFIRMED" in v.stdout, v.stdout[-300:] + v.stderr[-300:])
    out = os.path.join(HERE, "results", "_selftest_hard")
    shutil.rmtree(out, ignore_errors=True)
    cmd = [sys.executable, os.path.join(HERE, "run_b.py"), "--set", "hard", "--models", "mock-b-perfect,mock-b-fix",
           "--out", out, "--jobs", "4", "--timeout", "120"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    check("run_b.py --set hard exits cleanly", r.returncode == 0, r.stderr[-400:])
    rp, rf = recs(out, "repair", "mock-b-perfect"), recs(out, "repair", "mock-b-fix")
    check("reference programs pass on every hard problem", len(rp) == len(hard) and
          all(x["grade"]["status"] == "pass" and x["key"]["status"] == "pass" and x["problem_set"] == "hard" for x in rp))
    check("broken programs are fixed after feedback on hard problems too",
          len(rf) == len(hard) and all(x["grade"]["status"] == "pass" for x in rf))
    r2 = subprocess.run(cmd[:2] + ["--models", "mock-b-perfect", "--out", out], capture_output=True, text=True, timeout=600)
    check("continuing that folder with the pilot set is refused", r2.returncode != 0 and "use a new --out" in r2.stderr)
    shutil.rmtree(out, ignore_errors=True)

    print()
    print("ALL CHECKS PASSED" if not FAILS else "%d CHECK(S) FAILED: %s" % (len(FAILS), ", ".join(FAILS)))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
