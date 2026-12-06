"""Run the WebPPL pilot: each model translates every problem into a WebPPL program, which is then graded.

Examples:
  python3 run_eval.py                                   # all enabled models, all problems -> new results/<timestamp>
  python3 run_eval.py --models claude-sonnet --problems P01,P02
  python3 run_eval.py --resume                          # continue the latest run: skip finished items, retry API errors
  python3 run_eval.py --samples 3 --temperature 0.7     # 3 samples per (model, problem)
  python3 run_eval.py --variant scenario                # problem text from problems/variants/scenario.json
  python3 run_eval.py --models mock-perfect,mock-noisy --out results/selftest   # offline test

Results are saved one JSON file per (model, problem, sample) in the run folder. Items that
already have a result there are skipped, so an interrupted run is continued with --resume
(or by passing the same --out again).
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import os
import re
import sys
import threading

import grader
import prompts
import providers
import summarize

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
RUN_NAME = re.compile(r"^\d{8}-\d{6}$")   # default run folder names: YYYYMMDD-HHMMSS


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


VARIANT_FIELDS = {"description", "return_spec", "question"}   # what a variant may reword


def load_problems(variant=None):
    """problems.json, with description / return_spec / question replaced by problems/variants/<variant>.json.

    A variant rewords the problems only: references, queries and answers stay the same, so truth.json still applies.
    """
    problems = load_json(os.path.join(HERE, "problems", "problems.json"))
    if not variant:
        return problems
    path = os.path.join(HERE, "problems", "variants", variant + ".json")
    if not os.path.exists(path):
        sys.exit("unknown variant %r: no file %s" % (variant, path))
    overrides = {o["id"]: o for o in load_json(path)["problems"]}
    missing = sorted(set(p["id"] for p in problems) - set(overrides))
    extra = sorted(set(overrides) - set(p["id"] for p in problems))
    bad = sorted(o["id"] for o in overrides.values() if set(o) - VARIANT_FIELDS - {"id"})
    if missing or extra or bad:
        sys.exit("variant %s: missing %s, unknown %s, fields other than %s in %s" % (
            variant, missing, extra, sorted(VARIANT_FIELDS), bad))
    return [dict(p, **{k: v for k, v in overrides[p["id"]].items() if k in VARIANT_FIELDS}) for p in problems]


def latest_run():
    """The most recent default-named run folder in results/, or None."""
    if not os.path.isdir(RESULTS):
        return None
    runs = sorted(d for d in os.listdir(RESULTS) if RUN_NAME.match(d) and os.path.isdir(os.path.join(RESULTS, d)))
    return os.path.join(RESULTS, runs[-1]) if runs else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", help="comma-separated model names from models.json (default: enabled ones)")
    ap.add_argument("--problems", help="comma-separated problem IDs (default: all)")
    ap.add_argument("--samples", type=int, default=1, help="samples per (model, problem)")
    ap.add_argument("--temperature", type=float, default=None, help="override each model's temperature")
    ap.add_argument("--out", help="run folder (default: a new results/<YYYYMMDD-HHMMSS>)")
    ap.add_argument("--resume", action="store_true",
                    help="continue the latest results/<YYYYMMDD-HHMMSS> run instead of starting a new one")
    ap.add_argument("--jobs", type=int, default=4, help="parallel API calls")
    ap.add_argument("--tol", type=float, default=1e-3, help="TV-distance threshold for a correct program")
    ap.add_argument("--timeout", type=int, default=60, help="seconds allowed to run one candidate program")
    ap.add_argument("--no-primer", action="store_true", help="omit the WebPPL quick reference from prompts")
    ap.add_argument("--variant", help="reworded problem text from problems/variants/<name>.json (e.g. scenario)")
    ap.add_argument("--force", action="store_true", help="redo items that already have results")
    args = ap.parse_args()

    providers.load_env(os.path.join(HERE, ".env"))
    problems = load_problems(args.variant)
    truth = load_json(os.path.join(HERE, "problems", "truth.json"))
    configs = load_json(os.path.join(HERE, "models.json"))["models"]

    if args.models:
        wanted = [m.strip() for m in args.models.split(",") if m.strip()]
        by_name = {c["name"]: c for c in configs}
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

    if args.out:
        out = args.out
    elif args.resume:
        out = latest_run()
        if not out:
            sys.exit("--resume: no earlier run found in results/ (for a run saved with --out, pass the same --out)")
    else:
        out = os.path.join(RESULTS, datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    os.makedirs(out, exist_ok=True)
    refs = {p["id"]: open(os.path.join(HERE, "problems", "reference", p["id"] + ".wppl"), encoding="utf-8").read()
            for p in problems}

    tasks = []
    for cfg in models:
        os.makedirs(os.path.join(out, cfg["name"]), exist_ok=True)
        for p in problems:
            for k in range(args.samples):
                path = os.path.join(out, cfg["name"], "%s__%d.json" % (p["id"], k))
                if os.path.exists(path) and not args.force:
                    try:
                        prev = load_json(path)
                    except Exception:
                        prev = None
                    if prev and prev.get("variant", "original") != (args.variant or "original"):
                        sys.exit("%s holds results for problem text %r, not %r: use a new --out" % (
                            out, prev.get("variant", "original"), args.variant or "original"))
                    if prev and prev["grade"]["status"] != "api_error":
                        continue
                tasks.append((cfg, p, k, path))

    print("output: %s" % out)
    print("%d models x %d problems x %d samples -> %d calls to make" % (
        len(models), len(problems), args.samples, len(tasks)))
    lock = threading.Lock()
    counter = {"done": 0}

    def work(task):
        cfg, p, k, path = task
        temperature = args.temperature if args.temperature is not None else cfg.get("temperature")
        if cfg.get("sampling_params") is False:
            temperature = None   # this model only accepts default sampling; never send temperature
        user = prompts.formalize_prompt(p, primer=not args.no_primer)
        rec = {"model": cfg["name"], "model_id": cfg.get("model"), "problem": p["id"], "level": p["level"],
               "sample": k, "temperature": temperature, "primer": not args.no_primer,
               "variant": args.variant or "original", "prompt": user}
        try:
            resp = providers.complete(cfg, prompts.SYSTEM, user, temperature, {"reference": refs[p["id"]]})
        except Exception as e:
            rec["response"] = None
            rec["grade"] = {"status": "api_error", "detail": str(e)[:500]}
        else:
            rec["response"] = resp["text"]
            rec["usage"] = resp.get("usage")
            rec["latency_s"] = resp.get("latency_s")
            rec["stop_reason"] = resp.get("stop_reason")
            code = grader.extract_code(resp["text"])
            rec["code"] = code
            rec["grade"] = grader.grade_program(truth[p["id"]]["dist"], code, tol=args.tol, timeout=args.timeout)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=1, ensure_ascii=False)
        with lock:
            counter["done"] += 1
            g = rec["grade"]
            extra = ""
            if g.get("tv") is not None:
                extra = " tv=%.4f" % g["tv"]
            elif g.get("detail"):
                extra = " (%s)" % str(g["detail"])[:120]
            print("[%d/%d] %-14s %s #%d  %s%s" % (counter["done"], len(tasks), cfg["name"], p["id"],
                                               k, g["status"], extra), flush=True)

    with cf.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        list(ex.map(work, tasks))

    print()
    summarize.summarize(out)


if __name__ == "__main__":
    main()
