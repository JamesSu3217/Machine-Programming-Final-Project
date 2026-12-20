"""Coverage-aware v3 exports and position-clustered paired comparisons."""
import random
from collections import defaultdict
from statistics import mean

from . import accounting, styles
from .benchmark import read_rows, write_rows
from .journal import Journal, NAMES, index
from .plan import load_config
from .score import contrasts, evaluate

GROUP = ("task", "dataset", "protocol", "split", "model", "thinking", "prompt_variant")
METADATA = ("request_id", "case_id", "position_id", "policy", "method", "sample", "range_size")
GRADE = ("status", "valid", "tvd_pass", "strict_pass", "textbook_pass", "decision_correct",
         "attempt", "tvd", "action", "regret", "call_ev_error", "prediction", "format_compliant")


def select(row, fields):
    return {k: row.get(k) for k in fields}


def team(requests, rows, attempts, calls, failures):
    grades = index(rows, lambda a: (a["request_id"], a["stage"]))
    replies = index(calls, lambda a: (a["request_id"], a["attempt"]))
    results = index(attempts, lambda a: (a["request_id"], a["attempt"]))
    transport = defaultdict(list)
    for f in failures:
        transport[f["request_id"]].append(select(f, ("attempt", "kind", "http_status", "latency_s",
                                                    "queue_s", "called_at")))
    for r in requests:
        rid = r["request_id"]
        first, final = [select(grades[rid, s], GRADE) for s in ("first", "final")]
        n = final["attempt"]
        attempts_meta = []
        for i in range(1, n+1):
            a = results[rid, i]
            call = replies.get((rid, i), {})
            detail = select(call, ("usage", "returned_model", "called_at", "stop_reason", "endpoint",
                                   "queue_s", "latency_s"))
            detail.update(select(a, ("attempt", "status", "docker_s", "docker_queue_s", "truncated",
                                     "format_compliant")))
            detail.update(tokens=accounting.tokens(detail["usage"]), api_s=detail.pop("latency_s"),
                          reasoning_tokens=accounting.reasoning(detail["usage"]),
                          feedback=i > 1, grade=first if i == 1 else final if i == n else
                          dict(status=a["status"], valid=False, tvd_pass=False))
            attempts_meta.append(detail)
        entry = select(r, GROUP + METADATA + ("model_id", "temperature", "native_control_preview",
                                               "token_limit", "timeout_s"))
        if r["dataset"] == styles.DATASET:
            entry.update(turn_action=r["turn_action"], table_schema=r["table_schema"])
        complete = final["status"] not in ("missing", "pending_repair", "api_error", "truncated")
        entry.update(problem=r["case_id"], category=r["policy"], sample=r["sample"] - 1,
                     repair_protocol="webppl-model-v3" if r["method"] == "webppl" else None,
                     model=NAMES[r["model"]] + ("-think" if r["thinking"] == "on" else ""),
                     mode="repair" if r["method"] == "webppl" else "direct",
                     first=first, grade=final, complete=complete, n_attempts=n, attempts=attempts_meta,
                     awaiting_execution=(rid, n + 1) in replies, transport=transport[rid])
        yield entry


def rate(num, den):
    return dict(count=num, denominator=den, percent=round(100*num/den, 4) if den else None)


def usage(records):
    missing = sum(a["tokens"] is None for a in records)
    return (None if missing else sum(a["tokens"] for a in records)), missing


def statistics(planned, paired):
    done = [r for r in planned if r["complete"]]
    n = len(done)
    web = planned[0]["method"] == "webppl"
    before = sum(r["first"]["tvd_pass"] for r in done)
    after = sum(r["grade"]["tvd_pass"] for r in done)
    ran = sum(r["first"]["valid"] for r in done)
    repaired = [r for r in done if r["n_attempts"] > 1]
    recovered = sum(r["grade"]["tvd_pass"] for r in repaired)
    calls = [a for r in done for a in r["attempts"]]
    repairs = [a for a in calls if a["feedback"]]
    if (not before <= ran <= n or after-before != recovered or
            not len(repaired) <= len(repairs) <= 2*len(repaired)):
        raise ValueError("Inconsistent attempt counts")
    total, missing = usage(calls)
    overhead, absent = usage(repairs)
    good = [r for r in done if r["grade"]["valid"]]
    both = [r for r in good if (r["case_id"], r["sample"]) in paired]
    result = dict(planned=len(planned), evaluated=n, incomplete=len(planned)-n,
                  questions=len({r["case_id"] for r in done}), valid=len(good), paired_valid=len(both),
                  first_accuracy=rate(before, n), final_accuracy=rate(after, n),
                  total_tokens=total, missing_usage_calls=missing,
                  execution_success=rate(ran, n) if web else None,
                  repair_recovery=rate(recovered, len(repaired)) if web else None,
                  repair_calls=len(repairs) if web else None, repair_tokens=overhead if web else None,
                  missing_repair_usage=absent if web else None,
                  first_format=rate(sum(bool(r["first"]["format_compliant"]) for r in done), n),
                  final_format=rate(sum(bool(r["grade"]["format_compliant"]) for r in done), n),
                  transport_events=sum(len(r["transport"]) for r in planned))
    for metric in ("decision_correct", "strict_pass", "textbook_pass"):
        result[metric] = rate(sum(r["grade"][metric] for r in done), n)
    for metric in ("tvd", "regret", "call_ev_error"):
        for label, group in (("valid", good), ("paired", both)):
            result[metric + "_" + label + "_mean"] = mean(r["grade"][metric] for r in group) if group else None
    return result


def bootstrap(pairs):
    # Same seed and percentile indices as compare72.py. Resample positions, never individual policies.
    clusters = defaultdict(list)
    for direct, web in pairs:
        clusters[direct["position_id"]].append(web["grade"]["tvd_pass"] - direct["grade"]["tvd_pass"])
    supplement = bool(pairs) and pairs[0][0]["dataset"] == styles.DATASET
    boards, size = (8, 2) if supplement else (15, 3)
    if len(clusters) != boards or any(len(ds) != size for ds in clusters.values()):
        return None
    totals = [sum(ds) for ds in clusters.values()]
    rng = random.Random(72)
    draws = sorted(100*sum(rng.choices(totals, k=boards))/len(pairs) for _ in range(10000))
    return dict(positions=boards, draws=10000, delta_pp=100*sum(totals)/len(pairs),
                low_pp=draws[250], high_pp=draws[9749])


def board_scores(items, actions):
    groups = defaultdict(dict)
    for r in items:
        groups[r["position_id"], r["sample"]][r["policy"]] = r
    evaluated = []
    for group in groups.values():
        a, b = (group[p] for p in styles.POLICIES)
        if a["complete"] and b["complete"]:
            evaluated.append((actions[a["case_id"]] != actions[b["case_id"]],
                              a["grade"]["tvd_pass"] and b["grade"]["tvd_pass"],
                              a["grade"]["decision_correct"] and b["grade"]["decision_correct"]))
    result = dict(planned=len(groups), evaluated=len(evaluated),
                  both_correct=rate(sum(hit for _, hit, _ in evaluated), len(evaluated)))
    for flag, name in ((True, "switch"), (False, "unchanged")):
        decisions = [hit for switch, _, hit in evaluated if switch == flag]
        result[name + "_both_decisions"] = rate(sum(decisions), len(decisions))
    return result


def summaries(trials):
    groups = defaultdict(list)
    for r in trials:
        groups[tuple(r[k] for k in GROUP)].append(r)
    actions = None
    for key, group in groups.items():
        supplement = group[0]["dataset"] == styles.DATASET
        for field in (None, "policy", "turn_action" if supplement else "range_size"):
            buckets = defaultdict(list)
            for r in group:
                buckets[r.get(field)].append(r)
            for value, rows in buckets.items():
                methods = {m: [r for r in rows if r["method"] == m] for m in ("direct", "webppl")}
                lookup = [index(items, lambda r: (r["case_id"], r["sample"])) for items in methods.values()]
                d, w = lookup
                if d.keys() != w.keys():
                    raise ValueError("Missing method in paired plan")
                pairs = [(d[k], w[k]) for k in d if d[k]["complete"] and w[k]["complete"]]
                valid = {k for k in d if d[k]["grade"]["valid"] and w[k]["grade"]["valid"]}
                row = dict(zip(GROUP, key), breakdown=field or "all", value=value, paired=len(pairs),
                           paired_valid=len(valid), planned_pairs=len(d), bootstrap=None)
                row.update({m: statistics(items, valid) for m, items in methods.items()})
                if field is None and row["split"] == "evaluation":
                    if supplement:
                        if actions is None:
                            actions = {r["id"]: r["optimal"] for r in read_rows(styles.DIRECTORY / "answers.jsonl")}
                        for method, items in methods.items():
                            row[method]["boards"] = board_scores(items, actions)
                    if len(pairs) == len(d):
                        row["bootstrap"] = bootstrap(pairs)
                yield row


def report(directory, requests, responses):
    ledger, calls, failures = [], [], []
    if responses.resolve() == (directory / "responses.jsonl").resolve():
        log = Journal(directory, load_config(directory / "protocol.json"), requests)
        attempts, calls, failures, ledger = log.results, log.calls, log.failures, log.ledger
    else:
        if (directory / "reservations.jsonl").exists():
            raise ValueError("Use a separate offline plan for external records")
        attempts = read_rows(responses)
    rows = list(evaluate(requests, attempts, 2))
    trials = list(team(requests, rows, attempts, calls, failures))
    summary = list(summaries(trials))
    write_rows(directory / "scores.jsonl", rows)
    write_rows(directory / "team.jsonl", trials)
    write_rows(directory / "summary.jsonl", summary)
    write_rows(directory / "contrasts.jsonl", contrasts(rows))
    write_rows(directory / "spending.jsonl", ledger)
    for entry in ledger:
        print(entry["provider"], entry["account"], entry["currency"],
              "estimated", entry["estimate_nano"]/1e9, "held", entry["held_nano"]/1e9)
    print(f"Evaluated {sum(r['complete'] for r in trials)}/{len(trials)} planned trials.")
