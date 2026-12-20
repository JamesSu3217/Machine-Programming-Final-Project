"""Supplementary counterfactual replays. Only diagnostic files are written."""
import argparse
import re
from collections import Counter
from pathlib import Path

from . import isolated, styles
from .benchmark import oracle, read_rows, write_rows
from .plan import data_directory
from .journal import Journal
from .score import checked_plan, metrics, parse


def variants(case):
    hands = case["hands"]
    yield "reversed", dict(case, hands=hands[::-1])
    # Increase the first candidate's weight. Every case has multiple possible outcomes.
    yield "reweighted", dict(case, hands=[dict(hands[0], weight=hands[0]["weight"]*3), *hands[1:]])


def diagnose(item, case):
    for edit, changed in variants(case):
        status, text = isolated.execute_model(item["source"], changed)
        row = dict(request_id=item["request_id"], attempt=item["attempt"], edit=edit,
                   status=status, classification="execution_failure")
        if status == "ok":
            solve = styles.oracle if "turn_action" in case else oracle
            grade = metrics(changed, solve(changed), parse(text, "webppl", "v3"))
            row.update(tvd=grade["tvd"], classification="pass" if grade["tvd_pass"] else "model_mismatch")
        yield row


def replay(directory, split):
    cfg, requests = checked_plan(directory)
    if cfg.get("protocol") != "poker-v3":
        raise ValueError("Expected a v3 plan")
    log = Journal(directory, cfg, requests)
    cases = {c["id"]: c for c in read_rows(data_directory(cfg) / "cases.jsonl")}
    selected = {r["request_id"]: r for r in requests if r["method"] == "webppl" and r["split"] == split}
    valid = [a for a in log.results if a["request_id"] in selected and a["status"] == "ok"]
    eligible = [a for a in valid if re.search(r"\bhands\b", a["source"])]
    rows = [row for item in eligible for row in diagnose(item, cases[selected[item["request_id"]]["case_id"]])]
    coverage = dict(split=split, planned=len(selected), valid=len(valid), eligible=len(eligible),
                    replays=len(rows), counts=dict(Counter(r["classification"] for r in rows)))
    write_rows(directory / f"diagnostics-{split}.jsonl", rows)
    write_rows(directory / f"diagnostics-{split}-coverage.jsonl", [coverage])
    print(coverage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--split", choices=["pilot", "evaluation"], required=True)
    args = parser.parse_args()
    replay(args.directory, args.split)
