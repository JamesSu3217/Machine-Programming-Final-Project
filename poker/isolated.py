"""Run one WebPPL submission in an offline Linux container with no host mounts."""
import re
import subprocess

from .score import parse

IMAGE = "poker-webppl:0.9.15"


def execute(source):
    fence = re.fullmatch(r"\x60{3}(?:webppl|wppl|javascript|js)?\s*(.*?)\s*\x60{3}",
                         source.strip(), re.S | re.I)
    code = fence[1] if fence else source
    if not code.strip():
        return "missing_output", ""
    cmd = ["docker", "run", "--rm", "--pull=never", "--network=none", "--read-only",
           "--user=1000:1000", "--cap-drop=ALL", "--security-opt=no-new-privileges",
           "--pids-limit=64", "--memory=512m", "--cpus=1", "--log-driver=none",
           "--tmpfs=/tmp:rw,nosuid,nodev,noexec,size=16m,mode=1777", "-i", IMAGE]
    proc = subprocess.run(cmd, input=code.encode(), capture_output=True, timeout=80)
    if proc.returncode in (125, 126, 127):
        raise RuntimeError("Docker infrastructure failed. Check the image and daemon.")
    if proc.returncode == 124:
        return "timeout", ""
    if proc.returncode:
        # Esprima reports malformed source as "Error: Line N: ..." in WebPPL 0.9.15.
        syntax = b"SyntaxError" in proc.stderr or (
            b"/esprima/" in proc.stderr and re.search(rb"(?m)^Error: Line \d+:", proc.stderr))
        return ("syntax" if syntax else "runtime"), ""
    out = proc.stdout.decode("utf-8", errors="replace")
    if len(proc.stdout) > 65536:
        return "invalid_output", ""
    if "RESULT_JSON:" not in out:
        return "missing_output", out
    try:
        parse(out, "webppl", "strict")
    except (ValueError, RecursionError):
        return "invalid_output", out
    return "ok", out


def preflight():
    status, _ = execute("""console.log('RESULT_JSON:{"win":1,"tie":0,"lose":0}');""")
    if status != "ok":
        raise RuntimeError("WebPPL container self-test failed. No calls sent.")


if __name__ == "__main__":
    preflight()
    print("Isolated WebPPL self-test passed.")
