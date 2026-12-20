"""Validate the append-only HTTP and execution journals before spending or reporting."""
import json
import os
from collections import defaultdict

from . import accounting, native, v3
from .benchmark import digest, read_rows
from .score import evaluate, parse

NAMES = {v[0]: k for k, v in native.PROVIDERS.items()}


def append(path, record):
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, ensure_ascii=True, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def history(path):
    if not path.exists():
        return []
    with path.open("rb") as f:
        if f.seek(0, 2):
            f.seek(-1, 2)
            if f.read() != b"\n":
                raise ValueError(f"Inspect interrupted journal {path.name} before resuming")
    return read_rows(path)


def fingerprint(*parts):
    return digest(json.dumps(parts, sort_keys=True, allow_nan=False))


def request_key(cfg, r, n, url, messages):
    return fingerprint(cfg, r, n, url, native.payload(NAMES[r["model"]], r, messages))


def extend(messages, call, item):
    messages.extend([{"role": "assistant", "content": call["response"] or "(empty)"},
                     {"role": "user", "content": v3.feedback(item["status"], item["text"])}])


def terminal(r, item):
    return r["method"] == "direct" or item["status"] == "ok" or item["attempt"] == 3


def index(rows, key):
    result = {key(row): row for row in rows}
    if len(result) != len(rows):
        raise ValueError("Duplicate checkpoint")
    return result


class Journal:
    def __init__(self, directory, cfg, requests):
        self.directory = directory
        self.cfg = cfg
        reservations = history(directory / "reservations.jsonl")
        self.calls = history(directory / "calls.jsonl")
        self.results = history(directory / "responses.jsonl")
        self.failures = history(directory / "failures.jsonl")
        by_id = index(reservations, lambda a: a["reservation"])
        outcomes = index(self.calls + self.failures, lambda a: a["reservation"])
        self.uncertain = set(by_id) - set(outcomes)
        self.endpoints = {}
        self.limits = {}
        self.saved = index(self.calls, lambda a: (a["request_id"], a["attempt"]))
        self.done = index(self.results, lambda a: (a["request_id"], a["attempt"]))
        lookup = index(requests, lambda r: r["request_id"])
        by_trial = defaultdict(list)
        for event in reservations:
            rid = event["request_id"]
            if rid not in lookup or event["provider"] != NAMES[lookup[rid]["model"]]:
                raise ValueError("Unplanned reservation")
            name = event["provider"]
            if self.endpoints.setdefault(name, event["endpoint"]) != event["endpoint"]:
                raise ValueError("Mixed provider endpoints")
            if event["billing"]["provider"] != name:
                raise ValueError("Mismatched billing provider")
            self.limits[name] = event.get("limit_nano")
            by_trial[rid].append(event)
        if not outcomes.keys() <= by_id.keys() or not self.done.keys() <= self.saved.keys():
            raise ValueError("Missing checkpoint")
        for rid, events in by_trial.items():
            r = lookup[rid]
            messages = [dict(role="user", content=r["prompt"])]
            n = 1
            for event in events:
                url = event["endpoint"]
                key = request_key(cfg, r, n, url, messages)
                if not n or n != event["attempt"] or event["key"] != key:
                    raise ValueError("Changed request or inconsistent checkpoint sequence")
                reply = outcomes.get(event["reservation"])
                if not reply:
                    continue
                if any(reply[k] != event[k] for k in ("request_id", "attempt", "provider", "endpoint", "key")):
                    raise ValueError("Mismatched HTTP checkpoint")
                if "kind" in reply:
                    continue
                if reply.get("checksum") != fingerprint({k: v for k, v in reply.items() if k != "checksum"}):
                    raise ValueError("Corrupt reply")
                if reply["input"] != messages[-1]["content"] or reply["model_id"] != r["model_id"]:
                    raise ValueError("Changed request input")
                item = self.done.get((rid, n))
                if not item:
                    n = 0  # Saved reply awaits local grading. No later requests allowed.
                    continue
                if item["reply_sha256"] != fingerprint(reply):
                    raise ValueError("Changed saved reply")
                if item.get("checksum") != fingerprint({k: v for k, v in item.items() if k != "checksum"}):
                    raise ValueError("Corrupt attempt")
                if item["status"] not in ("ok", "syntax", "runtime", "timeout", "missing_output", "invalid_output"):
                    raise ValueError("Invalid execution checkpoint")
                if r["method"] == "direct":
                    if item["text"] != reply["response"] or item["status"] != "ok":
                        raise ValueError("Mismatched Direct text")
                elif item["source"] != v3.source(reply["response"]):
                    raise ValueError("Changed extracted program")
                elif item["status"] == "ok":
                    parse(item["text"], "webppl", "v3")
                if terminal(r, item):
                    n = 0
                else:
                    extend(messages, reply, item)
                    n += 1
        list(evaluate(requests, self.results, cfg["max_repairs"]))
        self.ledger = accounting.ledger(reservations, self.calls, self.failures)
