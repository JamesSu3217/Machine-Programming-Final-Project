"""Rebuild the shareable poker inputs from the private journals, entirely offline."""
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from . import accounting, report, score
from .benchmark import read_rows
from .journal import Journal
from .plan import data_directory
from .results.summarize import ROOT, check, write, summarize

RUNS = {
    "full-v3": "8b8dc30fba2dd3ab99c32fb7e2e0e912012e2f6dde66c60da9379bb0b637842a",
    "styles-v1": "a52aba3e31075d01c6ee56186fc26554592290a7fae26d002880f6b800d475c6",
}


def status(g):
    if g["valid"]:
        return "pass" if g["tvd_pass"] else "wrong_distribution"
    return g["status"]


def tokens(a):
    u = a["usage"]
    output = u.get("output_tokens", u.get("completion_tokens"))
    total = accounting.tokens(u)
    check(total == a["tokens"] and 0 <= output <= total, "missing usage")
    return total - output, output


def extract(path, digest):
    cfg, requests = score.checked_plan(path)
    check(sha256((path/"requests.jsonl").read_bytes()).hexdigest() == digest, "unexpected manifest")
    log = Journal(path, cfg, requests)
    grades = list(score.evaluate(requests, log.results, 2))
    trials = list(report.team(requests, grades, log.results, log.calls, log.failures))
    summaries = list(report.summaries(trials))
    for key, value in (("scores", grades), ("team", trials), ("summary", summaries),
                       ("contrasts", list(score.contrasts(grades))), ("spending", log.ledger)):
        check(value == list(read_rows(path / (key + ".jsonl"))), f"{path.name} stale {key}")
    questions = {a["id"]: a for a in read_rows(data_directory(cfg)/"answers.jsonl")}
    targets = defaultdict(set)
    for r in requests:
        targets[r["position_id"]].add(tuple(questions[r["case_id"]]["optimal"]))
    probes = defaultdict(dict)
    for x in read_rows(path/"diagnostics-evaluation.jsonl"):
        edits = probes[x["request_id"]]
        check(x["edit"] not in edits, "duplicate replay")
        edits[x["edit"]] = (x["attempt"], int(x["classification"] == "pass"))
    cases, attempts = [], []
    ids = {r["request_id"] for r in requests if r["split"] == "evaluation"}
    calls = [a for a in log.calls if a["request_id"] in ids]
    check(len({(a["provider"], a["response_id"]) for a in calls}) == len(calls)
          and all(a["response_id"] and a["model_id"] == a["returned_model"] for a in calls),
          "duplicate or unmatched response")
    for r in trials:
        if r["split"] != "evaluation":
            continue
        rid, g, first = r["request_id"], r["grade"], r["first"]
        check(r["complete"] and not r["transport"] and not r["awaiting_execution"], rid)
        web = r["method"] == "webppl"
        key = dict(task=r["task"], dataset=r["dataset"], split=r["split"], protocol=r["protocol"],
                   prompt_variant=r["prompt_variant"], model=r["model"], model_id=r["model_id"],
                   setting=r["thinking"].title(), case=r["case_id"], sample=r["sample"],
                   method="Original WebPPL" if web else "Direct")
        seq = []
        for a in r["attempts"]:
            check(not a["truncated"], rid)
            i, o = tokens(a)
            grade = a["grade"]
            seq.append(dict(**key, attempt=a["attempt"], feedback=int(a["feedback"]),
                            raw_status=a["status"], status=status(grade),
                            valid=int(grade["valid"]), correct=int(grade["tvd_pass"]),
                            input=i, output=o, total=i+o, reported_reasoning=a["reasoning_tokens"],
                            api_s=a["api_s"], docker_s=a["docker_s"] if web else None,
                            stop=a["stop_reason"]))
        attempts.extend(seq)
        repairs = len(seq)-1
        gold = questions[r["case_id"]]
        row = dict(**key, position=r["position_id"], policy=r["policy"], range_size=r["range_size"],
                   turn_action=r.get("turn_action"), mode=r["mode"], problem=r["problem"],
                   repair_protocol=r["repair_protocol"], first_status=status(first), final_status=status(g),
                   first_valid=int(first["valid"]) if web else None, valid=int(g["valid"]),
                   first=int(first["tvd_pass"]), correct=int(g["tvd_pass"]),
                   repairs=repairs if web else None, repaired=int(repairs>0) if web else None,
                   recovered=int(repairs>0 and g["tvd_pass"]) if web else None,
                   repair_tokens=sum(x["total"] for x in seq[1:]) if web else None,
                   input=sum(x["input"] for x in seq), output=sum(x["output"] for x in seq),
                   total=sum(x["total"] for x in seq), strict_pass=int(g["strict_pass"]),
                   textbook_pass=int(g["textbook_pass"]), tvd=g["tvd"], decision=g["action"],
                   optimal="|".join(gold["optimal"]), decision_correct=int(g["decision_correct"]),
                   regret=g["regret"], call_ev_error=g["call_ev_error"],
                   switch=int(len(targets[r["position_id"]]) > 1) if r.get("turn_action") else None)
        for k in ("win", "tie", "lose"):
            row["target_"+k] = float(Fraction(gold["posterior"][k]))
            row["prediction_"+k] = (g["prediction"] or {}).get(k)
        edits = probes.pop(rid, {})
        expected = {"reversed", "reweighted"} if web and g["valid"] else set()
        check(set(edits) == expected and all(n == len(seq) for n, _ in edits.values()), rid)
        for edit in ("reversed", "reweighted"):
            row[edit] = edits[edit][1] if edits else None
        cases.append(row)
    check(not probes and len(calls) == len(attempts), "unexpected evaluation records")
    return cases, attempts, [x for x in summaries if x["split"] == "evaluation" and x["breakdown"] == "all"]


def main():
    cases, attempts, reference = [], [], []
    for name, digest in RUNS.items():
        c, a, s = extract(ROOT.parent/"runs"/name, digest)
        cases.extend(c)
        attempts.extend(a)
        reference.extend(s)
    write("cases.csv", cases)
    write("attempts.csv", attempts)
    tables = summarize()
    for row in tables["summary.csv"]:
        s, = [r for r in reference if (r["model"], r["dataset"]) == (row["model"], row["dataset"])]
        for method, prefix in (("direct", "direct"), ("webppl", "web")):
            ref = s[method]
            check(ref["evaluated"] == row["n"] and ref["total_tokens"] == row[prefix+"_tokens"]
                  and ref["final_accuracy"]["count"] == row[prefix+"_correct"]
                  and ref["decision_correct"]["count"] == row[prefix+"_decisions"], "score mismatch")
        w = s["webppl"]
        check((w["execution_success"]["count"], w["first_accuracy"]["count"],
               w["repair_recovery"]["count"], w["repair_recovery"]["denominator"],
               w["repair_calls"], w["repair_tokens"]) ==
              tuple(row[k] for k in ("first_valid", "web_first", "recovered", "repaired",
                                      "repair_calls", "repair_tokens")), "repair mismatch")
        check(all(row[k] == v for k, v in s["bootstrap"].items()), "interval mismatch")
    for filename, rows in tables.items():
        write(filename, rows)
    print(f"Verified {len(cases)} trials and {len(attempts)} replies against both archives.")


if __name__ == "__main__":
    main()
