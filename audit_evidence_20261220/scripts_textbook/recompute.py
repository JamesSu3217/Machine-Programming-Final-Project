"""Task 3: independent recomputation of every textbook number, from the per-sample JSON records.
Writes textbook_trials.csv and textbook_cells.csv next to this script."""
import collections, csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import numpy as np

recs = [r for r in load_all() if r["grade"]["status"] != "api_error"]
P = problems()
T = truth()
by = {}
for r in recs:
    f, th = fam_think(r["_dir"])
    by[(r["mode"], f, th, r["problem"], r["sample"])] = r

# ------------------------------------------------------------------ trial table
trials = []
mismatch = collections.Counter()
mm_list = []
for (mode, f, th, pid, k), d in sorted(by.items()):
    if mode != "direct":
        continue
    p = P[pid]
    t = T[pid]["answer"]
    w = by.get(("repair", f, th, pid, k))
    # direct, two ways
    d_saved = d["grade"]["status"] == "pass"
    v_my = my_extract(d.get("response"))
    v_proj = proj_extract(d.get("response"))
    d_my = my_grade(t, v_my) == "pass"
    if d_my != d_saved:
        mismatch["direct my!=saved"] += 1
        mm_list.append((d["_rel"], "saved", d["grade"], "my", v_my, "truth", t))
    if my_grade(t, v_proj) != (d["grade"]["status"] if d["grade"]["status"] != "api_timeout" else "no_answer"):
        mismatch["direct proj_regrade!=saved status"] += 1
        mm_list.append((d["_rel"], "saved", d["grade"], "proj", v_proj, "truth", t))
    if (v_proj is None) != (d["grade"].get("value") is None) or (v_proj is not None and abs(v_proj - d["grade"]["value"]) > 1e-12):
        mismatch["direct proj value != saved value"] += 1
    if (v_my is None) != (v_proj is None) or (v_my is not None and abs(v_my - v_proj) > 1e-12):
        mismatch["direct my value != proj value"] += 1
        mm_list.append((d["_rel"], "myv", v_my, "projv", v_proj))
    if d.get("stop_reason") in CUT_OFF:
        d_state = "cut_off"
    elif d["grade"]["status"] == "api_timeout":
        d_state = "timeout"
    else:
        d_state = d["grade"]["status"]            # pass / wrong_answer / no_answer
    d_in, d_out = usage_tokens(d.get("usage"))
    row = {"model": f, "thinking": th, "problem_id": pid, "sample": k, "seed": p["seed"], "tier": p["tier"],
           "category": p["category"].split(":")[0], "writer": p["writer"],
           "truth": t, "direct_value": d["grade"].get("value"), "direct_status": d["grade"]["status"],
           "direct_stop_reason": d.get("stop_reason"), "direct_state": d_state,
           "direct_correct": int(d_saved), "direct_correct_my": int(d_my),
           "direct_in_tokens": d_in, "direct_out_tokens": d_out,
           "direct_cost": call_cost(d["model_id"], d.get("usage")), "direct_latency": d.get("latency_s") or 0}
    if w is not None:
        a0, fin = w["attempts"][0], w["attempts"][-1]
        k0, kf = a0.get("key"), w.get("key")
        first_saved = bool(k0) and k0["status"] == "pass"
        final_saved = bool(kf) and kf["status"] == "pass"
        first_my = bool(k0) and my_grade(t, k0.get("value")) == "pass"
        final_my = bool(kf) and my_grade(t, kf.get("value")) == "pass"
        if first_my != first_saved:
            mismatch["webppl first my!=saved"] += 1
            mm_list.append((w["_rel"], "first", k0, t))
        if final_my != final_saved:
            mismatch["webppl final my!=saved"] += 1
            mm_list.append((w["_rel"], "final", kf, t))
        if w["grade"] != fin["grade"]:
            mismatch["rec.grade != last attempt grade"] += 1
        if fin.get("key") is not None and fin["key"] != w["key"]:
            mismatch["rec.key != last attempt key"] += 1
        toks = [usage_tokens(a.get("usage")) for a in w["attempts"]]
        fs = fin["grade"]["status"]
        if final_saved:
            w_state = "correct"
        elif fs in TRY_AGAIN:
            w_state = "never_ran"
        else:
            w_state = "ran_wrong"
        row.update({
            "webppl_first_correct": int(first_saved), "webppl_final_correct": int(final_saved),
            "webppl_first_correct_my": int(first_my), "webppl_final_correct_my": int(final_my),
            "webppl_first_status": a0["grade"]["status"], "webppl_final_status": fs,
            "webppl_first_key_status": (k0 or {}).get("status"), "webppl_final_key_status": (kf or {}).get("status"),
            "webppl_final_value": (kf or {}).get("value"),
            "webppl_first_dist_pass": int(a0["grade"]["status"] == "pass"), "webppl_final_dist_pass": int(fs == "pass"),
            "n_attempts": w["n_attempts"], "webppl_state": w_state,
            "first_ran": int(a0["grade"]["status"] not in TRY_AGAIN),
            "first_ran_valid": int(a0["grade"]["status"] not in TRY_AGAIN and bool(k0) and k0.get("value") is not None),
            "first_ran_paper": int(a0["grade"]["status"] not in TRY_AGAIN and a0["grade"]["status"] != "format_mismatch"),
            "fed_back": int(w["n_attempts"] > 1),
            "regraded_1205": int("regraded_1205" in w),
            "webppl_in_tokens": sum(x[0] for x in toks), "webppl_out_tokens": sum(x[1] for x in toks),
            "webppl_cost": sum(call_cost(w["model_id"], a.get("usage")) for a in w["attempts"]),
            "webppl_latency": sum(a.get("latency_s") or 0 for a in w["attempts"]),
            "webppl_cut_off_calls": sum(a.get("stop_reason") in CUT_OFF for a in w["attempts"]),
            "webppl_api_timeouts": sum(a["grade"]["status"] == "api_timeout" for a in w["attempts"]),
        })
        if "regraded_1205" in w:
            ok = w["regraded_1205"]["key"]
            row["webppl_final_correct_before_regrade"] = int(bool(ok) and ok["status"] == "pass")
            row["webppl_final_status_before_regrade"] = w["regraded_1205"]["grade"]["status"]
    trials.append(row)

out("== grading cross-checks (my re-implementation vs saved fields) ==")
out(dict(mismatch))
for m in mm_list[:40]:
    out("  ", m)

cols = ["model", "thinking", "problem_id", "sample", "seed", "tier", "category", "writer", "truth",
        "direct_correct", "webppl_first_correct", "webppl_final_correct", "direct_state", "direct_status",
        "direct_stop_reason", "direct_value", "webppl_state", "webppl_first_status", "webppl_final_status",
        "webppl_first_key_status", "webppl_final_key_status", "webppl_final_value", "n_attempts", "first_ran",
        "first_ran_valid", "first_ran_paper", "fed_back", "regraded_1205", "webppl_final_correct_before_regrade",
        "direct_in_tokens", "direct_out_tokens", "webppl_in_tokens", "webppl_out_tokens", "direct_cost", "webppl_cost",
        "direct_correct_my", "webppl_first_correct_my", "webppl_final_correct_my"]
with open(os.path.join(HERE, "textbook_trials.csv"), "w", newline="", encoding="utf-8") as f:
    wr = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
    wr.writeheader()
    for r in trials:
        wr.writerow(r)
out("wrote textbook_trials.csv rows:", len(trials))

# ------------------------------------------------------------------ helpers
def cell(f, th, cond=lambda r: True, need_w=True):
    return [r for r in trials if r["model"] == f and r["thinking"] == th and cond(r) and (not need_w or "webppl_final_correct" in r)]


SEEDS = sorted(set(p["seed"] for p in P.values() if p.get("variant", "main") == "main"))
out("seeds:", len(SEEDS))


def boot_diff(rows, a="webppl_final_correct", b="direct_correct", B=10000, seed=20261220):
    """Cluster bootstrap over seeds (percentile). Statistic: pooled accuracy(a) - pooled accuracy(b) on the resample."""
    seeds = sorted(set(r["seed"] for r in rows))
    idx = {s: i for i, s in enumerate(seeds)}
    n = np.zeros(len(seeds)); da = np.zeros(len(seeds)); db = np.zeros(len(seeds))
    for r in rows:
        i = idx[r["seed"]]
        n[i] += 1; da[i] += r[a]; db[i] += r[b]
    rng = np.random.default_rng(seed)
    draw = rng.integers(0, len(seeds), size=(B, len(seeds)))
    N = n[draw].sum(1)
    stat = (da[draw].sum(1) - db[draw].sum(1)) / N
    point = (da.sum() - db.sum()) / n.sum()
    lo, hi = np.percentile(stat, [2.5, 97.5])
    return 100 * point, 100 * lo, 100 * hi, len(seeds)


def pc(x, n):
    return "%.1f" % (100.0 * x / n) if n else "-"


# ------------------------------------------------------------------ main table
out("\n== full_results.tex / extra_models.tex recomputation ==")
out("cell | n | direct | first | final | first_ran | first_ran_valid | fed | recovered | delta [CI] (seed A) | [CI] (seed B) | tok ratio (in+out) | (out only) ")
cells_csv = []
for f in FAMS:
    for th in ("off", "on"):
        rows = cell(f, th)
        if not rows:
            continue
        n = len(rows)
        s = lambda k: sum(r[k] for r in rows)
        fed = [r for r in rows if r["fed_back"]]
        rec = sum(r["webppl_final_correct"] for r in fed)
        pt, lo, hi, ns = boot_diff(rows)
        pt2, lo2, hi2, _ = boot_diff(rows, seed=7)
        dtok = s("direct_in_tokens") + s("direct_out_tokens"); wtok = s("webppl_in_tokens") + s("webppl_out_tokens")
        out("%s-%s | %d | %s (%d) | %s (%d) | %s (%d) | %s (%d) | %s (%d) | %d | %d/%d | %+.1f [%.1f, %.1f] | [%.1f, %.1f] | %.2f | %.2f | seeds=%d" % (
            f, th, n, pc(s("direct_correct"), n), s("direct_correct"), pc(s("webppl_first_correct"), n), s("webppl_first_correct"),
            pc(s("webppl_final_correct"), n), s("webppl_final_correct"), pc(s("first_ran"), n), s("first_ran"),
            pc(s("first_ran_valid"), n), s("first_ran_valid"), len(fed), rec, len(fed), pt, lo, hi, lo2, hi2,
            wtok / dtok, s("webppl_out_tokens") / s("direct_out_tokens"), ns))
        allrows_d = cell(f, th, need_w=False)
        cells_csv.append({"model": f, "thinking": th, "n": n, "direct_correct": s("direct_correct"),
                          "first_correct": s("webppl_first_correct"), "final_correct": s("webppl_final_correct"),
                          "first_ran": s("first_ran"), "first_ran_valid": s("first_ran_valid"), "first_ran_paper": s("first_ran_paper"), "fed_back": len(fed), "recovered": rec,
                          "never_ran": sum(r["webppl_state"] == "never_ran" for r in rows),
                          "ran_wrong": sum(r["webppl_state"] == "ran_wrong" for r in rows),
                          "direct_wrong_number": sum(r["direct_status"] == "wrong_answer" for r in rows),
                          "direct_no_number": sum(r["direct_status"] in ("no_answer", "api_timeout") for r in rows),
                          "direct_tokens_total": dtok, "webppl_tokens_total": wtok,
                          "direct_out_tokens_total": s("direct_out_tokens"), "webppl_out_tokens_total": s("webppl_out_tokens"),
                          "direct_cost_total": round(s("direct_cost"), 6), "webppl_cost_total": round(s("webppl_cost"), 6),
                          "final_dist_pass": s("webppl_final_dist_pass"), "first_dist_pass": s("webppl_first_dist_pass")})
# incomplete think cells (direct only)
for f in ("gemini", "qwen"):
    rows = cell(f, "on", need_w=False)
    cells_csv.append({"model": f, "thinking": "on (incomplete, direct only)", "n": len(rows),
                      "direct_correct": sum(r["direct_correct"] for r in rows),
                      "direct_wrong_number": sum(r["direct_status"] == "wrong_answer" for r in rows),
                      "direct_no_number": sum(r["direct_status"] in ("no_answer", "api_timeout") for r in rows),
                      "direct_tokens_total": sum(r["direct_in_tokens"] + r["direct_out_tokens"] for r in rows),
                      "direct_out_tokens_total": sum(r["direct_out_tokens"] for r in rows)})
    out("%s-on (incomplete) direct: n=%d correct=%d (%s) states=%s" % (f, len(rows), sum(r["direct_correct"] for r in rows),
        pc(sum(r["direct_correct"] for r in rows), len(rows)), dict(collections.Counter(r["direct_state"] for r in rows))))
ccols = ["model", "thinking", "n", "direct_correct", "first_correct", "final_correct", "first_ran", "first_ran_valid", "first_ran_paper", "fed_back",
         "recovered", "never_ran", "ran_wrong", "direct_wrong_number", "direct_no_number", "direct_tokens_total",
         "webppl_tokens_total", "direct_out_tokens_total", "webppl_out_tokens_total", "direct_cost_total", "webppl_cost_total",
         "first_dist_pass", "final_dist_pass"]
with open(os.path.join(HERE, "textbook_cells.csv"), "w", newline="", encoding="utf-8") as fo:
    wr = csv.DictWriter(fo, fieldnames=ccols)
    wr.writeheader()
    for c in cells_csv:
        wr.writerow(c)
out("wrote textbook_cells.csv")

# ------------------------------------------------------------------ pooled over 4 main models
out("\n== pooled (4 main models), textbook part ==")
for th in ("off", "on"):
    rows = [r for f in MAIN4 for r in cell(f, th)]
    n = len(rows)
    s = lambda k: sum(r[k] for r in rows)
    fed = [r for r in rows if r["fed_back"]]
    out(th, "n=%d direct=%d first=%d final=%d | fed_back=%d recovered=%d | never_ran=%d ran_wrong=%d | direct wrong_number=%d no_number=%d (cut_off=%d, no_answer_not_cut=%d, timeout=%d) direct_fail=%d" % (
        n, s("direct_correct"), s("webppl_first_correct"), s("webppl_final_correct"), len(fed), sum(r["webppl_final_correct"] for r in fed),
        sum(r["webppl_state"] == "never_ran" for r in rows), sum(r["webppl_state"] == "ran_wrong" for r in rows),
        sum(r["direct_status"] == "wrong_answer" for r in rows), sum(r["direct_status"] in ("no_answer", "api_timeout") for r in rows),
        sum(r["direct_state"] == "cut_off" for r in rows), sum(r["direct_state"] == "no_answer" for r in rows),
        sum(r["direct_state"] == "timeout" for r in rows), n - s("direct_correct")))
    dt = s("direct_in_tokens") + s("direct_out_tokens"); wt = s("webppl_in_tokens") + s("webppl_out_tokens")
    out("   tokens direct(in+out)=%d webppl(in+out)=%d ratio=%.3f | out-only direct=%d webppl=%d ratio=%.3f" % (
        dt, wt, wt / dt, s("direct_out_tokens"), s("webppl_out_tokens"), s("webppl_out_tokens") / s("direct_out_tokens")))
    out("   final statuses:", dict(collections.Counter(r["webppl_final_status"] for r in rows)))
    # per-cell deltas mean
    ds = [100 * (sum(r["webppl_final_correct"] - r["direct_correct"] for r in cell(f, th)) / 362) for f in MAIN4]
    out("   per-model delta:", ["%.2f" % x for x in ds], "mean=%.2f" % (sum(ds) / 4))

# ------------------------------------------------------------------ direct failure anatomy
out("\n== direct failure anatomy per cell ==")
for f in FAMS:
    for th in ("off", "on"):
        rows = cell(f, th, need_w=False)
        if not rows:
            continue
        st = collections.Counter(r["direct_state"] for r in rows)
        sr = collections.Counter(r["direct_stop_reason"] for r in rows)
        ok = st["pass"]
        # 'gave a number' = saved value not None
        num = [r for r in rows if r["direct_value"] is not None]
        okn = sum(r["direct_correct"] for r in num)
        cut_t4 = sum(r["direct_state"] == "cut_off" and r["tier"] == "T4" for r in rows)
        out("%s-%s n=%d states=%s stop=%s | gave number=%d correct among them=%d (%.1f%%) | cut_off in T4=%d | cut-off records that still have a number=%d | mean out tok=%.0f" % (
            f, th, len(rows), dict(st), dict(sr), len(num), okn, 100.0 * okn / len(num), cut_t4,
            sum(r["direct_stop_reason"] in CUT_OFF and r["direct_value"] is not None for r in rows),
            sum(r["direct_out_tokens"] for r in rows) / len(rows)))

# ------------------------------------------------------------------ tiers
out("\n== by tier: direct / webppl final (%), n; T3->T4 drops; T4 delta CI ==")
for f in FAMS:
    for th in ("off", "on"):
        if not cell(f, th):
            continue
        parts = []
        acc = {}
        for t in ("T1", "T2", "T3", "T4"):
            rows = cell(f, th, lambda r: r["tier"] == t)
            n = len(rows)
            d = sum(r["direct_correct"] for r in rows); w = sum(r["webppl_final_correct"] for r in rows)
            acc[t] = (100.0 * d / n, 100.0 * w / n)
            parts.append("%s n=%d %s/%s (%d/%d)" % (t, n, pc(d, n), pc(w, n), d, w))
        b3 = boot_diff(cell(f, th, lambda r: r["tier"] == "T3"))
        b4 = boot_diff(cell(f, th, lambda r: r["tier"] == "T4"))
        out("%s-%s | %s | drop T3->T4 direct %.1f webppl %.1f | T3 delta %+.1f [%.1f, %.1f] | T4 delta %+.1f [%.1f, %.1f] (seeds %d)" % (
            f, th, " | ".join(parts), acc["T3"][0] - acc["T4"][0], acc["T3"][1] - acc["T4"][1], b3[0], b3[1], b3[2], b4[0], b4[1], b4[2], b4[3]))

# ------------------------------------------------------------------ categories
out("\n== by category: direct / webppl final, delta [CI] ==")
for f in FAMS:
    for th in ("off", "on"):
        if not cell(f, th):
            continue
        parts = []
        for c in ("compute", "nested", "process"):
            rows = cell(f, th, lambda r: r["category"] == c)
            n = len(rows)
            d = sum(r["direct_correct"] for r in rows); w = sum(r["webppl_final_correct"] for r in rows)
            b = boot_diff(rows)
            parts.append("%s n=%d %s/%s %+.1f [%.1f, %.1f]%s" % (c, n, pc(d, n), pc(w, n), b[0], b[1], b[2], "*" if b[1] > 0 or b[2] < 0 else ""))
        out("%s-%s | %s" % (f, th, " | ".join(parts)))

# ------------------------------------------------------------------ agreement
out("\n== agreement (both give a number and |direct - webppl_final| <= tol(truth)) ==")
for f in FAMS:
    for th in ("off", "on"):
        rows = cell(f, th)
        if not rows:
            continue
        def agree(r, mode):
            a, b = r["direct_value"], r["webppl_final_value"]
            if a is None or b is None:
                return False
            if mode == "truthtol":
                return abs(a - b) <= tol(r["truth"])
            if mode == "owntol":
                return abs(a - b) <= max(0.0005, 0.02 * abs(b))
        for mode in ("truthtol", "owntol"):
            ag = [r for r in rows if agree(r, mode)]
            both = sum(r["direct_correct"] and r["webppl_final_correct"] for r in ag)
            anyc = sum(r["direct_correct"] or r["webppl_final_correct"] for r in ag)
            either = sum(1 for r in rows if r["direct_correct"] or r["webppl_final_correct"])
            only_d = sum(1 for r in rows if r["direct_correct"] and not r["webppl_final_correct"])
            only_w = sum(1 for r in rows if r["webppl_final_correct"] and not r["direct_correct"])
            out("%s-%s [%s] agree=%d (%.1f%%) both-correct among agree=%d (%.1f%%) any-correct among agree=%d | either=%d (%.1f%%) only_direct=%d only_webppl=%d" % (
                f, th, mode, len(ag), 100.0 * len(ag) / len(rows), both, 100.0 * both / len(ag) if ag else 0, anyc, either, 100.0 * either / len(rows), only_d, only_w))

# ------------------------------------------------------------------ own-written problems
out("\n== excluding each family's own written problems ==")
out("writers:", dict(collections.Counter(p["writer"] for p in P.values() if p.get("variant", "main") == "main")))
mx = 0
for f in FAMS:
    for th in ("off", "on"):
        rows = cell(f, th)
        if not rows:
            continue
        ex = [r for r in rows if r["writer"] != f]
        for k in ("direct_correct", "webppl_final_correct"):
            a = 100.0 * sum(r[k] for r in rows) / len(rows); b = 100.0 * sum(r[k] for r in ex) / len(ex)
            if f in MAIN4:
                mx = max(mx, abs(a - b))
            out("%s-%s %s: all %.1f (n=%d) -> excl own %.1f (n=%d) change %+.2f" % (f, th, k, a, len(rows), b, len(ex), b - a))
        b0 = boot_diff(ex)
        out("     delta excl own: %+.1f [%.1f, %.1f]" % b0[:3])
out("max |change| over the 4 main models:", "%.2f" % mx)

# ------------------------------------------------------------------ cost
out("\n== cost (prices.json list prices; cached input charged at full input price as in costs.py) ==")
for f in FAMS:
    for th in ("off", "on"):
        rows = cell(f, th)
        if not rows:
            continue
        n = len(rows)
        dc = sum(r["direct_cost"] for r in rows); wc = sum(r["webppl_cost"] for r in rows)
        dok = sum(r["direct_correct"] for r in rows); wok = sum(r["webppl_final_correct"] for r in rows)
        out("%s-%s direct: total $%.3f per item $%.4f per correct $%.4f | webppl: total $%.3f per item $%.4f per correct $%.4f | mean out tok %.0f / %.0f | mean latency %.0f / %.0f | attempts/item %.2f" % (
            f, th, dc, dc / n, dc / dok, wc, wc / n, wc / wok, sum(r["direct_out_tokens"] for r in rows) / n,
            sum(r["webppl_out_tokens"] for r in rows) / n, sum(r["direct_latency"] for r in rows) / n,
            sum(r["webppl_latency"] for r in rows) / n, sum(r["n_attempts"] for r in rows) / n))

# ------------------------------------------------------------------ regrade effect
out("\n== effect of regrade_1205 on final WebPPL accuracy ==")
for f in FAMS:
    for th in ("off", "on"):
        rows = cell(f, th)
        if not rows:
            continue
        rg = [r for r in rows if r["regraded_1205"]]
        before = sum(r.get("webppl_final_correct_before_regrade", r["webppl_final_correct"]) for r in rows)
        after = sum(r["webppl_final_correct"] for r in rows)
        d = sum(r["direct_correct"] for r in rows)
        flips = collections.Counter((r["webppl_final_correct_before_regrade"], r["webppl_final_correct"]) for r in rg)
        # recompute delta before regrade with CI
        for r in rows:
            r["_wb"] = r.get("webppl_final_correct_before_regrade", r["webppl_final_correct"])
        b = boot_diff(rows, a="_wb")
        out("%s-%s regraded records=%d flips(before,after)=%s | final correct before=%d (%.1f%%) after=%d (%.1f%%) | delta vs direct before %+.1f [%.1f, %.1f] after %+.1f" % (
            f, th, len(rg), dict(flips), before, 100.0 * before / len(rows), after, 100.0 * after / len(rows), b[0], b[1], b[2],
            100.0 * (after - d) / len(rows)))

# ------------------------------------------------------------------ dist-pass criterion (alternative)
out("\n== alternative criterion: whole-distribution pass (TV<1e-3) ==")
for f in FAMS:
    for th in ("off", "on"):
        rows = cell(f, th)
        if not rows:
            continue
        n = len(rows)
        kp = sum(r["webppl_final_correct"] for r in rows); dp = sum(r["webppl_final_dist_pass"] for r in rows)
        kp_not_dp = [r for r in rows if r["webppl_final_correct"] and not r["webppl_final_dist_pass"]]
        dp_not_kp = [r for r in rows if r["webppl_final_dist_pass"] and not r["webppl_final_correct"]]
        out("%s-%s key-pass=%d dist-pass=%d | key pass but dist not: %d %s | dist pass but key not: %d %s" % (
            f, th, kp, dp, len(kp_not_dp), dict(collections.Counter(r["webppl_final_status"] for r in kp_not_dp)),
            len(dp_not_kp), [(r["problem_id"], r["sample"], r["webppl_final_key_status"]) for r in dp_not_kp]))

json.dump(trials, open(os.path.join(HERE, "_trials.json"), "w", encoding="utf-8"))
