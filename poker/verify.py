"""Offline validation. Execute only the repository's own WebPPL reference."""
import json
import subprocess
import tempfile
from fractions import Fraction as F
from pathlib import Path

from .benchmark import DATA, ROOT, OUTCOMES, cases, read_rows, oracle, build_positions


def verify(source=False):
    positions = read_rows(DATA / "positions.jsonl")
    if source and build_positions() != positions:
        raise ValueError("Local PokerBench extraction differs from snapshot")
    items = list(cases(positions))
    if len(positions) != 16 or len(items) != 48 or items != read_rows(DATA / "cases.jsonl"):
        raise ValueError("Case snapshot mismatch")
    answers = [oracle(c) for c in items]
    if answers != read_rows(DATA / "answers.jsonl"):
        raise ValueError("Answer snapshot mismatch")
    cli = ROOT / "node_modules/webppl/webppl"
    if not cli.exists():
        raise RuntimeError("Install the pinned WebPPL runtime in poker/ first")
    version = json.loads((cli.parent / "package.json").read_text())["version"]
    if version != "0.9.15":
        raise ValueError("Expected WebPPL 0.9.15")
    with tempfile.TemporaryDirectory() as tmp:
        program = Path(tmp) / "reference.wppl"
        program.write_text("var cases = JSON.parse(" + json.dumps(json.dumps(items)) + ");\n" +
                           (ROOT / "reference.wppl").read_text(), encoding="utf-8")
        proc = subprocess.run(["node", str(cli), str(program)], cwd=tmp,
                              text=True, capture_output=True, timeout=60)
        if proc.returncode:
            raise RuntimeError((proc.stderr or proc.stdout)[-1500:])
        line, = [s for s in proc.stdout.splitlines() if s.startswith("RESULT_JSON:")]
        predictions = json.loads(line.removeprefix("RESULT_JSON:"))
    errors = []
    for a, pred in zip(answers, predictions, strict=True):
        if pred["id"] != a["id"]:
            raise ValueError("Order mismatch")
        for k in OUTCOMES:
            error = abs(pred[k] - float(F(a["posterior"][k])))
            if not error < 1e-10:
                raise ValueError((a["id"], k, error))
            errors.append(error)
    print(f"{len(answers)} references passed, WebPPL {version}, max error {max(errors):.3g}")
