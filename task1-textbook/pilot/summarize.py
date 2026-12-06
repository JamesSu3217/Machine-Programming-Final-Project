"""Summarize a results folder into summary.md and summary.csv.

Usage:  python3 summarize.py results/<run>
"""
import collections
import csv
import glob
import json
import os
import sys

LEVEL_NAMES = {1: "L1 basic", 2: "L2 patterns", 3: "L3 mem/recursion", 4: "L4 nested"}


def load_records(out_dir):
    recs = []
    for path in sorted(glob.glob(os.path.join(out_dir, "*", "*.json"))):
        try:
            with open(path, encoding="utf-8") as f:
                recs.append(json.load(f))
        except Exception:
            pass
    return recs


def pct(a, b):
    return "-" if b == 0 else "%d/%d (%.0f%%)" % (a, b, 100.0 * a / b)


def passed(rs):
    return sum(r["grade"]["status"] == "pass" for r in rs)


def summarize(out_dir):
    recs = load_records(out_dir)
    if not recs:
        print("no results in %s" % out_dir)
        return
    models = sorted(set(r["model"] for r in recs))
    model_ids = {r["model"]: r.get("model_id") or "" for r in recs}
    levels = sorted(set(r["level"] for r in recs))
    problems = sorted(set(r["problem"] for r in recs))
    graded = [r for r in recs if r["grade"]["status"] != "api_error"]

    lines = ["# Pilot results: %s" % os.path.basename(os.path.abspath(out_dir)), "",
             "Each model translates every problem into a WebPPL program. A program passes when its "
             "exact output distribution matches the reference (total variation distance below the threshold).", "",
             "Problem text: %s." % ", ".join(sorted(set(r.get("variant", "original") for r in recs))), ""]

    lines += ["## Accuracy", "",
              "| model | model ID | overall | " + " | ".join(LEVEL_NAMES.get(l, "L%d" % l) for l in levels) + " |",
              "|" + "---|" * (3 + len(levels))]
    rows_csv = []
    for m in models:
        rs = [r for r in graded if r["model"] == m]
        if not rs:
            continue
        cells = [pct(passed(rs), len(rs))]
        for l in levels:
            rl = [r for r in rs if r["level"] == l]
            cells.append(pct(passed(rl), len(rl)))
        lines.append("| %s | %s | %s |" % (m, model_ids[m], " | ".join(cells)))
        rows_csv.append([m, model_ids[m], passed(rs), len(rs)] + [
            passed([r for r in rs if r["level"] == l]) for l in levels])

    lines += ["", "## Outcome breakdown", "",
              "pass / wrong_distribution (runs but wrong) / format_mismatch (wrong return format) / "
              "syntax_error / runtime_error / no_model / timeout / no_code / api_error (not graded).", "",
              "| model | outcomes |", "|---|---|"]
    for m in models:
        c = collections.Counter(r["grade"]["status"] for r in recs if r["model"] == m)
        lines.append("| %s | %s |" % (m, ", ".join("%s %d" % kv for kv in sorted(c.items()))))

    lines += ["", "## Per problem (pass count / samples)", "",
              "| problem | level | " + " | ".join(models) + " |",
              "|" + "---|" * (2 + len(models))]
    for pid in problems:
        lvl = next(r["level"] for r in recs if r["problem"] == pid)
        cells = []
        for m in models:
            rs = [r for r in graded if r["problem"] == pid and r["model"] == m]
            cells.append("-" if not rs else "%d/%d" % (passed(rs), len(rs)))
        lines.append("| %s | %d | %s |" % (pid, lvl, " | ".join(cells)))

    api_errors = [r for r in recs if r["grade"]["status"] == "api_error"]
    if api_errors:
        lines += ["", "## API errors (%d; rerun with --resume, or the same --out, to retry)" % len(api_errors), ""]
        for r in api_errors[:10]:
            lines.append("- %s %s: %s" % (r["model"], r["problem"], r["grade"].get("detail", "")[:200]))

    text = "\n".join(lines) + "\n"
    with open(os.path.join(out_dir, "summary.md"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(out_dir, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "model_id", "pass", "n"] + ["pass_L%d" % l for l in levels])
        w.writerows(rows_csv)
    print(text)
    print("wrote %s/summary.md and summary.csv" % out_dir)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 summarize.py results/<run>")
    summarize(sys.argv[1])
