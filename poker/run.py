"""Concurrent native collection. Without --live only inspect the plan."""
import argparse
import json
import threading
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic, sleep

from . import accounting, isolated, native, styles, v3
from .benchmark import read_rows
from .journal import Journal, NAMES, append, extend, fingerprint, request_key, terminal
from .plan import data_directory, load_config, style_config
from .score import checked_plan, score

WORKERS = {"claude": 2, "gpt": 2, "deepseek": 4, "glm": 3}
MAX_RETRIES = 2


class Scheduler:
    def __init__(self, log, credentials, limits, budgets, workers, docker_jobs):
        self.log, self.credentials = log, credentials
        self.limit, self.provider_limit = limits
        self.workers = {k: min(v, workers or v) for k, v in WORKERS.items()}
        self.docker = threading.BoundedSemaphore(docker_jobs)
        self.lock = threading.Condition()
        self.active, self.sent, self.spent = Counter(), Counter(), Counter()
        self.paused, self.accounts = {}, {}
        self.aborted = False
        for name, (url, _) in credentials.items():
            if log.endpoints.get(name, url) != url:
                raise ValueError("Cannot mix provider endpoints")
            billing, limit = accounting.settings(name, url, budgets.get(name, {}))
            if limit is None and log.limits.get(name) is not None:
                raise ValueError(f"Re-supply the {name} currency budget before resuming")
            self.accounts[name] = billing, limit
            for entry in log.ledger:
                if entry["provider"] == name:
                    if any(entry[k] != billing[k] for k in ("account", "currency")):
                        raise ValueError("Cannot change account label or currency in a plan")
                    self.spent[name] += entry["estimate_nano"] + entry["held_nano"]

    def reserve(self, name, r, n, messages, queued):
        url, _ = self.credentials[name]
        billing, cap = self.accounts[name]
        amount = accounting.reserve(billing, native.payload(name, r, messages), r["token_limit"])
        with self.lock:
            while self.active[name] >= self.workers[name] and not self.aborted:
                self.lock.wait()
            if (self.aborted or name in self.paused or self.sent.total() >= self.limit or
                    self.sent[name] >= self.provider_limit):
                return None
            if cap is not None and self.spent[name] + amount > cap:
                print(f"{name} currency allowance unavailable for {r['request_id']}", flush=True)
                return None
            event = dict(request_id=r["request_id"], attempt=n, provider=name, endpoint=url,
                         reservation=uuid.uuid4().hex, key=request_key(self.log.cfg, r, n, url, messages),
                         called_at=datetime.now(timezone.utc).isoformat(), queue_s=round(monotonic()-queued, 4))
            append(self.log.directory / "reservations.jsonl",
                   dict(event, billing=billing, allowance_nano=amount, limit_nano=cap))
            self.active[name] += 1
            self.sent[name] += 1
            self.spent[name] += amount
            return event, amount

    def request(self, name, r, n, messages, queued):
        url, key = self.credentials[name]
        for retry in range(MAX_RETRIES + 1):
            reserved = self.reserve(name, r, n, messages, queued)
            if reserved is None:
                return None
            event, amount = reserved
            start = monotonic()
            try:
                response = native.send(name, url, key, r, messages)
            except (native.TransportError, OSError) as exc:
                kind = getattr(exc, "kind", "transient")
                with self.lock:
                    if kind == "rate":
                        self.workers[name] = max(1, self.workers[name] - 1)
                    if kind in ("auth", "funds", "request", "decode"):
                        self.paused[name] = kind
                    if kind in ("rate", "auth", "funds", "request"):
                        self.spent[name] -= amount
                    append(self.log.directory / "failures.jsonl",
                           dict(event, kind=kind, http_status=getattr(exc, "status", None),
                                latency_s=round(monotonic()-start, 4), workers=self.workers[name]))
                    print(name, kind, "workers", self.workers[name], flush=True)
                if kind not in ("rate", "transient") or retry == MAX_RETRIES:
                    return None
            else:
                reply = dict(event, model_id=r["model_id"], prompt_sha256=r["prompt_sha256"],
                             input=messages[-1]["content"], latency_s=round(monotonic()-start, 4),
                             **response)
                with self.lock:
                    reply["checksum"] = fingerprint(reply)
                    append(self.log.directory / "calls.jsonl", reply)
                    cost = accounting.price(self.accounts[name][0]["rates"], reply.get("usage"))
                    if cost is not None:
                        self.spent[name] += cost - amount
                return reply
            finally:
                with self.lock:
                    self.active[name] -= 1
                    self.lock.notify_all()
            queued = monotonic()
            sleep(2 ** (retry + 1))

    def grade(self, r, reply):
        text = reply["response"]
        item = dict(request_id=r["request_id"], attempt=reply["attempt"], status="ok", text=text,
                    reply_sha256=fingerprint(reply), truncated=reply["stop_reason"] in ("length", "max_tokens"),
                    docker_s=0, docker_queue_s=0, format_compliant=v3.compliant(text, r["method"]))
        if r["method"] == "webppl":
            item["source"] = v3.source(text)
            wait = monotonic()
            with self.docker:
                start = monotonic()
                item["docker_queue_s"] = round(start-wait, 4)
                item["status"], item["text"] = isolated.execute_model(item["source"], self.cases[r["case_id"]])
                item["docker_s"] = round(monotonic()-start, 4)
            if item["status"] != "ok":
                item["diagnostic"] = v3.feedback(item["status"], item["text"])
        with self.lock:
            item["checksum"] = fingerprint(item)
            append(self.log.directory / "responses.jsonl", item)
            print(r["request_id"], item["attempt"], item["status"], flush=True)
        return item

    def trial(self, r, queued):
        messages = [dict(role="user", content=r["prompt"])]
        for n in range(1, 4):
            key = (r["request_id"], n)
            reply = self.log.saved.get(key) or self.request(NAMES[r["model"]], r, n, messages, queued)
            if not reply:
                return
            item = self.log.done.get(key) or self.grade(r, reply)
            if terminal(r, item):
                return
            extend(messages, reply, item)
            queued = monotonic()

    def collect(self, rows):
        self.cases = {c["id"]: c for c in read_rows(data_directory(self.log.cfg) / "cases.jsonl")}
        # Resume interrupted trials before taking new initial calls.
        started = {rid for rid, _ in self.log.saved}
        complete = {r["request_id"] for r in rows for n in range(1, 4)
                    if (a := self.log.done.get((r["request_id"], n))) and terminal(r, a)}
        pending = [r for r in rows if r["request_id"] not in complete]
        pending.sort(key=lambda r: r["request_id"] not in started)
        pools = {name: ThreadPoolExecutor(self.workers[name]) for name in self.credentials}
        try:
            futures = [pools[NAMES[r["model"]]].submit(self.trial, r, monotonic()) for r in pending]
            for future in as_completed(futures):
                future.result()
        finally:
            with self.lock:
                self.aborted = True
                self.lock.notify_all()
            for pool in pools.values():
                pool.shutdown(cancel_futures=True)
        print("New HTTP calls", dict(self.sent), "Paused providers", self.paused)


def run(directory, name, live=False, max_calls=None, position=None, *, per_provider=None,
        budgets=None, workers=None, docker_jobs=2, retry_uncertain=False):
    cfg, requests = checked_plan(directory)
    supplement = cfg.get("dataset") == styles.DATASET
    expected = style_config() if supplement else load_config()
    if (cfg != expected or cfg.get("protocol") != "poker-v3" or cfg["samples"] != 1
            or cfg["max_repairs"] != 2 or cfg["python_control"] or cfg["temperature"] is not None
            or cfg["max_tokens"] != {"off": 16000, "on": 64000} or cfg["budget_usd"] is not None
            or cfg["timeout_s"] != {"off": 600, "on": 1800}):
        raise ValueError("Live runner supports only the checked-in one-sample native protocol")
    if supplement and live and not position:
        raise ValueError("Select a single supplement split with --position pilot or evaluation, or one board")
    names = list(WORKERS) if name == "all" else name.split(",")
    if not set(names) <= WORKERS.keys() or len(set(names)) != len(names):
        raise ValueError("Select unique native providers or all")
    rows = [r for r in requests if NAMES[r["model"]] in names and
            (not position or position in (r["position_id"], r["split"]))]
    if not rows or any(r["route"] != "native" for r in rows):
        raise ValueError("Expected native settings and matching position")
    print(f"{len(rows)} planned initial generations, up to {len(rows)*2} including repairs before retries.")
    if not live:
        print("Dry run. No keys read or requests sent.")
        return
    if not max_calls or any(type(x) is not int or x < 1 for x in
                            (max_calls, per_provider if per_provider is not None else max_calls,
                             workers if workers is not None else 1, docker_jobs)):
        raise ValueError("Supply a positive --max-calls and positive worker and provider limits")
    if budgets and not budgets.keys() <= WORKERS.keys():
        raise ValueError("Unknown budget provider")
    lock = directory / "writer.lock"
    lock.touch(exist_ok=False)
    try:
        log = Journal(directory, cfg, requests)
        if log.uncertain and not retry_uncertain:
            raise ValueError("Unresolved HTTP reservations. Check charges before --retry-uncertain.")
        isolated.preflight()
        credentials = {}
        for provider in names:
            try:
                credentials[provider] = native.credentials(provider)
            except ValueError:
                print(f"{provider} paused for missing or invalid credentials.")
        if not credentials:
            raise ValueError("No selected provider has configured credentials")
        scheduler = Scheduler(log, credentials, (max_calls, per_provider or max_calls),
                              budgets or {}, workers, docker_jobs)
        scheduler.collect(rows)
        score(directory, directory / "responses.jsonl")
    finally:
        lock.unlink()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--model", required=True, help="all or comma-separated claude,gpt,deepseek,glm")
    cli.add_argument("--position", help="one position, pilot or evaluation")
    cli.add_argument("--live", action="store_true", help="send billable requests")
    cli.add_argument("--max-calls", type=int, help="global HTTP cap for this invocation, including retries")
    cli.add_argument("--per-provider", type=int, help="additional per-provider HTTP cap for this invocation")
    cli.add_argument("--budgets", type=Path, help="provider settings and optional cumulative currency limits")
    cli.add_argument("--workers", type=int, help="lower the maximum workers per provider")
    cli.add_argument("--docker-jobs", type=int, default=2)
    cli.add_argument("--retry-uncertain", action="store_true", help="accept possible duplicate charges after a crash")
    args = cli.parse_args()
    run(args.directory, args.model, args.live, args.max_calls, args.position,
        per_provider=args.per_provider, workers=args.workers, docker_jobs=args.docker_jobs,
        budgets=json.loads(args.budgets.read_text(encoding="utf-8")) if args.budgets else None,
        retry_uncertain=args.retry_uncertain)
