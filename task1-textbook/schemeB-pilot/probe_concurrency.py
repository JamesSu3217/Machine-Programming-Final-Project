"""Find how many requests each benchmark model accepts at once (Yibo, 2026-12-04), for run_b.py's --concurrency.

usage (inside schemeB-pilot/):
  python3 probe_concurrency.py                                  # the six benchmark models, levels 2 ... 128
  python3 probe_concurrency.py --models glm,qwen --levels 2,4,8 # some models or levels only

For each model (its thinking-off config; the thinking-on config uses the same model ID and key, so the same provider
limit), the levels are tried from small to large: at level N, N short requests are sent at the same moment (a thread
barrier), each asking the model to count from 1 to 60, without retries. A level passes when every request answers; a request
that fails with a network error on this machine (for example a DNS lookup failing when hundreds of connections open at
once) is sent again, at most twice, since it says nothing about the provider's limit. The
first level with any other failure ends that model's probe, and its highest concurrency is the last level that passed. Each
request is small (about 30 input and 200 output tokens; Gemini also thinks a little at its lowest level), so a full
probe of six models costs well under 2 dollars. The levels follow run_b.py's LEVELS, so a rate-limit reply during a
run drops a model to the level just below.

Short requests measure what the provider accepts at once; long thinking requests may still hit a tokens-per-minute
limit at that level, which is what run_b.py's step-down is for. Run the probe while nothing else uses the keys.
Writes concurrency.json (keyed by model ID) and prints a table; every request is logged in probe_concurrency.log.jsonl.
"""
import argparse
import datetime
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pilot"))
import providers   # noqa: E402

MODELS = ["claude", "gpt", "gemini", "deepseek", "glm", "qwen"]
LEVELS = [2, 4, 8, 16, 32, 64, 128]
PROMPT = "Count from 1 to 60, separated by spaces. Reply with the numbers only."
PAUSE = 20          # seconds between levels, so one level's requests do not count against the next


def configs():
    data = json.load(open(os.path.join(os.path.dirname(HERE), "pilot", "models.json"), encoding="utf-8"))
    return {c["name"]: c for c in data["models"]}


def one_level(cfg, n, log):
    """Send n requests at the same moment; [(ok, seconds, error)]."""
    barrier = threading.Barrier(n)
    out = [None] * n

    def go(i):
        barrier.wait()
        t0 = time.time()
        usage = None
        for k in range(3):
            try:
                r = providers.complete(cfg, "You are a helpful assistant.", PROMPT, None)
                ok = bool((r.get("text") or "").strip())
                out[i] = (ok, round(time.time() - t0, 2), None if ok else "empty reply")
                usage = r.get("usage")
                break
            except Exception as e:   # noqa: BLE001
                msg = str(e)[:300]
                out[i] = (False, round(time.time() - t0, 2), msg)
                # a network error on this machine (DNS lookup, dropped connection) says nothing about the provider's
                # limit: that request is sent again, at most twice; an HTTP error from the provider ends the level
                if not msg.startswith("network error") or k == 2:
                    break
                time.sleep(1)
        log.append({"time": datetime.datetime.now().isoformat(timespec="seconds"), "model": cfg["model"],
                    "config": cfg["name"], "level": n, "ok": out[i][0], "seconds": out[i][1], "error": out[i][2],
                    "usage": usage})

    ts = [threading.Thread(target=go, args=(i,)) for i in range(n)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--levels", default=",".join(map(str, LEVELS)))
    ap.add_argument("--out", default=os.path.join(HERE, "concurrency.json"))
    args = ap.parse_args()
    providers.load_env()
    cfgs = configs()
    levels = [int(x) for x in args.levels.split(",")]
    result = json.load(open(args.out, encoding="utf-8")) if os.path.exists(args.out) else {}
    result["_comment"] = ("Highest number of requests each model accepted at once, from probe_concurrency.py (short "
                          "requests sent together, no retries). run_b.py starts each model at 'max' and drops one level "
                          "after a rate-limit reply. Keyed by model ID: thinking-off and thinking-on configs share it.")
    result.setdefault("models", {})
    log = []

    def probe(name):
        """The six providers are separate, so the models are probed at the same time, each in its own thread."""
        cfg = dict(cfgs[name], max_tokens=1024, max_retries=1)
        best, tried = 0, {}
        for k, n in enumerate(levels):
            if k:
                time.sleep(PAUSE)
            t0 = time.time()
            res = one_level(cfg, n, log)
            fails = [r for r in res if not r[0]]
            tried[str(n)] = {"ok": n - len(fails), "failed": len(fails), "wall_seconds": round(time.time() - t0, 1),
                             "first_error": fails[0][2] if fails else None}
            print("%-9s level %3d: %3d ok, %3d failed, %5.1f s%s" % (
                name, n, n - len(fails), len(fails), time.time() - t0, ("  " + (fails[0][2] or "")[:160]) if fails else ""),
                flush=True)
            if fails:
                break
            best = n
        result["models"][cfg["model"]] = {"max": best, "config_probed": name, "probed": datetime.date.today().isoformat(),
                                          "levels": tried, "reached_top": best == levels[-1]}

    threads = [threading.Thread(target=probe, args=(name,)) for name in args.models.split(",")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    json.dump(result, open(args.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    with open(os.path.join(HERE, "probe_concurrency.log.jsonl"), "a", encoding="utf-8") as f:
        for rec in log:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("\n%-20s %s" % ("model", "highest concurrency"))
    for mid, v in result["models"].items():
        print("%-20s %d%s" % (mid, v["max"], " (the top level tried; the real limit may be higher)" if v.get("reached_top") else ""))
    print("wrote %s" % os.path.relpath(args.out, HERE))


if __name__ == "__main__":
    main()
