"""Scheme-B mini comparison on the 16 pilot problems: answer directly vs. write WebPPL (with error feedback).

Modes (--modes, default both):
  direct  The model reasons in words, writes no code, and ends with `FINAL ANSWER: <number>`, the problem's
          key probability (the `question` field). Correct if within max(0.0005, 2% of the true value).
  repair  The model writes a WebPPL program, with the same prompt as pilot/. If the program cannot run
          (syntax or runtime error, no `model`, timeout, no code), the error message is sent back and the
          model may fix it, up to --max-retries times. A program that runs but gives a wrong distribution
          gets no feedback (that would leak the answer). The final program is graded like pilot/ (whole
          distribution) and also on the key probability, so both modes are compared on the same number.

Problems and reference answers come from ../pilot/problems (--set pilot, the default) or from hard/ (--set hard,
harder problems written for this comparison). Model settings and API keys always come from ../pilot.
--set bench uses ../build_problems/problem_set; its problems carry a `variant` (main, sweep, e4_original, e4_numbers),
and only --variants (default: main) are run. A problem's optional `modes` list limits the modes it is run in (the E4
versions are direct-answer only and have no reference program).

Examples:
  python3 run_b.py --samples 3 --temperature 1.0 --seed-run ../pilot/results/20261029-171104
  python3 run_b.py --resume                     # continue the latest run: skip finished items, retry API errors
  python3 run_b.py --set hard --models claude-sonnet,claude-sonnet-think --samples 3 --timeout 120
  python3 run_b.py --models mock-b-perfect,mock-b-fix --out results/_test   # offline test

--seed-run reuses the programs of an earlier pilot run as the first repair attempt (only when the prompt
and temperature are identical), so only the retries cost new calls.

Stopping one setting (2026-12-05): if the file <run>/stop/<setting name> exists (budget_monitor.py writes it when
a setting's spending passes its limit), the run starts no new item for that setting; items already under way finish,
and the other settings go on. Items that were not started leave no file, so removing the stop file and running the
same command again continues them.

Concurrency (2026-12-04): each model (the provider's model ID, so a family's thinking-off and thinking-on configs share
one limit) gets its own pool of parallel requests, starting at the highest level that probe_concurrency.py found for it
(concurrency.json, --concurrency; models it does not list start at --jobs). When the provider answers "too many
requests" or "overloaded" (HTTP 429/529), that model drops one level (128, 64, 32, 16, 8, 4, 2, 1) at most once every
30 seconds, and the request is retried as before; every drop is printed and logged in <run>/concurrency_log.jsonl.
WebPPL programs run at most as many at a time as the machine has CPU cores.
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import os
import re
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.join(os.path.dirname(HERE), "pilot")
sys.path.insert(0, PILOT)

import grader      # noqa: E402  (from ../pilot)
import prompts     # noqa: E402
import providers   # noqa: E402

RESULTS = os.path.join(HERE, "results")
SETS = {"pilot": os.path.join(PILOT, "problems"), "hard": os.path.join(HERE, "hard"),
        "bench": os.path.join(os.path.dirname(HERE), "build_problems", "problem_set")}   # --set name -> problem folder
RUN_NAME = re.compile(r"^\d{8}-\d{6}$")
CONCURRENCY = os.path.join(HERE, "concurrency.json")
LEVELS = (1, 2, 4, 8, 16, 32, 64, 128)     # concurrency levels; a rate-limit reply drops a model one level


class Limiter:
    """How many requests one model may have in flight. step_down() lowers it one level (at most once per 30 s, so the
    many requests already in flight at the old level do not drop it several levels at once)."""

    def __init__(self, model, start, log_path=None):
        self.model, self.limit, self.active = model, max(1, start), 0
        self.cond = threading.Condition()
        self.last_drop, self.log_path, self.drops = 0.0, log_path, []

    def __enter__(self):
        with self.cond:
            while self.active >= self.limit:
                self.cond.wait()
            self.active += 1

    def __exit__(self, *exc):
        with self.cond:
            self.active -= 1
            self.cond.notify_all()

    def step_down(self, status, message):
        with self.cond:
            now = time.time()
            if now - self.last_drop < 30 or self.limit <= 1:
                return
            lower = max([x for x in LEVELS if x < self.limit] or [1])
            rec = {"time": datetime.datetime.now().isoformat(timespec="seconds"), "model": self.model, "from": self.limit,
                   "to": lower, "status": status, "message": (message or "")[:300]}
            self.limit, self.last_drop = lower, now
            self.drops.append(rec)
        print("  [concurrency] %s: HTTP %s, %d -> %d requests at once" % (self.model, status, rec["from"], lower), flush=True)
        if self.log_path:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")


LIMITERS = {}                                   # model ID -> Limiter (set up in main)
PROGRAM_SLOTS = threading.Semaphore(max(2, os.cpu_count() or 4))   # WebPPL runs at once
MODES = ("direct", "repair")
RUN_ERRORS = {"syntax_error", "runtime_error", "no_model", "timeout", "no_code"}   # what the model gets told about
# A request that gets no reply within the config's timeout is a failed try like a program that does not run, and the
# same 3 tries in all apply (Yibo, 2026-12-04); after the last one the item counts as wrong, status "api_timeout", and
# --resume does not retry it (only "api_error", a failure on the provider's side, is retried).
TRY_AGAIN = RUN_ERRORS | {"api_timeout"}
TIMEOUT_KEY = {"status": "api_timeout", "value": None, "abs_error": None}

DIRECT_SYSTEM = "You are an expert in probability."
DIRECT_TEMPLATE = """Answer the following probability question. You may reason step by step, but do not write or run any code.

Problem:
{description}

Question: {question}

Give the answer as a decimal number with at least 4 significant digits.
End your reply with a final line of the form:
FINAL ANSWER: <number>"""

FEEDBACK_TEMPLATE = """I ran your program with WebPPL 0.9.15 (exact enumeration on `model`) and it failed:

{error}

Please fix the program. All the earlier requirements still apply. Reply with the complete corrected program in exactly one code block: ```javascript ... ```"""

# Offline fake models for selftest_b.py. 'perfect' answers correctly; 'fix' gives a wrong direct answer and
# a broken first program, then the reference program once it is shown the error.
MOCKS = [{"name": "mock-b-perfect", "provider": "mock_b", "behavior": "perfect", "model": "mock"},
         {"name": "mock-b-fix", "provider": "mock_b", "behavior": "fix", "model": "mock"},
         {"name": "mock-b-slow", "provider": "mock_b", "behavior": "slow", "model": "mock"}]   # times out on the first try

# ---------------------------------------------------------------- direct answers

NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def parse_number(s):
    s = s.strip().rstrip(".").replace(",", "")
    m = re.fullmatch(r"(%s)\s*/\s*(%s)" % (NUM, NUM), s)
    if m:
        return float(m.group(1)) / float(m.group(2))
    m = re.fullmatch(r"(%s)\s*%%" % NUM, s)
    if m:
        return float(m.group(1)) / 100.0
    if re.fullmatch(NUM, s):
        return float(s)
    return None


def extract_answer(text):
    """The number after the last 'FINAL ANSWER:' (decimals, fractions like 13/27, and percents)."""
    if not text:
        return None
    for hit in reversed(re.findall(r"FINAL ANSWER\s*[:：]\s*\**\s*([^\n*]+)", text, re.I)):
        m = re.search(r"(%s\s*/\s*%s|%s\s*%%|%s)" % (NUM, NUM, NUM, NUM), hit)
        if m:
            v = parse_number(m.group(1))
            if v is not None:
                return v
    return None


def tolerance(truth):
    """Absolute tolerance on the key probability: 2% relative, but at least 0.0005."""
    return max(0.0005, 0.02 * abs(truth))


def grade_value(truth, value):
    if value is None:
        return {"status": "no_answer", "value": None, "abs_error": None}
    err = abs(value - truth)
    return {"status": "pass" if err <= tolerance(truth) else "wrong_answer", "value": value,
            "abs_error": round(err, 6)}


def key_of_program(code, problem, truth):
    """Key probability computed from a program that runs (None if it does not run or the query fails)."""
    with PROGRAM_SLOTS:
        r = grader.run_program(code, query=problem["query"])
    return grade_value(truth, r["query_value"] if r["ok"] else None)

# ---------------------------------------------------------------- calling models


def mock_reply(cfg, mode, messages, ctx):
    good = cfg["behavior"] in ("perfect", "slow")
    if mode == "direct":
        return "Reasoning...\nFINAL ANSWER: %s" % (ctx["answer"] if good else 0.5)
    if good or len(messages) > 1:
        return "```javascript\n%s\n```" % ctx["reference"]
    return "```javascript\nvar model = function() { var x = flip(0.5); x = true; return x; };\n```"


def call(cfg, system, messages, temperature, mode, ctx):
    """One model call; the reply also records when the call started (DeepSeek's price depends on the hour)."""
    called_at = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    if cfg["provider"] == "mock_b":
        if cfg.get("behavior") == "slow" and ctx.get("try", 0) == 0:
            raise providers.ProviderTimeout("mock: no reply on the first try")
        resp = {"text": mock_reply(cfg, mode, messages, ctx), "usage": None, "stop_reason": "mock", "latency_s": 0}
    else:
        cfg = dict(cfg, retry_timeouts=False)       # a timeout is a failed try here, not retried inside providers
        lim = LIMITERS.get(cfg.get("model"))
        if lim is None:
            resp = providers.complete(cfg, system, messages, temperature)
        else:
            with lim:
                called_at = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
                resp = providers.complete(cfg, system, messages, temperature, on_limit=lim.step_down)
    resp["called_at"] = called_at
    return resp


def error_message(grade):
    s = grade["status"]
    if s == "timeout":
        return "The program did not finish within the time limit (it may enumerate too many possibilities)."
    if s == "no_code":
        return "I could not find a code block with your program in the reply."
    return grade.get("detail") or s


def attempt_record(text_in, resp, code, grade, key):
    return {"input": text_in, "response": resp.get("text"), "usage": resp.get("usage"),
            "latency_s": resp.get("latency_s"), "stop_reason": resp.get("stop_reason"), "called_at": resp.get("called_at"),
            "code": code, "grade": grade, "key": key}


def latest_run():
    if not os.path.isdir(RESULTS):
        return None
    runs = sorted(d for d in os.listdir(RESULTS) if RUN_NAME.match(d) and os.path.isdir(os.path.join(RESULTS, d)))
    return os.path.join(RESULTS, runs[-1]) if runs else None


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modes", default="direct,repair", help="comma-separated: direct, repair")
    ap.add_argument("--set", default="pilot", choices=sorted(SETS), help="problem set: pilot (16 problems), hard (10), or bench (the benchmark built in ../build_problems/problem_set)")
    ap.add_argument("--models", help="comma-separated model names from ../pilot/models.json (default: enabled ones)")
    ap.add_argument("--problems", help="comma-separated problem IDs (default: all)")
    ap.add_argument("--variants", default="main", help="comma-separated problem variants to run (problems without a variant count as main): main, sweep, e4_original, e4_numbers")
    ap.add_argument("--samples", type=int, default=1, help="samples per (mode, model, problem)")
    ap.add_argument("--samples-by-tier", help="samples per problem by its tier, e.g. T1=1,T2=1,T3=3,T4=3 (PLAN.md section 6); "
                    "problems whose tier is not listed get --samples")
    ap.add_argument("--temperature", type=float, default=None, help="override each model's temperature")
    ap.add_argument("--max-retries", type=int, default=2, help="repair mode: error-feedback rounds after the first program")
    ap.add_argument("--seed-run", help="pilot run folder whose programs serve as the first repair attempt")
    ap.add_argument("--out", help="run folder (default: a new results/<YYYYMMDD-HHMMSS>)")
    ap.add_argument("--resume", action="store_true", help="continue the latest run in results/")
    ap.add_argument("--jobs", type=int, default=4, help="parallel requests per model when --concurrency does not list it")
    ap.add_argument("--concurrency", default=CONCURRENCY, help="JSON from probe_concurrency.py with each model's highest "
                    "concurrency (default: concurrency.json here; 'none' to give every model --jobs)")
    ap.add_argument("--tol", type=float, default=1e-3, help="TV-distance threshold for a correct program")
    ap.add_argument("--timeout", type=int, default=60, help="seconds allowed to run one program")
    ap.add_argument("--force", action="store_true", help="redo items that already have results")
    args = ap.parse_args()

    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    if not modes or set(modes) - set(MODES):
        sys.exit("--modes must be a comma-separated subset of: %s" % ", ".join(MODES))
    providers.load_env(os.path.join(PILOT, ".env"))
    prob_dir = SETS[args.set]
    problems = load_json(os.path.join(prob_dir, "problems.json"))
    truth = load_json(os.path.join(prob_dir, "truth.json"))
    configs = load_json(os.path.join(PILOT, "models.json"))["models"] + MOCKS
    if args.models:
        by_name = {c["name"]: c for c in configs}
        wanted = [m.strip() for m in args.models.split(",") if m.strip()]
        missing = [w for w in wanted if w not in by_name]
        if missing:
            sys.exit("unknown model name(s): %s" % ", ".join(missing))
        models = [by_name[w] for w in wanted]
    else:
        models = [c for c in configs if c.get("enabled")]
    if args.problems:
        ids = [p.strip() for p in args.problems.split(",") if p.strip()]
        unknown = sorted(set(ids) - set(p["id"] for p in problems))
        if unknown:
            sys.exit("unknown problem ID(s): %s" % ", ".join(unknown))
        problems = [p for p in problems if p["id"] in ids]
    variants = {v.strip() for v in args.variants.split(",") if v.strip()}
    problems = [p for p in problems if p.get("variant", "main") in variants]
    if not problems:
        sys.exit("no problems left after --problems / --variants")
    if args.seed_run and not os.path.isdir(args.seed_run):
        sys.exit("--seed-run: no such folder: %s" % args.seed_run)

    if args.out:
        out = args.out
    elif args.resume:
        out = latest_run() or sys.exit("--resume: no earlier run in results/ (for --out runs, pass the same --out)")
    else:
        out = os.path.join(RESULTS, datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    os.makedirs(out, exist_ok=True)
    marker = os.path.join(out, "problem_set.txt")   # one run folder holds one problem set
    if os.path.exists(marker):
        held = open(marker).read().strip()
        if held and held != args.set:
            sys.exit("%s holds results for problem set %r, not %r: use a new --out" % (out, held, args.set))
    else:
        with open(marker, "w") as f:
            f.write(args.set + "\n")
    refs = {p["id"]: open(os.path.join(prob_dir, "reference", p["id"] + ".wppl"), encoding="utf-8").read()
            for p in problems if "repair" in p.get("modes", MODES)}

    by_tier = {}
    for part in (args.samples_by_tier or "").split(","):
        if part.strip():
            t, _, n = part.partition("=")
            by_tier[t.strip()] = int(n)

    def samples_for(p):
        return by_tier.get(p.get("tier"), args.samples)

    tasks = []
    for mode in modes:
        for cfg in models:
            os.makedirs(os.path.join(out, mode, cfg["name"]), exist_ok=True)
            for p in problems:
                if mode not in p.get("modes", MODES):
                    continue
                for k in range(samples_for(p)):
                    path = os.path.join(out, mode, cfg["name"], "%s__%d.json" % (p["id"], k))
                    if os.path.exists(path) and not args.force:
                        try:
                            if load_json(path)["grade"]["status"] != "api_error":
                                continue
                        except Exception:
                            pass
                    tasks.append((mode, cfg, p, k, path))

    print("output: %s" % out)
    if by_tier:
        print("samples by tier: %s (others: %d)" % (", ".join("%s=%d" % kv for kv in sorted(by_tier.items())), args.samples))
    print("%d tasks to run (modes: %s; %d models x %d problems x %d samples)" % (
        len(tasks), ",".join(modes), len(models), len(problems), args.samples) if not by_tier else
          "%d tasks to run (modes: %s; %d models x %d problems, samples by tier)" % (len(tasks), ",".join(modes), len(models), len(problems)))
    lock = threading.Lock()
    counter = {"done": 0, "calls": 0}

    def temperature_for(cfg):
        t = args.temperature if args.temperature is not None else cfg.get("temperature")
        return None if cfg.get("sampling_params") is False else t

    def seed_attempt(cfg, p, k, prompt, temperature):
        if not args.seed_run:
            return None
        path = os.path.join(args.seed_run, cfg["name"], "%s__%d.json" % (p["id"], k))
        if not os.path.exists(path):
            return None
        rec = load_json(path)
        if rec["grade"]["status"] == "api_error" or rec.get("prompt") != prompt or rec.get("temperature") != temperature:
            return None
        code = grader.extract_code(rec.get("response") or "")
        with PROGRAM_SLOTS:
            grade = grader.grade_program(truth[p["id"]]["dist"], code, tol=args.tol, timeout=args.timeout)
        resp = {k2: rec.get(k2) for k2 in ("usage", "latency_s", "stop_reason")}
        resp["text"] = rec.get("response")
        a = attempt_record(prompt, resp, code, grade, None)
        a["seeded_from"] = os.path.relpath(path, HERE)
        return a

    def run_direct(cfg, p, rec, temperature, ctx):
        prompt = DIRECT_TEMPLATE.format(description=p["description"], question=p["question"])
        rec["prompt"] = prompt
        timeouts, resp = [], None
        for t in range(1 + args.max_retries):      # a request with no reply in time is a failed try (2026-12-04)
            ctx["try"] = t
            started, t0 = datetime.datetime.now().astimezone().isoformat(timespec="seconds"), time.time()
            try:
                resp = call(cfg, DIRECT_SYSTEM, [{"role": "user", "content": prompt}], temperature, "direct", ctx)
            except providers.ProviderTimeout as e:
                timeouts.append({"called_at": started, "latency_s": round(time.time() - t0, 2), "detail": str(e)[:200]})
            with lock:
                counter["calls"] += 1
            if resp is not None:
                break
        rec["timeouts"] = timeouts
        rec["n_calls"] = len(timeouts) + (resp is not None)
        if resp is None:
            rec.update(response=None, usage=None, latency_s=None, stop_reason="timeout", called_at=timeouts[0]["called_at"])
            rec["grade"] = dict(TIMEOUT_KEY, detail="%d tries, none answered within the time limit" % len(timeouts))
            return
        rec.update(response=resp["text"], usage=resp.get("usage"), latency_s=resp.get("latency_s"),
                   stop_reason=resp.get("stop_reason"), called_at=resp.get("called_at"))
        rec["grade"] = grade_value(truth[p["id"]]["answer"], extract_answer(resp["text"]))

    def run_repair(cfg, p, k, rec, temperature, ctx):
        prompt = prompts.formalize_prompt(p)
        rec["prompt"] = prompt
        messages = [{"role": "user", "content": prompt}]
        attempts = []
        rec["attempts"] = attempts
        first = seed_attempt(cfg, p, k, prompt, temperature)
        while True:
            if not attempts and first:
                a = first
            else:
                text_in = messages[-1]["content"]
                ctx["try"] = len(attempts)
                started, t0, why = datetime.datetime.now().astimezone().isoformat(timespec="seconds"), time.time(), None
                try:
                    resp = call(cfg, prompts.SYSTEM, messages, temperature, "repair", ctx)
                except providers.ProviderTimeout as e:
                    resp, why = None, str(e)[:200]
                with lock:
                    counter["calls"] += 1
                if resp is None:
                    a = {"input": text_in, "response": None, "usage": None, "latency_s": round(time.time() - t0, 2),
                         "stop_reason": "timeout", "called_at": started, "code": None,
                         "grade": {"status": "api_timeout", "tv": None, "detail": why}, "key": None}
                else:
                    code = grader.extract_code(resp["text"])
                    with PROGRAM_SLOTS:
                        grade = grader.grade_program(truth[p["id"]]["dist"], code, tol=args.tol, timeout=args.timeout)
                    a = attempt_record(text_in, resp, code, grade, None)
            if a["grade"]["status"] not in TRY_AGAIN:
                a["key"] = key_of_program(a["code"], p, truth[p["id"]]["answer"])
            attempts.append(a)
            if a["grade"]["status"] not in TRY_AGAIN or len(attempts) > args.max_retries:
                break
            if a["grade"]["status"] == "api_timeout":
                continue               # no reply to answer: the same conversation is sent again
            messages.append({"role": "assistant", "content": a["response"] or "(empty reply)"})
            messages.append({"role": "user", "content": FEEDBACK_TEMPLATE.format(error=error_message(a["grade"]))})
        last = attempts[-1]
        rec["grade"] = last["grade"]
        rec["key"] = last["key"] or (dict(TIMEOUT_KEY) if last["grade"]["status"] == "api_timeout"
                                     else grade_value(truth[p["id"]]["answer"], None))
        rec["n_attempts"] = len(attempts)

    stop_dir = os.path.join(out, "stop")
    stopped_seen = set()

    def stopped(cfg):
        if os.path.exists(os.path.join(stop_dir, cfg["name"])):
            with lock:
                if cfg["name"] not in stopped_seen:
                    stopped_seen.add(cfg["name"])
                    print("  [stop] %s: stop file found, no new items for it" % cfg["name"], flush=True)
            return True
        return False

    def work(task):
        mode, cfg, p, k, path = task
        if stopped(cfg):
            with lock:
                counter["skipped"] = counter.get("skipped", 0) + 1
            return
        temperature = temperature_for(cfg)
        rec = {"mode": mode, "model": cfg["name"], "model_id": cfg.get("model"), "problem_set": args.set,
               "problem": p["id"], "level": p["level"], "category": p.get("category"), "sample": k,
               "temperature": temperature}
        ctx = {"reference": refs.get(p["id"]), "answer": truth[p["id"]]["answer"]}
        try:
            if mode == "direct":
                run_direct(cfg, p, rec, temperature, ctx)
            else:
                rec["max_retries"] = args.max_retries
                run_repair(cfg, p, k, rec, temperature, ctx)
        except Exception as e:
            rec["grade"] = {"status": "api_error", "detail": str(e)[:500]}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=1, ensure_ascii=False)
        with lock:
            counter["done"] += 1
            g = rec["grade"]
            if mode == "direct":
                info = "%s (answer %s)" % (g["status"], g.get("value"))
            elif g["status"] == "api_error":
                info = "api_error (%s)" % g.get("detail", "")[:100]
            else:
                info = "%s after %d attempt(s): %s" % (rec["key"]["status"], rec["n_attempts"],
                                                       " -> ".join(a["grade"]["status"] for a in rec["attempts"]))
            print("[%d/%d] %-6s %-14s %s #%d  %s" % (counter["done"], len(tasks), mode, cfg["name"], p["id"], k, info),
                  flush=True)

    # one pool per model ID, as wide as its starting concurrency; Limiter narrows it after rate-limit replies
    probed = {}
    if args.concurrency and args.concurrency != "none" and os.path.exists(args.concurrency):
        probed = {k: v["max"] for k, v in load_json(args.concurrency).get("models", {}).items() if v.get("max")}
    groups = {}
    for t in tasks:
        groups.setdefault(t[1].get("model") or t[1]["name"], []).append(t)
    log_path = os.path.join(out, "concurrency_log.jsonl")
    for mid in groups:
        LIMITERS[mid] = Limiter(mid, probed.get(mid, args.jobs), log_path)
        print("concurrency %-20s start %d%s" % (mid, LIMITERS[mid].limit, "" if mid in probed else " (--jobs)"))
    pools = [cf.ThreadPoolExecutor(max_workers=LIMITERS[mid].limit) for mid in groups]
    futures = [pool.submit(work, t) for pool, mid in zip(pools, groups) for t in groups[mid]]
    for f in futures:
        f.result()
    for pool in pools:
        pool.shutdown()
    for mid, lim in LIMITERS.items():
        if lim.drops:
            print("concurrency %s ended at %d (%d drop(s))" % (mid, lim.limit, len(lim.drops)))
    print("\n%d model calls made" % counter["calls"])
    if counter.get("skipped"):
        print("%d items not started because their setting was stopped (%s)" % (counter["skipped"], ", ".join(sorted(stopped_seen))))

    import summarize_b
    summarize_b.summarize(out)


if __name__ == "__main__":
    main()
