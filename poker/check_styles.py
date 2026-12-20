"""Offline Docker verification of the two-street supplement. No real provider calls."""
import argparse
import json
import tempfile
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from . import isolated, styles
from .benchmark import ROOT, read_rows
from .plan import plan
from .run import run
from .score import parse
from .semantic import replay


def reference(case):
    source = (ROOT / "styles-reference.wppl").read_text(encoding="utf-8")
    return (source.replace("TURN_BET", json.dumps(case["turn_action"] == "bet"))
                  .replace("PERSISTENT", json.dumps(case["policy"] == "persistent")))


def check(source=False):
    items = styles.verify(source)
    isolated.preflight()
    worst = 0
    for c in items:
        status, text = isolated.execute_model(reference(c), c)
        if status != "ok":
            raise RuntimeError(f"{c['id']} failed with {status}: {text[:500]}")
        actual = parse(text, "webppl", "v3")
        for k, v in styles.oracle(c)["posterior"].items():
            error = abs(actual[k] - float(Fraction(v)))
            if not error < 1e-10:
                raise AssertionError((c["id"], k, error))
            worst = max(worst, error)
    print(f"{len(items)} independent Docker references passed. Maximum error {worst:.3g}.")


def synthetic():
    """Exercise the real pilot selector and Docker path against fake responses only."""
    gold = {a["id"]: a for a in read_rows(styles.DIRECTORY / "answers.jsonl")}

    def fixture(name, url, key, row, messages):
        if row["split"] != "pilot":
            raise AssertionError("Unexpected evaluation request")
        if row["method"] == "direct":
            values = gold[row["case_id"]]["posterior"]
            text = "FINAL ANSWER: {" + ", ".join(
                f'"{k}":{float(Fraction(v)):.8f}' for k, v in values.items()) + "}"
        elif (row["policy"] == "independent" and row["turn_action"] == "check"
              and row["thinking"] == "off" and len(messages) < 5):
            text = "var model = function(){return true;};"
        else:
            text = reference(row)
        return dict(response=text, returned_model=row["model_id"], stop_reason="stop",
                    response_id=f"{row['request_id']}-{len(messages)}",
                    usage={"prompt_tokens": 75, "completion_tokens": 25})

    with (tempfile.TemporaryDirectory() as tmp,
          patch("poker.native.http.build_opener", side_effect=AssertionError("Unexpected network")),
          patch("poker.native.credentials", return_value=("offline", "fixture")),
          patch("poker.native.send", side_effect=fixture) as send):
        directory = Path(tmp) / "styles"
        plan(ROOT / "protocol.json", directory, supplement=True)
        for cap in (2, 8, 32, 32):
            run(directory, "all", True, 4*cap, "pilot", per_provider=cap)
        team = read_rows(directory / "team.jsonl")
        summary = [r for r in read_rows(directory / "summary.jsonl")
                   if r["split"] == "pilot" and r["breakdown"] == "all"]
        pilot = [r for r in team if r["split"] == "pilot"]
        if (len(pilot) != 64 or not all(r["complete"] and r["grade"]["tvd_pass"] for r in pilot)
                or sum(r["complete"] for r in team) != 64 or send.call_count != 72
                or sum(r["webppl"]["repair_tokens"] for r in summary) != 800):
            raise AssertionError("Synthetic coverage, grading or recovery failure")
        replay(directory, "pilot")
        coverage, = read_rows(directory / "diagnostics-pilot-coverage.jsonl")
        if coverage["counts"] != {"pass": 64} or team != read_rows(directory / "team.jsonl"):
            raise AssertionError("Counterfactual replay failure")
        print("Synthetic S00 passed. 64 trials, 8 repairs, 2 resumes, no-op rerun and 64 diagnostic replays.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", action="store_true", help="also reproduce all positions from PokerBench")
    cli.add_argument("--synthetic", action="store_true", help="also run a temporary mock pilot")
    args = cli.parse_args()
    check(args.source)
    if args.synthetic:
        synthetic()
