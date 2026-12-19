"""Explicit offline integration check against the real WebPPL image."""
import json
from fractions import Fraction

from .benchmark import DATA, ROOT, oracle, read_rows
from .isolated import execute, preflight
from .score import parse


def check():
    preflight()
    cases = read_rows(DATA / "cases.jsonl")
    answers = read_rows(DATA / "answers.jsonl")
    if len(cases) != 48 or len(answers) != len(cases):
        raise ValueError("Expected 48 paired reference cases")
    # Reuse the trusted solver with one case per container and the model output format.
    source = (ROOT / "reference.wppl").read_text(encoding="utf-8")
    solver, marker, _ = source.rpartition("console.log('RESULT_JSON:'")
    if not marker:
        raise ValueError("Reference program output changed")
    worst = 0
    for case, answer in zip(cases, answers, strict=True):
        if answer != oracle(case):
            raise ValueError(f"Stale answer for {case['id']}")
        program = solver + "var r = solve(JSON.parse(" + json.dumps(json.dumps(case)) + "));\n"
        program += "console.log('RESULT_JSON:' + JSON.stringify({win:r.win,tie:r.tie,lose:r.lose}));"
        status, stdout = execute(program)
        if status != "ok":
            raise RuntimeError(f"{case['id']} failed with {status}")
        values = parse(stdout, "webppl", "strict")
        error = max(abs(values[k] - float(Fraction(v))) for k, v in answer["posterior"].items())
        if error >= 1e-10:
            raise ValueError(f"{case['id']} probability error {error}")
        worst = max(worst, error)
    print(f"{len(cases)} isolated reference cases passed. Maximum error {worst:.3g}.")
    for expected, program in [
        ("syntax", "var a = ;"),
        ("runtime", "missingFunction(1);"),
        ("missing_output", "console.log('hello');"),
        ("invalid_output", """console.log('RESULT_JSON:{"win":2,"tie":0,"lose":0}');"""),
    ]:
        actual, _ = execute(program)
        if actual != expected:
            raise RuntimeError(f"Expected {expected}, received {actual}")
    print("All four failure categories passed.")


if __name__ == "__main__":
    check()
