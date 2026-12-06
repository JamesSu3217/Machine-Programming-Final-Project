"""Stop a setting whose spending passes a limit (Yibo, 2026-12-05), without touching the other settings.

usage (inside schemeB-pilot/):
  python3 budget_monitor.py --out results/e1 --models claude-think,gpt-think,gemini-think,deepseek-think,glm-think \
      --limit 50 --every 900

Every --every seconds (first check at once) it adds up each setting's cost in the run folder: every finished item's
calls, priced like summarize_b.py (tokens x prices.json; requests that got no reply count 0). When a setting passes
--limit dollars, it writes <run>/stop/<setting> with the reason; run_b.py then starts no new item for that setting
(items already under way finish, so the final cost can pass the limit by what was in flight). Each check is printed and
appended to <run>/budget_monitor.log. The monitor ends when every watched setting has all its items (or is stopped),
or when no run_b.py process has been running for two checks in a row.
"""
import argparse
import datetime
import glob
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import summarize_b   # noqa: E402  (item_cost: the same pricing as the summary)


def spent(out, name):
    """(dollars, finished items) of one setting in the run folder."""
    total, n = 0.0, 0
    for path in glob.glob(os.path.join(out, "*", name, "*.json")):
        try:
            r = json.load(open(path, encoding="utf-8"))
        except Exception:      # noqa: BLE001  (a file being written right now)
            continue
        if r.get("grade", {}).get("status") == "api_error":
            continue
        n += 1
        total += summarize_b.item_cost(r)["cost"] or 0.0
    return total, n


def running():
    return subprocess.run(["pgrep", "-f", "run_b.py"], capture_output=True).returncode == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--models", required=True)
    ap.add_argument("--limit", type=float, default=50.0, help="dollars per setting")
    ap.add_argument("--every", type=int, default=900, help="seconds between checks")
    ap.add_argument("--items", type=int, default=724, help="items per setting when complete (362 x two methods)")
    args = ap.parse_args()
    names = args.models.split(",")
    stop_dir = os.path.join(args.out, "stop")
    log_path = os.path.join(args.out, "budget_monitor.log")
    idle = 0
    while True:
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        lines, done = [], 0
        for name in names:
            cost, n = spent(args.out, name)
            flag = os.path.exists(os.path.join(stop_dir, name))
            if cost > args.limit and not flag:
                os.makedirs(stop_dir, exist_ok=True)
                with open(os.path.join(stop_dir, name), "w", encoding="utf-8") as f:
                    f.write("%s: spent $%.2f on %d items, over the limit of $%.2f (budget_monitor.py, Yibo 2026-12-05)\n"
                            % (now, cost, n, args.limit))
                flag = True
                lines.append("%s STOPPED %s at $%.2f (%d items)" % (now, name, cost, n))
            lines.append("%s %-16s $%7.2f  %4d/%d items%s" % (now, name, cost, n, args.items, "  (stopped)" if flag else ""))
            done += flag or n >= args.items
        with open(log_path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print("\n".join(lines), flush=True)
        if done == len(names):
            print("%s every watched setting is complete or stopped; monitor ends" % now, flush=True)
            return
        idle = 0 if running() else idle + 1
        if idle >= 2:
            print("%s no run_b.py process for two checks; monitor ends" % now, flush=True)
            return
        time.sleep(args.every)


if __name__ == "__main__":
    main()
