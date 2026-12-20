"""Explicit offline integration check against the real WebPPL image."""
import argparse
import json
import tempfile
from unittest.mock import patch
from pathlib import Path
from fractions import Fraction

from . import v3
from .benchmark import DATA, ROOT, oracle, read_rows
from .isolated import execute, execute_model, preflight
from .plan import diagnostic
from .score import checked_plan, evaluate, parse


def reference_model(policy):
    # Reuse the trusted policy function with the v3 public table and grading harness.
    source = (ROOT / "reference.wppl").read_text(encoding="utf-8")
    solver, marker, _ = source.partition("var solve =")
    if not marker:
        raise ValueError("Reference program output changed")
    return solver + """
var model = function() {
  var h = categorical({vs: hands, ps: map(function(x) { return x.weight; }, hands)});
  condition(flip(chance(POLICY, h)));
  return h.outcome;
};""".replace("POLICY", json.dumps(policy))


def synthetic():
    """Real Docker, synthetic replies, no network, keys or persistent trials."""
    from .plan import plan
    from .run import run
    from .semantic import replay

    gold = {a["id"]: a for a in read_rows(DATA / "answers.jsonl")}

    def fixture(name, url, key, r, messages):
        if r["method"] == "direct":
            posterior = gold[r["case_id"]]["posterior"]
            text = "FINAL ANSWER: " + json.dumps({k: round(float(Fraction(v)), 8) for k, v in posterior.items()})
        elif len(messages) == 1 and r["policy"] == "random" and r["thinking"] == "off":
            text = "var model = function(){return true;};"
        else:
            text = reference_model(r["policy"])
        return dict(response=text, stop_reason="stop", usage={"total_tokens": 100},
                    returned_model="fixture", response_id="fixture")

    with (tempfile.TemporaryDirectory() as tmp,
          patch("poker.native.credentials", return_value=("offline", "fixture")),
          patch("poker.native.send", side_effect=fixture) as provider,
          patch("poker.native.http.build_opener", side_effect=AssertionError("Unexpected HTTP"))):
        directory = Path(tmp) / "synthetic"
        plan(ROOT / "protocol.json", directory, "P01")
        for cap in (2, 24, 24):
            run(directory, "all", True, 4*cap, per_provider=cap)
        team = read_rows(directory / "team.jsonl")
        summary = [r for r in read_rows(directory / "summary.jsonl") if r["breakdown"] == "all"]
        if len(team) != 48 or not all(r["complete"] and r["grade"]["tvd_pass"] for r in team):
            raise AssertionError("Synthetic grading failure")
        if provider.call_count != 52 or sum(r["webppl"]["repair_tokens"] for r in summary) != 400:
            raise AssertionError("Unexpected duplicate or missing feedback")
        replay(directory, "pilot")
        coverage = read_rows(directory / "diagnostics-pilot-coverage.jsonl")[0]
        if coverage["counts"] != {"pass": 48} or team != read_rows(directory / "team.jsonl"):
            raise AssertionError("Counterfactual replay failure")
        print("Synthetic P01 passed with four repairs, two resumes and 48 diagnostic replays.")


def check():
    preflight()
    cases = read_rows(DATA / "cases.jsonl")
    answers = read_rows(DATA / "answers.jsonl")
    if len(cases) != 48 or len(answers) != len(cases):
        raise ValueError("Expected 48 paired reference cases")
    worst = 0
    for case, answer in zip(cases, answers, strict=True):
        if answer != oracle(case):
            raise ValueError(f"Stale answer for {case['id']}")
        status, stdout = execute_model(reference_model(case["policy"]), case)
        if status != "ok":
            raise RuntimeError(f"{case['id']} failed with {status}: {stdout[:500]}")
        values = parse(stdout, "webppl", "strict")
        error = max(abs(values[k] - float(Fraction(v))) for k, v in answer["posterior"].items())
        if error >= 1e-10:
            raise ValueError(f"{case['id']} probability error {error}")
        worst = max(worst, error)
    print(f"{len(cases)} isolated reference cases passed. Maximum error {worst:.3g}.")
    for expected, program in [
        ("syntax", "var model = function(){ return ; ; = };"),
        ("runtime", "var model = function(){ return missingFunction(1); };"),
        ("missing_output", "console.log('hello');"),
        ("invalid_output", "var model = function(){ return true; };"),
        ("invalid_output", "var model = function(){ return flip(0.5) ? 'tie' : 'other'; };"),
        ("invalid_output", "console.log('RESULT_JSON:{}'); var model = function(){return 'win';};"),
    ]:
        actual, _ = execute_model(program, cases[0])
        if actual != expected:
            raise RuntimeError(f"Expected {expected}, received {actual}")
    print("Syntax, runtime, missing model, return type, label and extra output checks passed.")


def regression(root):
    """Use the two optional local archives read-only. Never grade legacy code as v3."""
    for version, count in (("full-v1", 16), ("full-v2", 73)):
        directory = root / version
        cfg, requests = checked_plan(directory)
        calls = read_rows(directory / "calls.jsonl")
        attempts = read_rows(directory / "responses.jsonl")
        rows = list(evaluate(requests, attempts, cfg["max_repairs"]))
        if len(calls) != count or len(attempts) != count or rows != read_rows(directory / "scores.jsonl"):
            raise AssertionError(f"{version} regression mismatch")
        for call in calls:
            if "/direct/" in call["request_id"]:
                parse(call["response"], "direct", "v3")
        print(version, len(rows), "historical grades unchanged. All Direct replies extractable.")
    successful = 0
    for call in calls:
        if call["provider"] == "claude" and call["attempt"] == 1 and "/webppl/" in call["request_id"]:
            # Saved programs include their own Infer and print, so replay with the old runtime.
            status, text = execute(v3.source(call["response"]))
            if status == "ok":
                r = next(r for r in requests if r["request_id"] == call["request_id"])
                record = dict(request_id=r["request_id"], attempt=1, text=text, status=status)
                successful += next(evaluate([r], [record], 2))["tvd_pass"]
    if successful != 6:
        raise AssertionError("Historical Claude program extraction changed")
    print("All six v2 first Claude programs passed after extraction.")
    replay_pilot(root / "full-v1")


def replay_pilot(directory):
    """Regression check of the original nine failed attempts. No writes or API calls."""
    expected = {
        "random/on": ['"vs" missing', 'uniformInt is not defined', 'Did you mean var hand'],
        "omniscient/off": ['globalStore'] * 3,
        "private/off": ['"ps" should be', 'reading \'category\'', 'ForStatement'],
    }
    calls = {(c["request_id"], c["attempt"]): c for c in read_rows(directory / "calls.jsonl")}
    for pair, fragments in expected.items():
        policy, mode = pair.split("/")
        rid = f"P01-{policy}/DeepSeek V4.1 Flash/{mode}/webppl/1"
        for n, fragment in enumerate(fragments, 1):
            status, text = execute(calls[rid, n]["response"])
            detail = diagnostic(status, text)
            print(pair, n, detail, flush=True)
            if status != "runtime" or fragment not in detail:
                raise AssertionError(f"Unexpected diagnostic for {rid} attempt {n}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--replay-pilot", type=Path)
    cli.add_argument("--archives", type=Path)
    cli.add_argument("--timeout-test", action="store_true")
    cli.add_argument("--synthetic", action="store_true")
    args = cli.parse_args()
    if args.timeout_test:
        # Finite depth avoids exhausting the Node heap before the wall-clock limit.
        code = "var model = function(){ repeat(40, function(){return flip(0.5);}); return 'win'; };"
        status, _ = execute_model(code, {"hands": []})
        if status != "timeout":
            raise AssertionError(f"Expected timeout, got {status}")
        print("60-second program timeout passed.")
    elif args.synthetic:
        synthetic()
    elif args.archives:
        regression(args.archives)
    elif args.replay_pilot:
        replay_pilot(args.replay_pilot)
    else:
        check()
