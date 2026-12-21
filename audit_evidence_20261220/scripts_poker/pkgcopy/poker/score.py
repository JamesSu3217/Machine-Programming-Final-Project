"""Score recorded final text or program stdout. Never execute model output."""
import json
import math
import re
from collections import defaultdict
from fractions import Fraction as F
from statistics import mean

from .benchmark import DATA, OUTCOMES, read_rows, write_rows, ev
from . import styles, v3
from .plan import data_directory

OBJECT = re.compile(r'\{[^{}]*\}')


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("Duplicate JSON key")
    return dict(pairs)


def parse(text, method, extraction, *, exact=False):
    if not isinstance(text, str):
        raise ValueError("Missing text")
    if method == "direct":
        if extraction == "v3":
            return v3.direct(text, lambda *args: parse(*args, exact=True))
        text = text.strip()
        fence = re.fullmatch(r'\x60{3}(?:json)?\s*(.*?)\s*\x60{3}', text, re.S)
        if fence:
            text = fence[1]
        if extraction == "recovered":
            # Reject multiple objects and nested objects rather than picking an answer.
            if text.count("{") != 1 or text.count("}") != 1:
                raise ValueError("Ambiguous response")
            match = OBJECT.search(text)
            if not match:
                raise ValueError("Missing JSON")
            text = match[0]
    elif method in ("webppl", "python"):
        lines = [line.removeprefix("RESULT_JSON:") for line in text.splitlines()
                 if line.startswith("RESULT_JSON:")]
        if len(lines) != 1:
            raise ValueError("Expected one result line")
        text = lines[0]
    else:
        raise ValueError(method)
    p = json.loads(text, object_pairs_hook=unique)
    if not isinstance(p, dict) or set(p) != set(OUTCOMES):
        raise ValueError("Wrong output keys")
    if any(type(x) not in (int, float) or not 0 <= x <= 1 for x in p.values()):
        raise ValueError("Invalid probability")
    if exact or extraction == "v3":
        invalid = abs(sum(F(str(v)) for v in p.values()) - 1) > F(1, 10**6)
    else:
        invalid = abs(math.fsum(p.values()) - 1) > 1e-6
    if invalid:
        raise ValueError("Not normalized")
    return p


def metrics(c, answer, p):
    target = {k: F(answer["posterior"][k]) for k in OUTCOMES}
    errors = {k: abs(F(str(p[k])) - target[k]) for k in OUTCOMES}
    pred_ev = ev(c, {k: F(str(v)) for k, v in p.items()})
    true_ev = F(answer["call_ev"])
    action = "call" if pred_ev >= 0 else "fold"
    regret = max(F(0), true_ev) - (true_ev if action == "call" else 0)
    tvd = sum(errors.values()) / 2
    return dict(valid=True, prediction=p, tvd=float(tvd), tvd_pass=tvd <= F(1, 1000),
                strict_pass=max(errors.values()) <= F(1, 10**6),
                textbook_pass=all(err <= max(F(1, 2000), target[k] / 50)
                                  for k, err in errors.items()),
                action=action, decision_correct=action in answer["optimal"],
                regret=float(regret), call_ev_error=float(abs(pred_ev - true_ev)))


def evaluate(requests, attempts, max_repairs):
    lookup = {r["request_id"]: r for r in requests}
    if len(lookup) != len(requests):
        raise ValueError("Repeated request ID")
    if not lookup:
        return
    if len({r.get("dataset") for r in requests}) != 1:
        raise ValueError("Score one dataset at a time")
    directory = data_directory(requests[0])
    items = {c["id"]: c for c in read_rows(directory / "cases.jsonl")}
    gold = {a["id"]: a for a in read_rows(directory / "answers.jsonl")}
    grouped = defaultdict(list)
    for a in attempts:
        if a["request_id"] not in lookup:
            raise ValueError("Unplanned response")
        grouped[a["request_id"]].append(a)
    for rid, request in lookup.items():
        c = items[request["case_id"]]
        history = sorted(grouped[rid], key=lambda a: a["attempt"])
        method = request["method"]
        if len(history) > 1 and (method == "direct" or max_repairs is None
                                 or len(history) > max_repairs + 1):
            raise ValueError("Unapproved repair")
        for i, a in enumerate(history, 1):
            if a["attempt"] != i:
                raise ValueError("Duplicate or non-contiguous attempt")
            if a["status"] not in ("ok", "syntax", "runtime", "timeout", "missing_output",
                                   "invalid_output", "api_error", "truncated"):
                raise ValueError("Unknown status")
            if i < len(history):
                if a["status"] in ("api_error", "truncated"):
                    raise ValueError("Transport or truncation is not repair feedback")
                if a["status"] == "ok":
                    try:
                        parse(a["text"], method, "v3" if request.get("protocol") else "strict")
                    except (ValueError, RecursionError):
                        continue
                    raise ValueError("A valid numerical response cannot trigger repair")
        for stage in (["first", "final"] if max_repairs else ["first"]):
            a = (history[0 if stage == "first" else -1] if history else
                 {"status": "missing", "attempt": 0})
            for extraction in (("v3",) if request.get("protocol") == "poker-v3" else ("strict", "recovered")):
                row = {k: request[k] for k in ("request_id", "case_id", "position_id",
                                                "policy", "model", "method", "thinking", "sample")}
                row.update(stage=stage, extraction=extraction, attempt=a["attempt"],
                           status=a["status"], valid=False, strict_pass=False,
                           tvd_pass=False, textbook_pass=False, decision_correct=False)
                if extraction == "v3":
                    row.update({k: request[k] for k in ("split", "task", "dataset", "protocol",
                                                        "prompt_variant", "range_size")})
                    if request["dataset"] == styles.DATASET:
                        row.update(turn_action=request["turn_action"], table_schema=request["table_schema"])
                    row["format_compliant"] = a.get("format_compliant", False)
                if a["status"] == "ok":
                    try:
                        p = parse(a.get("text"), method, extraction)
                    except (ValueError, RecursionError):
                        row["status"] = "invalid_output"
                        if extraction == "v3" and method == "direct":
                            row["format_compliant"] = False
                    else:
                        row.update(metrics(c, gold[c["id"]], p))
                if (stage == "final" and method != "direct" and 0 < len(history) <= max_repairs
                        and row["status"] in {"syntax", "runtime", "timeout", "missing_output",
                                              "invalid_output"}):
                    row["status"] = "pending_repair"
                yield row


def summarize(rows):
    groups = defaultdict(list)
    paired = defaultdict(dict)
    for r in rows:
        key = tuple(r[k] for k in ("model", "thinking", "stage", "extraction"))
        groups[key + (r["method"],)].append(r)
        paired[key][r["case_id"], r["sample"], r["method"]] = r
    for key, group in groups.items():
        good = [r for r in group if r["valid"]]
        both = [r for r in good if r["method"] != "python" and all(
            paired[key[:-1]].get((r["case_id"], r["sample"], m), {}).get("valid")
            for m in ("direct", "webppl"))]
        result = dict(zip(("model", "thinking", "stage", "extraction", "method"), key))
        result.update(planned=len(group), valid=len(good), paired_valid=len(both),
                      failures={s: sum(r["status"] == s for r in group)
                                for s in sorted({r["status"] for r in group} - {"ok"})})
        for metric in ("tvd_pass", "strict_pass", "textbook_pass", "decision_correct"):
            result[metric] = sum(r[metric] for r in group)
        for metric in ("tvd", "regret"):
            result[metric + "_valid_mean"] = mean(r[metric] for r in good) if good else None
            result[metric + "_paired_mean"] = mean(r[metric] for r in both) if both else None
        yield result


def contrasts(rows):
    """Compare paired probability shifts within one dataset."""
    if rows and rows[0].get("dataset") == styles.DATASET:
        yield from style_contrasts(rows)
        return
    gold = {a["id"]: a["posterior"] for a in read_rows(DATA / "answers.jsonl")}
    groups = defaultdict(dict)
    fields = ("model", "thinking", "method", "stage", "extraction", "position_id", "sample")
    for r in rows:
        groups[tuple(r[k] for k in fields)][r["policy"]] = r
    for key, by_policy in groups.items():
        base = by_policy["random"]
        for policy in ("omniscient", "private"):
            other = by_policy[policy]
            row = dict(zip(fields, key), policy=policy, valid=base["valid"] and other["valid"])
            if row["valid"]:
                expected = {k: float(F(gold[other["case_id"]][k]) - F(gold[base["case_id"]][k]))
                            for k in OUTCOMES}
                actual = {k: other["prediction"][k] - base["prediction"][k] for k in OUTCOMES}
                row.update(expected_shift=expected, predicted_shift=actual,
                           win_shift_absolute_error=abs(actual["win"] - expected["win"]))
            yield row


def style_contrasts(rows):
    """Keep the pilot's two histories distinct. Positive shifts mean persistent minus redraw."""
    fields = ("dataset", "split", "model", "thinking", "method", "stage", "position_id",
              "turn_action", "sample")
    groups = defaultdict(dict)
    gold = {a["id"]: a for a in read_rows(styles.DIRECTORY / "answers.jsonl")}
    for r in rows:
        groups[tuple(r[k] for k in fields)][r["policy"]] = r
    for key, by_policy in groups.items():
        a, b = (by_policy[p] for p in styles.POLICIES)
        x, y = gold[a["case_id"]], gold[b["case_id"]]
        row = dict(zip(fields, key), switch=x["optimal"] != y["optimal"],
                   complete=all(r["status"] not in ("missing", "pending_repair", "api_error", "truncated")
                                for r in (a, b)),
                   valid=a["valid"] and b["valid"])
        if row["complete"]:
            row.update(both_correct=a["tvd_pass"] and b["tvd_pass"],
                       both_decisions=a["decision_correct"] and b["decision_correct"])
        if row["valid"]:
            row.update(expected_shift={k: float(F(y["posterior"][k]) - F(x["posterior"][k]))
                                       for k in OUTCOMES},
                       predicted_shift={k: b["prediction"][k] - a["prediction"][k] for k in OUTCOMES})
        yield row


def checked_plan(directory):
    from .plan import load_config, manifest, style_config
    cfg = load_config(directory / "protocol.json")
    requests = read_rows(directory / "requests.jsonl")
    positions = {r["position_id"] for r in requests}
    if cfg.get("dataset") == styles.DATASET:
        if cfg != style_config():
            raise ValueError("Style protocol differs from the pinned settings")
        items = styles.verify()
    else:
        items = read_rows(DATA / "cases.jsonl")
    cases = [c for c in items if c["position_id"] in positions]
    if not requests or requests != list(manifest(cfg, cases)):
        raise ValueError("Request manifest differs from current cases or protocol")
    return cfg, requests


def team_results(requests, rows, calls):
    """One record per planned job. Only strict extraction enters the team export."""
    from .native import PROVIDERS
    names = {v[0]: k for k, v in PROVIDERS.items()}
    grades = defaultdict(dict)
    usage = defaultdict(list)
    for r in rows:
        if r["extraction"] == "strict":
            grades[r["request_id"]][r["stage"]] = {
                k: r.get(k) for k in ("attempt", "status", "valid", "tvd", "tvd_pass",
                                      "decision_correct", "regret", "prediction")}
    for call in calls:
        usage[call["request_id"]].append({k: call.get(k) for k in
            ("attempt", "called_at", "latency_s", "usage", "returned_model", "endpoint", "stop_reason")})
    for r in requests:
        rid = r["request_id"]
        g = grades[rid]
        last = g.get("final", g["first"])
        yield dict(request_id=rid, problem=r["case_id"], category=r["policy"],
                   model=names[r["model"]] + ("-think" if r["thinking"] == "on" else ""),
                   model_id=r["model_id"], sample=r["sample"], temperature=r["temperature"],
                   mode={"webppl": "repair"}.get(r["method"], r["method"]),
                   n_attempts=last["attempt"], first=g["first"], grade=last, attempts=usage[rid])


def score(directory, responses):
    cfg, requests = checked_plan(directory)
    if cfg.get("protocol") == "poker-v3":
        from .report import report
        return report(directory, requests, responses)
    rows = list(evaluate(requests, read_rows(responses), cfg["max_repairs"]))
    write_rows(directory / "scores.jsonl", rows)
    write_rows(directory / "summary.jsonl", summarize(rows))
    write_rows(directory / "contrasts.jsonl", contrasts(rows))
    calls = directory / "calls.jsonl"
    if cfg.get("team_output_schema") == "poker-v1":
        logs = read_rows(calls) if calls.exists() and responses == directory / "responses.jsonl" else []
        write_rows(directory / "team.jsonl", team_results(requests, rows, logs))
    print(f"Scored {len(requests)} planned requests in {directory}")
