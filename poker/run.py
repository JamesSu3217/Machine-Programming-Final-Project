"""Opt-in native experiment runner. Default action is a plan inspection."""
import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic

from . import isolated, native
from .benchmark import read_rows
from .plan import load_config, repair_prompt
from .score import checked_plan, evaluate, score

REPAIRABLE = {"syntax", "runtime", "timeout", "missing_output", "invalid_output"}


def append(path, record):
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, ensure_ascii=True) + "\n")


def history(path):
    return read_rows(path) if path.exists() else []


def collect(directory, requests, name, limit, url, key):
    """One writer per plan. Journal returned text before isolated execution."""
    calls = directory / "calls.jsonl"
    results = directory / "responses.jsonl"
    replies = history(calls)
    attempts = history(results)
    list(evaluate(requests, attempts, 2))  # reject foreign IDs or broken repair histories
    completed = defaultdict(list)
    for a in attempts:
        completed[a["request_id"]].append(a)
    saved = {(r["request_id"], r["attempt"]): r for r in replies}
    if len(saved) != len(replies):
        raise ValueError("Duplicate replies")
    if any(r["endpoint"] != url for r in replies if r["provider"] == name):
        raise ValueError("Cannot mix provider endpoints within a model")
    sent = 0
    for r in requests:
        if r["model"] != native.PROVIDERS[name][0]:
            continue
        rid = r["request_id"]
        messages = [{"role": "user", "content": r["prompt"]}]
        direct = r["method"] == "direct"
        for n in range(1, 2 if direct else 4):
            reply = saved.get((rid, n))
            if reply and reply["prompt_sha256"] != r["prompt_sha256"]:
                raise ValueError("Prompt changed since checkpoint")
            if len(completed[rid]) >= n:
                item = completed[rid][n-1]
                if not reply or item["attempt"] != n:
                    raise ValueError("Missing or disordered checkpoint")
            else:
                if not reply:
                    if sent >= limit:
                        return sent
                    started = datetime.now(timezone.utc).isoformat()
                    t0 = monotonic()
                    try:
                        response = native.send(name, url, key, r, messages)
                    except Exception as exc:
                        append(directory / "failures.jsonl",
                               dict(request_id=rid, attempt=n, called_at=started,
                                    error_type=type(exc).__name__, endpoint=url))
                        raise
                    sent += 1
                    reply = dict(request_id=rid, attempt=n, provider=name, model_id=r["model_id"],
                                 prompt_sha256=r["prompt_sha256"], endpoint=url, called_at=started,
                                 latency_s=round(monotonic()-t0, 3), input=messages[-1]["content"],
                                 **response)
                    append(calls, reply)
                if reply["stop_reason"] in ("length", "max_tokens"):
                    status, text = "truncated", ""
                elif direct:
                    status, text = "ok", reply["response"]
                else:
                    status, text = isolated.execute(reply["response"])
                item = dict(request_id=rid, attempt=n, status=status, text=text)
                append(results, item)
                print(rid, n, status, flush=True)
            if direct or item["status"] not in REPAIRABLE:
                break
            messages.extend([{"role": "assistant", "content": reply["response"] or "(empty)"},
                             {"role": "user", "content": repair_prompt("webppl", item["status"])}])
    return sent


def run(directory, name, live=False, max_calls=None):
    cfg, requests = checked_plan(directory)
    expected = load_config()
    if (cfg != expected or cfg["samples"] != 1 or cfg["max_repairs"] != 2 or cfg["python_control"]
            or cfg["max_tokens"] != {"off": 16000, "on": 64000} or cfg["budget_usd"] is not None):
        raise ValueError("Live runner supports only the checked-in one-sample native protocol")
    rows = [r for r in requests if r["model"] == native.PROVIDERS[name][0]]
    if not rows or any(r["route"] != "native" or r["temperature"] is not None for r in rows):
        raise ValueError("Expected native settings")
    print(f"{name}: {len(rows)} initial calls, at most {len(rows)*2} including WebPPL repairs.")
    if not live:
        print("Dry run. No keys read or requests sent.")
        return
    if not max_calls or max_calls < 1:
        raise ValueError("Supply a positive --max-calls per invocation. This is not a dollar cap.")
    isolated.preflight()
    url, key = native.credentials(name)
    lock = directory / "writer.lock"
    lock.touch(exist_ok=False)
    try:
        sent = collect(directory, requests, name, max_calls, url, key)
        print(f"{sent} new replies. Inspect calls.jsonl and usage before continuing.")
        score(directory, directory / "responses.jsonl")
    finally:
        lock.unlink()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--model", choices=list(native.PROVIDERS), required=True)
    cli.add_argument("--live", action="store_true", help="send billable requests")
    cli.add_argument("--max-calls", type=int, help="maximum new HTTP calls this invocation")
    args = cli.parse_args()
    run(args.directory, args.model, args.live, args.max_calls)
