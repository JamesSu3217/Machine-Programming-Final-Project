"""Summarize a scheme-B run folder into summary.md.

Usage:  python3 summarize_b.py results/<run>
"""
import collections
import csv
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "pilot"))
import costs  # noqa: E402  (token counts and dollar cost, shared with build_problems)

LEVELS = {0: "tier pending", 1: "L1", 2: "L2", 3: "L3", 4: "L4", 5: "L5 (hard)"}
TRUTH = {"pilot": os.path.join(HERE, "..", "pilot", "problems", "truth.json"), "hard": os.path.join(HERE, "hard", "truth.json"),
         "bench": os.path.join(HERE, "..", "build_problems", "problem_set", "truth.json")}
CUT_OFF = {"length", "max_tokens"}   # stop reasons meaning the reply hit the output limit
RUN_ERRORS = {"syntax_error", "runtime_error", "no_model", "timeout", "no_code"}   # programs that did not run


def load(out_dir, mode):
    recs = []
    for path in sorted(glob.glob(os.path.join(out_dir, mode, "*", "*.json"))):
        try:
            with open(path, encoding="utf-8") as f:
                recs.append(json.load(f))
        except Exception:
            pass
    return [r for r in recs if r["grade"]["status"] != "api_error"], [r for r in recs if r["grade"]["status"] == "api_error"]


def pct(a, b):
    return "-" if b == 0 else "%d/%d (%.0f%%)" % (a, b, 100.0 * a / b)


def key_ok(r, first=False):
    """Key probability correct? direct: the stated answer; repair: the first or the final program."""
    if r["mode"] == "direct":
        return r["grade"]["status"] == "pass"
    k = r["attempts"][0].get("key") if first else r.get("key")
    return bool(k) and k["status"] == "pass"


def dist_ok(r, first=False):
    g = r["attempts"][0]["grade"] if first else r["grade"]
    return g["status"] == "pass"


def out_tokens(usage):
    """Billed output tokens, thinking included (also Gemini's, which its usage leaves out of completion_tokens)."""
    return costs.tokens(usage)[1] if usage else None


# ---------------------------------------------------------------- cost (PLAN.md section 8)

def calls_of(r):
    """The model calls behind one item: the direct reply, or every WebPPL attempt (retries included). Requests that got
    no reply in time (2026-12-04) count as calls with stop reason "timeout" and no usage."""
    if r["mode"] != "direct":
        return r["attempts"]
    late = [dict(t, stop_reason="timeout") for t in r.get("timeouts") or []]
    return late + ([r] if r.get("response") is not None or not late else [])


def tries(r):
    """How many times the model was asked: the direct question (again after a timeout), or the WebPPL attempts."""
    return r.get("n_calls", 1) if r["mode"] == "direct" else r["n_attempts"]


def item_cost(r):
    """{cost, input, output, thinking, latency, calls, retry_cost, cut_off}; cost is None if any call has no price
    or no usage (mock models)."""
    model = r.get("model_id")
    cs = calls_of(r)
    # a request that timed out returns no usage; whatever the provider may charge for it is not known, so it counts 0
    each = [0.0 if c.get("stop_reason") == "timeout" else costs.cost_usd(model, c.get("usage")) for c in cs]
    toks = [costs.split_usage(c.get("usage")) or {} for c in cs]
    known = all(x is not None for x in each)
    return {"cost": sum(each) if known else None,
            "retry_cost": sum(each[1:]) if known else None,
            "input": sum((t.get("input") or 0) + (t.get("cached_input") or 0) for t in toks),
            "output": sum(t.get("output") or 0 for t in toks),
            "thinking": sum(t.get("thinking") or 0 for t in toks) if any(t.get("thinking") is not None for t in toks) else None,
            "latency": sum(c.get("latency_s") or 0 for c in cs), "calls": len(cs),
            "cut_off": sum(c.get("stop_reason") in CUT_OFF for c in cs),
            "cut_off_cost": sum(x for x, c in zip(each, cs) if x is not None and c.get("stop_reason") in CUT_OFF)}


def money(x):
    return "-" if x is None else ("$%.4f" % x if x < 1 else "$%.2f" % x)


def cost_rows(direct, repair):
    """One row per (model, method): accuracy and cost figures."""
    rows = []
    models = sorted(set(r["model"] for r in direct + repair))
    for m in models:
        for method, rs in (("direct", [r for r in direct if r["model"] == m]), ("WebPPL", [r for r in repair if r["model"] == m])):
            if not rs:
                continue
            ic = [item_cost(r) for r in rs]
            known = [c["cost"] for c in ic if c["cost"] is not None]
            total = sum(known) if len(known) == len(ic) else None
            correct = sum(map(key_ok, rs))
            fed = [(r, c) for r, c in zip(rs, ic) if r["mode"] != "direct" and r["n_attempts"] > 1]
            fixed = [r for r, c in fed if dist_ok(r)]
            retry = sum(c["retry_cost"] for r, c in fed) if total is not None else None
            rows.append({"model": m, "method": method, "items": len(rs), "correct": correct,
                         "accuracy": correct / len(rs), "total": total,
                         "mean": total / len(rs) if total is not None else None,
                         "median": statistics.median(known) if total is not None else None,
                         "per_correct": (total / correct if correct else None) if total is not None else None,
                         "input": statistics.mean(c["input"] for c in ic), "output": statistics.mean(c["output"] for c in ic),
                         "latency": statistics.mean(c["latency"] for c in ic),
                         "cut_off": sum(c["cut_off"] for c in ic), "cut_off_cost": sum(c["cut_off_cost"] for c in ic),
                         "retry_share": (retry / total if total else None) if retry is not None else None,
                         "per_fix": (retry / len(fixed) if fixed else None) if retry is not None else None})
    for row in rows:                      # best trade-off: no other row is at least as accurate and at most as costly
        row["pareto"] = row["mean"] is not None and not any(
            o is not row and o["mean"] is not None and o["accuracy"] >= row["accuracy"] and o["mean"] <= row["mean"]
            and (o["accuracy"] > row["accuracy"] or o["mean"] < row["mean"]) for o in rows)
    return rows


def cost_section(direct, repair, levels):
    L = ["", "## Cost (US dollars; prices.json, queried %s)" % json.load(open(costs.PRICES, encoding="utf-8")).get("queried", "?"), "",
         "Per item: every call it took (WebPPL retries included). Tokens are averages per item; output includes thinking. "
         "DeepSeek is priced at its peak rate, so its cost is an upper bound. Accuracy is on the key probability. "
         "\"best trade-off\" marks rows that no other row beats on both accuracy and mean cost.", "",
         "| model | method | correct | total | mean / item | median / item | per correct answer | input tok | output tok | seconds / item | cut off at the limit (calls, cost) | best trade-off |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    rows = cost_rows(direct, repair)
    for r in rows:
        L.append("| %s | %s | %d/%d | %s | %s | %s | %s | %.0f | %.0f | %.1f | %d, %s | %s |" % (
            r["model"], r["method"], r["correct"], r["items"], money(r["total"]), money(r["mean"]), money(r["median"]),
            money(r["per_correct"]), r["input"], r["output"], r["latency"], r["cut_off"], money(r["cut_off_cost"]),
            "yes" if r["pareto"] else ""))
    wr = [r for r in rows if r["method"] == "WebPPL" and r["retry_share"] is not None]
    if wr:
        L += ["", "WebPPL error feedback: share of the cost spent on retries; cost of retries per item they fixed.", "",
              "| model | retries' share of cost | retry cost per fixed item |", "|---|---|---|"]
        L += ["| %s | %.0f%% | %s |" % (r["model"], 100 * r["retry_share"], money(r["per_fix"])) for r in wr]
    L += ["", "### Cost per correct answer by level", "",
          "| model | method | " + " | ".join(LEVELS.get(l, "L%d" % l) for l in levels) + " |", "|" + "---|" * (2 + len(levels))]
    for r in rows:
        rs = [x for x in (direct if r["method"] == "direct" else repair) if x["model"] == r["model"]]
        cells = []
        for l in levels:
            rl = [x for x in rs if x["level"] == l]
            cs = [item_cost(x)["cost"] for x in rl]
            ok = sum(map(key_ok, rl))
            cells.append("-" if not rl or any(c is None for c in cs) else (money(sum(cs) / ok) if ok else "no correct answer"))
        L.append("| %s | %s | %s |" % (r["model"], r["method"], " | ".join(cells)))
    pairs = [(m, m + "-think") for m in sorted(set(r["model"] for r in rows)) if any(x["model"] == m + "-think" for x in rows)]
    if pairs:
        L += ["", "### Thinking on vs. off (same family)", "",
              "| family | method | accuracy off → on | mean cost off → on | cost ratio |", "|---|---|---|---|---|"]
        for off, on in pairs:
            for method in ("direct", "WebPPL"):
                a = next((x for x in rows if x["model"] == off and x["method"] == method), None)
                b = next((x for x in rows if x["model"] == on and x["method"] == method), None)
                if a and b:
                    ratio = "%.1f×" % (b["mean"] / a["mean"]) if a["mean"] and b["mean"] is not None else "-"
                    L.append("| %s | %s | %.0f%% → %.0f%% | %s → %s | %s |" % (off, method, 100 * a["accuracy"], 100 * b["accuracy"],
                                                                         money(a["mean"]), money(b["mean"]), ratio))
    return L


def write_costs_csv(out_dir, direct, repair):
    """costs.csv: one row per item, for plots (accuracy against cost) and further analysis."""
    with open(os.path.join(out_dir, "costs.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mode", "model", "model_id", "problem", "level", "category", "sample", "calls", "input_tokens",
                    "output_tokens", "thinking_tokens", "cost_usd", "retry_cost_usd", "seconds", "key_correct",
                    "first_call_at"])
        for r in direct + repair:
            c = item_cost(r)
            w.writerow([r["mode"], r["model"], r.get("model_id"), r["problem"], r["level"], r.get("category"), r["sample"],
                        c["calls"], c["input"], c["output"], c["thinking"], c["cost"], c["retry_cost"],
                        round(c["latency"], 2), int(key_ok(r)), calls_of(r)[0].get("called_at")])


def summarize(out_dir):
    direct, d_err = load(out_dir, "direct")
    repair, r_err = load(out_dir, "repair")
    allr = direct + repair
    if not allr:
        print("no results in %s" % out_dir)
        return
    models = sorted(set(r["model"] for r in allr))
    problems = sorted(set(r["problem"] for r in allr))
    levels = sorted(set(r["level"] for r in allr))
    if any(r.get("problem_set") == "bench" for r in allr):
        LEVELS.update({1: "T1", 2: "T2", 3: "T3", 4: "T4"})     # benchmark problems carry their tier as the level
    by = lambda rs, **kw: [r for r in rs if all(r[k] == v for k, v in kw.items())]
    samples = max(r["sample"] for r in allr) + 1
    temps = sorted(set("%s=%s" % (r["model"], "default" if r["temperature"] is None else r["temperature"]) for r in allr))
    seeded = sum(bool(r["attempts"][0].get("seeded_from")) for r in repair)
    sets = sorted(set(r.get("problem_set", "pilot") for r in allr))
    max_retries = sorted(set(r.get("max_retries") for r in repair))

    L = ["# Scheme-B pilot: %s" % os.path.basename(os.path.abspath(out_dir)), "",
         "Two methods on the same %d problems (problem set: %s). **direct**: the model reasons in words and states the key "
         "probability. **WebPPL**: the model writes a program; if it fails to run, the error message is sent back "
         "and it may fix it (up to %s more tries). Both are graded on the key probability (within 2%%, at least "
         "0.0005); WebPPL programs are also graded on the whole distribution as in pilot/." % (
             len(problems), ", ".join(sets), "/".join(str(m) for m in max_retries) or "?"), "",
         "Samples per item: %d. Temperature: %s. First WebPPL attempts reused from an earlier pilot run: %d of %d." % (
             samples, ", ".join(temps), seeded, len(repair)), ""]

    L += ["## Key probability accuracy", "",
          "| model | direct | WebPPL, first program | WebPPL, after error feedback |", "|---|---|---|---|"]
    for m in models:
        d, w = by(direct, model=m), by(repair, model=m)
        L.append("| %s | %s | %s | %s |" % (m, pct(sum(map(key_ok, d)), len(d)),
                                          pct(sum(key_ok(r, True) for r in w), len(w)),
                                          pct(sum(map(key_ok, w)), len(w))))

    L += ["", "## Key probability accuracy by level", "",
          "| model | method | " + " | ".join(LEVELS.get(l, "L%d" % l) for l in levels) + " |",
          "|" + "---|" * (2 + len(levels))]
    for m in models:
        for name, rs, first in (("direct", direct, False), ("WebPPL first program", repair, True),
                                ("WebPPL after feedback", repair, False)):
            cells = []
            for l in levels:
                rl = by(rs, model=m, level=l)
                cells.append(pct(sum(key_ok(r, first) for r in rl), len(rl)))
            L.append("| %s | %s | %s |" % (m, name, " | ".join(cells)))

    kinds = sorted(set((r.get("category") or "").split(":")[0] for r in allr if ":" in (r.get("category") or "")))
    if kinds:
        kind = lambda r: (r.get("category") or "").split(":")[0]
        L += ["", "## Key probability accuracy by kind of problem", "",
              "| model | method | " + " | ".join(kinds) + " |", "|" + "---|" * (2 + len(kinds))]
        for m in models:
            for name, rs, first in (("direct", direct, False), ("WebPPL after feedback", repair, False)):
                cells = []
                for kd in kinds:
                    rk = [r for r in by(rs, model=m) if kind(r) == kd]
                    cells.append(pct(sum(key_ok(r, first) for r in rk), len(rk)))
                L.append("| %s | %s | %s |" % (m, name, " | ".join(cells)))

    L += ["", "## WebPPL: whole-distribution pass (pilot grading) and the effect of error feedback", "",
          "| model | first program | after feedback | items that got feedback | fixed | still failing (final status) |",
          "|---|---|---|---|---|---|"]
    for m in models:
        w = by(repair, model=m)
        fed = [r for r in w if r["n_attempts"] > 1]
        fixed = [r for r in fed if dist_ok(r)]
        still = collections.Counter(r["grade"]["status"] for r in w if not dist_ok(r))
        L.append("| %s | %s | %s | %d | %d | %s |" % (
            m, pct(sum(dist_ok(r, True) for r in w), len(w)), pct(sum(map(dist_ok, w)), len(w)), len(fed), len(fixed),
            ", ".join("%s %d" % kv for kv in sorted(still.items())) or "-"))
    rounds = collections.Counter((r["model"], r["n_attempts"]) for r in repair if r["n_attempts"] > 1 and dist_ok(r))
    if rounds:
        L += ["", "Fixed after: " + "; ".join("%s %d attempts: %d" % (m, n, c) for (m, n), c in sorted(rounds.items()))]

    # Yibo, 2026-12-04: how many calls an item took before it was answered correctly, and how often code failed
    most = max([tries(r) for r in allr] + [3])
    L += ["", "## Calls until success", "",
          "Calls per item: how many times the model was asked (direct: again only after a request with no reply in time; "
          "WebPPL: every program, the first and those after error feedback or a timeout; at most %s in all). "
          "\"Correct at call n\": the key probability was right and the item took n calls. \"Code error\": some program "
          "did not run (syntax or runtime error, no model, too slow, no code). \"Timeout\": some request got no reply in "
          "time. \"Cut off\": some reply stopped at the output-token limit (such a direct answer usually has no final "
          "line and counts as wrong)." % "/".join(str(1 + m) for m in max_retries or [2]), "",
          "| model | method | items | correct | calls per item | calls per correct item | " +
          " | ".join("correct at call %d" % n for n in range(1, most + 1)) + " | code error | timeout | cut off |",
          "|" + "---|" * (9 + most)]
    for m in models:
        for name, rs in (("direct", by(direct, model=m)), ("WebPPL", by(repair, model=m))):
            if not rs:
                continue
            ok = [r for r in rs if key_ok(r)]
            atts = lambda r: calls_of(r)
            L.append("| %s | %s | %d | %s | %.2f | %s | %s | %d | %d | %d |" % (
                m, name, len(rs), pct(len(ok), len(rs)), statistics.mean(tries(r) for r in rs),
                "%.2f" % statistics.mean(tries(r) for r in ok) if ok else "-",
                " | ".join(str(sum(tries(r) == n for r in ok)) for n in range(1, most + 1)),
                sum(any(a["grade"]["status"] in RUN_ERRORS for a in r["attempts"]) for r in rs) if name == "WebPPL" else 0,
                sum(any(c.get("stop_reason") == "timeout" for c in atts(r)) for r in rs),
                sum(any(c.get("stop_reason") in CUT_OFF for c in atts(r)) for r in rs)))

    L += ["", "## Per problem (key probability correct / samples)", "",
          "Each cell: direct · WebPPL after feedback.", "",
          "| problem | level | " + " | ".join(models) + " |", "|" + "---|" * (2 + len(models))]
    for pid in problems:
        lvl = next(r["level"] for r in allr if r["problem"] == pid)
        cells = []
        for m in models:
            d, w = by(direct, model=m, problem=pid), by(repair, model=m, problem=pid)
            cells.append("%s · %s" % ("%d/%d" % (sum(map(key_ok, d)), len(d)) if d else "-",
                                      "%d/%d" % (sum(map(key_ok, w)), len(w)) if w else "-"))
        L.append("| %s | %d | %s |" % (pid, lvl, " | ".join(cells)))

    wrong = [r for r in direct if not key_ok(r)]
    if wrong:
        truth = {}
        for st in sets:
            truth.update(json.load(open(TRUTH[st], encoding="utf-8")))
        L += ["", "## Direct answers that were wrong", "", "| model | problem | answers given (one per wrong sample) | truth |",
              "|---|---|---|---|"]
        groups = collections.defaultdict(list)
        for r in wrong:
            groups[(r["model"], r["problem"])].append(r["grade"].get("value"))
        for (m, pid), vals in sorted(groups.items()):
            L.append("| %s | %s | %s | %.4f |" % (m, pid, ", ".join("none" if v is None else "%.4g" % v for v in vals),
                                                 truth[pid]["answer"]))

    bad = [r for r in repair if not key_ok(r)]
    if bad:
        L += ["", "## WebPPL items whose final program misses the key probability", "",
              "| model | problem | sample | attempts | final status | detail |", "|---|---|---|---|---|---|"]
        for r in sorted(bad, key=lambda r: (r["model"], r["problem"], r["sample"])):
            g = r["grade"]
            detail = g.get("detail") or ("tv=%s, key=%s" % (g.get("tv"), (r.get("key") or {}).get("value")))
            L.append("| %s | %s | %d | %s | %s | %s |" % (r["model"], r["problem"], r["sample"],
                                                         " → ".join(a["grade"]["status"] for a in r["attempts"]),
                                                         g["status"], str(detail).replace("|", "\\|")[:160]))

    L += ["", "## Output length (average output tokens per item, thinking included)", "",
          "| model | direct | WebPPL (all attempts) | direct replies cut off at the output limit |", "|---|---|---|---|"]
    for m in models:
        cells = []
        for rs, many in ((by(direct, model=m), False), (by(repair, model=m), True)):
            vals = []
            for r in rs:
                us = [a.get("usage") for a in r["attempts"]] if many else [r.get("usage")]
                ts = [out_tokens(u) for u in us]
                if all(t is not None for t in ts):
                    vals.append(sum(ts))
            cells.append("%.0f" % (sum(vals) / len(vals)) if vals else "-")
        cut = sum(r.get("stop_reason") in CUT_OFF for r in by(direct, model=m))
        L.append("| %s | %s | %s | %d |" % (m, cells[0], cells[1], cut))

    L += cost_section(direct, repair, levels)
    write_costs_csv(out_dir, direct, repair)

    errs = d_err + r_err
    if errs:
        L += ["", "## API errors (not graded and not in the cost tables, since a failed call returns no usage; "
              "rerun with --resume or the same --out)", ""]
        L += ["- %s %s %s #%d: %s" % (r["mode"], r["model"], r["problem"], r["sample"], r["grade"].get("detail", "")[:200])
              for r in errs]

    text = "\n".join(L) + "\n"
    with open(os.path.join(out_dir, "summary.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    summarize(sys.argv[1])
