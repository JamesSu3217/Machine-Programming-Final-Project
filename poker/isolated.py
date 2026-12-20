"""Run one WebPPL submission in an offline Linux container with no host mounts."""
import json
import re
import secrets
import subprocess

from . import v3
from .benchmark import OUTCOMES
from .score import parse

IMAGE = "poker-webppl:0.9.15-v2"


def execute(source):
    # Strip one complete fence, including its entire language label (even "webp").
    # Never select a candidate from multiple submissions.
    code = source.strip()
    if code.startswith("```"):
        fence = re.fullmatch(r"```[ \t]*[\w.+-]*[ \t]*\r?\n(.*?)\r?\n?[ \t]*```", code, re.S)
        if not fence or "```" in fence[1]:
            return "invalid_output", "Ambiguous or incomplete code fence"
        code = fence[1].strip()
    if not code.strip():
        return "missing_output", ""
    status, out = _container(code)
    if status != "ok":
        return status, out
    if "RESULT_JSON:" not in out:
        return "missing_output", out
    try:
        parse(out, "webppl", "strict")
    except (ValueError, RecursionError):
        return "invalid_output", out
    return "ok", out


def _container(code):
    cmd = ["docker", "run", "--rm", "--pull=never", "--network=none", "--read-only",
           "--user=1000:1000", "--cap-drop=ALL", "--security-opt=no-new-privileges",
           "--pids-limit=64", "--memory=512m", "--cpus=1", "--log-driver=none",
           "--tmpfs=/tmp:rw,nosuid,nodev,noexec,size=16m,mode=1777", "-i", IMAGE]
    try:
        proc = subprocess.run(cmd, input=code.encode(), capture_output=True, timeout=80)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Docker client timed out beyond the program limit") from None
    if proc.returncode in (125, 126, 127):
        raise RuntimeError("Docker infrastructure failed. Check the image and daemon.")
    if proc.returncode == 124:
        return "timeout", ""
    if proc.returncode:
        # Esprima reports malformed source as "Error: Line N: ..." in WebPPL 0.9.15.
        syntax = b"SyntaxError" in proc.stderr or (
            b"/esprima/" in proc.stderr and re.search(rb"(?m)^Error: Line \d+:", proc.stderr))
        # Bounded stderr plus failure stdout. Store locally, never forward verbatim.
        return ("syntax" if syntax else "runtime"), proc.stderr.decode("utf-8", errors="replace")
    out = proc.stdout.decode("utf-8", errors="replace")
    if len(proc.stdout) > 65536:
        return "invalid_output", "Output exceeded 65536 bytes"
    return "ok", out


def execute_model(code, case):
    if not v3.MODEL.search(code):
        return "missing_output", "Missing zero-argument model"
    marker = "POKER_" + secrets.token_hex(16) + ":"
    status, out = _container(v3.harness(code, case, marker))
    if status != "ok":
        return status, out
    if not out.strip().startswith(marker) or out.count(marker) != 1:
        return "invalid_output", out
    try:
        # The WebPPL CLI echoes the final console.log return value.
        entries = json.loads(out.strip()[len(marker):].removesuffix("\nundefined"))
        if not isinstance(entries, list) or not 1 <= len(entries) <= 3:
            raise ValueError
        dist = {}
        for pair in entries:
            if not isinstance(pair, list) or len(pair) != 2 or pair[0] not in OUTCOMES or pair[0] in dist:
                raise ValueError
            dist[pair[0]] = pair[1]
        result = "RESULT_JSON:" + json.dumps({k: dist.get(k, 0) for k in OUTCOMES}, allow_nan=False)
        parse(result, "webppl", "v3")
    except (ValueError, RecursionError, TypeError):
        return "invalid_output", out
    return "ok", result


def preflight():
    status, _ = execute_model("var model = function() { return 'win'; };", {"hands": []})
    if status != "ok":
        raise RuntimeError("WebPPL container self-test failed. No calls sent.")


if __name__ == "__main__":
    preflight()
    print("Isolated WebPPL self-test passed.")
