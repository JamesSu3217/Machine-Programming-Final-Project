"""Shared helpers for the problem-building tools (CONSTRUCTION_PLAN.md section 5).

Paths, the seed list, fact lists, model calls with a call log and cost, JSON replies, and running WebPPL.
Standard library only. Keys come from the shared file final project/.env through pilot/providers.py.
"""
import csv, datetime, hashlib, json, os, re, sys, time

TOOLS = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.dirname(TOOLS)                       # task1-textbook/build_problems
ROOT = os.path.dirname(BUILD)                        # task1-textbook
PILOT = os.path.join(ROOT, "pilot")
sys.path.insert(0, PILOT)
import providers   # noqa: E402
import grader      # noqa: E402
import costs       # noqa: E402  (token counts and dollar cost, shared with schemeB-pilot)

SEEDS_CSV = os.path.join(ROOT, "bench", "seeds", "seeds.csv")
DOSSIERS = os.path.join(ROOT, "bench", "seeds")
CONFIG = os.path.join(BUILD, "config.json")
ASSIGN = os.path.join(BUILD, "assignments.csv")
FACTS = os.path.join(BUILD, "facts")
REFERENCE = os.path.join(BUILD, "reference")
VERIFY = os.path.join(BUILD, "verify")
STORIES = os.path.join(BUILD, "stories")
CHECK = os.path.join(BUILD, "check")
ANSWERS = os.path.join(BUILD, "answers")
LOGS = os.path.join(BUILD, "logs")
PROMPTS = os.path.join(BUILD, "prompts")
FAMILIES = ["claude", "gpt", "gemini", "deepseek", "glm", "qwen"]
RATE_LIMIT_WAITS = 6          # waits after an HTTP 429 per call (60 s, 120 s, ...), not counted as attempts


def config():
    return json.load(open(CONFIG, encoding="utf-8"))


def hkey(*parts):
    return hashlib.sha256(":".join(str(p) for p in parts).encode()).hexdigest()


def seeds():
    """seed_id -> row of bench/seeds/seeds.csv, in draw order."""
    return {r["seed_id"]: r for r in csv.DictReader(open(SEEDS_CSV, encoding="utf-8"))}


def assignments():
    """instance id -> row of assignments.csv (writer, checkers, target tier), seeds in draw order, each seed's
    instances in order."""
    if not os.path.exists(ASSIGN):
        sys.exit("missing %s: run build_problems/tools/assign.py first" % os.path.relpath(ASSIGN, ROOT))
    return {r["instance"]: r for r in csv.DictReader(open(ASSIGN, encoding="utf-8"))}


def base_seed(instance_id):
    """The seed an instance comes from: S23-2 -> S23. The first instance of a seed has the seed's own id (S23); the
    second is <seed>-2 (77 x 2, Yibo 2026-11-30)."""
    return instance_id.split("-")[0]


def instance_no(instance_id):
    return int(instance_id.split("-")[1]) if "-" in instance_id else 1


def instances():
    """Every instance id, in the order of assignments.csv."""
    return list(assignments())


def dossier(seed_id):
    """The seed's source material (bench/seeds/<seed>.md). For a bnlearn seed the network file itself is added,
    because the dossier lists only the variables and parents, not the tables."""
    text = open(os.path.join(DOSSIERS, base_seed(seed_id) + ".md"), encoding="utf-8").read()
    if os.path.exists(fact_path(seed_id)):
        # more source material named in the fact list: the full text of a cut-off exercise, the chapter's code around the
        # drawn block, or the library code whose rules the fact list writes out
        f = load_facts(seed_id)
        for item in f.get("source_extra", []):
            if "file" in item:
                body = open(os.path.join(ROOT, item["file"]), encoding="utf-8").read()
                if "lines" in item:
                    a, b = item["lines"]
                    body = "\n".join(body.splitlines()[a - 1:b])
                text += "\n\n## More source: %s%s\n\n%s\n\n```\n%s\n```\n" % (
                    item["file"], (" lines %d-%d" % tuple(item["lines"])) if "lines" in item else "", item.get("why", ""), body.strip())
            else:
                text += "\n\n## More source: %s\n\n%s\n\n> %s\n" % (item["title"], item.get("why", ""), item["text"])
    s = seeds()[base_seed(seed_id)]
    if s["source"] == "bnlearn":
        bif = open(os.path.join(ROOT, s["file"]), encoding="utf-8").read()
        text += "\n\n## The network file %s\n\n```\n%s\n```\n" % (s["file"], bif.strip())
    return text


def prompt(name):
    return open(os.path.join(PROMPTS, name + ".txt"), encoding="utf-8").read()


def prompts_hash(names):
    """A short fingerprint of the prompt files a step uses; a check made with other prompts counts as stale."""
    return hashlib.sha256("\n".join(prompt(n) for n in names).encode("utf-8")).hexdigest()[:12]


# ---------------------------------------------------------------- fact lists

def fact_path(seed_id):
    return os.path.join(FACTS, seed_id + ".json")


def load_facts(seed_id):
    p = fact_path(seed_id)
    if not os.path.exists(p):
        sys.exit("missing fact list %s" % os.path.relpath(p, ROOT))
    return json.load(open(p, encoding="utf-8"))


def save_facts(seed_id, f):
    json.dump(f, open(fact_path(seed_id), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    open(fact_path(seed_id), "a", encoding="utf-8").write("\n")


def fmt_number(v):
    """How a parameter value is written in the facts and the story: 0.55, 12, 0.125."""
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, int) or (isinstance(v, float) and v.is_integer() and abs(v) >= 1):
        return str(int(v))
    return ("%.6f" % v).rstrip("0").rstrip(".")


def param_values(f, which="value"):
    """{name: value} for the chosen numbers (which="value") or the source's numbers (which="original")."""
    out = {}
    for name, p in f["params"].items():
        v = p.get(which)
        if v is None and which == "value" and p.get("kind") == "fixed":
            v = p.get("original")
        if isinstance(v, list):
            out[name] = v
        else:
            out[name] = v
    return out


def render_text(text, values):
    def sub(m):
        name, idx = m.group(1), m.group(2)
        v = values[name]
        if v is not None and idx is not None:
            v = v[int(idx)]
        if v is None:                                   # number not chosen yet: keep the placeholder
            return "{%s}" % m.group(0)[1:-1]
        return fmt_number(v)
    return re.sub(r"\{([A-Za-z_][A-Za-z0-9_]*)(?:\[(\d+)\])?\}", sub, text)


def knob_values(f, values=None):
    """The knobs as integers. A knob may be an expression in the params, like "{floors} ** {passengers}", when the
    problem's size depends on numbers that are drawn later; it is computed with the chosen numbers."""
    values = values or param_values(f)
    out = {}
    for k, v in f["knobs"].items():
        if isinstance(v, str):
            expr = re.sub(r"\{([A-Za-z_][A-Za-z0-9_]*)\}", lambda m: repr(values[m.group(1)]), v)
            import math
            v = eval(expr, {"__builtins__": {"len": len, "sum": sum, "max": max, "min": min,
                                              "factorial": math.factorial, "comb": math.comb}}, {})
        out[k] = v if isinstance(v, float) else int(v)
    return out


def query_of(f, values=None):
    """The fact list's query function with its placeholders filled in (e.g. "v === {passengers}"), because the
    query is also applied to the tested models' programs, which have no PARAMS."""
    return render_text(f["query"], values or param_values(f))


def render_facts(f, values=None, with_changes=False, skip_tables=False):
    """The fact list as numbered plain-text lines, numbers filled in. skip_tables leaves out the probability-table
    facts of bnlearn seeds (marked "table"), which a script inserts into the problem text instead."""
    values = values or param_values(f)
    lines = []
    for item in f["facts"]:
        if skip_tables and item.get("table"):
            continue
        lines.append("%s. %s" % (item["id"], render_text(item["text"], values)))
    lines.append("%s. Question: %s" % (f["question"]["id"], render_text(f["question"]["text"], values)))
    if with_changes:
        # the check against the source also sees what a program returns (quantities returned with the key question)
        lines.append("Return format of a program that solves it: %s" % render_text(f["return_spec"], values))
        lines.append("")
        lines.append("Deliberate changes from the source (each with its reason):")
        for c in f.get("changes", []):
            lines.append("- [%s] %s. Reason: %s" % (c["kind"], render_text(c["what"], values), render_text(c["why"], values)))
        if not f.get("changes"):
            lines.append("- none")
    return "\n".join(lines)


def strip_labels(text, labels):
    """The text without value names that contain digits (like the child network's "<5" or "5-12"), so that
    they are not taken for numbers; labels come from the fact list's "labels" field."""
    for lab in sorted(labels or [], key=len, reverse=True):
        text = text.replace(lab, " ")
    return text


def numbers_in(text):
    """Every number written in a text, as strings like '0.55' or '4' (digits only, no words)."""
    return re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?!\w)", text)


_UNITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
          "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}


def number_words(text):
    """Whole numbers written in English words, as digit strings: 'Five students' -> '5', 'twenty-one' -> '21',
    'three hundred and six' -> '306' (up to 999). The story's number check accepts these as well as digits
    (Yibo, 2026-12-01): a writer may spell out a number, for instance at the start of a sentence."""
    units = {w: i for i, w in enumerate(_UNITS)}
    out = []
    for m in re.finditer(r"[A-Za-z]+(?:[- ](?:and[- ])?[A-Za-z]+)*", text):
        words = [w for w in re.split(r"[- ]", m.group(0).lower()) if w]
        total, cur, seen = None, 0, False
        for w in words + ["."]:
            if w in units:
                cur += units[w]
                seen = True
            elif w in _TENS:
                cur += _TENS[w]
                seen = True
            elif w == "hundred" and seen:
                cur *= 100
            elif w == "and" and seen:
                continue
            else:
                if seen:
                    out.append(str(cur))
                cur, seen = 0, False
    return out


# ---------------------------------------------------------------- model calls

def model_configs():
    return {c["name"]: c for c in json.load(open(os.path.join(PILOT, "models.json"), encoding="utf-8"))["models"]}


def usage_tokens(usage):
    """(input tokens, billed output tokens with thinking) for any provider: see pilot/costs.py."""
    return costs.tokens(usage)


def cost_usd(model_id, usage):
    """Dollars for one call from prices.json (pilot/costs.py), None without a price or usage."""
    return costs.cost_usd(model_id, usage)


class DailyLimitError(RuntimeError):
    """The provider refused because a per-day request limit is used up; rerun after it resets."""


def call_model(config_name, system, user, seed_id, step, save_dir=None, tag=None, max_attempts=3, want_json=False,
               validate=None):
    """Call one model config, log the call (logs/calls.jsonl) and keep the raw exchange in save_dir.

    want_json: the reply must contain a JSON object; a reply without one counts as a format error.
    validate: a function reply -> parsed value or None (None = format error); used instead of want_json.
    A format error or an API error is retried; at most max_attempts calls in all (the plan allows 2 retries).
    A rate-limit refusal (HTTP 429, which Gemini words as "exceeded your current quota") is not a model reply: it is
    logged as rate_limited, the tool waits (60 s, 120 s, ... up to RATE_LIMIT_WAITS times per call) and asks again
    without counting an attempt. A 429 that names a daily limit (Gemini's free tier allows 20 requests per model
    per day) is logged as daily_limit and raises DailyLimitError at once, with the time until the limit resets.
    Returns (text, parsed_json_or_None, record).
    """
    cfg = dict(model_configs()[config_name])
    temp = None if cfg.get("sampling_params") is False else cfg.get("temperature")
    providers.load_env()
    os.makedirs(LOGS, exist_ok=True)
    last_err = None
    waits = 0
    attempt = 0
    while attempt < max_attempts:
        attempt += 1
        rec = {"time": datetime.datetime.now().isoformat(timespec="seconds"), "seed": seed_id, "step": step,
               "tag": tag, "config": config_name, "model": cfg["model"], "attempt": attempt}
        try:
            out = providers.complete(cfg, system, user, temperature=temp)
        except providers.ProviderError as e:
            last_err = "api_error: %s" % str(e)[:300]
            if "HTTP 429" in str(e) and ("PerDay" in str(e) or "per day" in str(e)):
                # a daily limit (Gemini free tier: 20 requests per model per day); waiting minutes cannot help
                rec.update(status="daily_limit", error=last_err)
                _log(rec)
                m = re.search(r"retry in ([0-9hms.]+)", str(e))
                raise DailyLimitError("%s %s %s: %s has used its daily request limit; it resets in %s"
                                      % (seed_id, step, config_name, cfg["model"], m.group(1) if m else "(unknown)"))
            if "HTTP 429" in str(e) and waits < RATE_LIMIT_WAITS:
                waits += 1
                rec.update(status="rate_limited", error=last_err)
                _log(rec)
                time.sleep(60 * waits)
                attempt -= 1
                continue
            rec.update(status="api_error", error=last_err)
            _log(rec)
            continue
        inp, outp = usage_tokens(out.get("usage"))
        split = costs.split_usage(out.get("usage")) or {}
        rec.update(input_tokens=inp, output_tokens=outp, cached_input_tokens=split.get("cached_input"),
                   thinking_tokens=split.get("thinking"), cost_usd=cost_usd(cfg["model"], out.get("usage")),
                   latency_s=out.get("latency_s"), stop_reason=out.get("stop_reason"))
        check = validate or (extract_json if want_json else None)
        parsed = check(out["text"]) if check else None
        if check and parsed is None:
            last_err = "format_error: the reply is not in the required form"
            rec.update(status="format_error")
            _log(rec)
            _save(save_dir, tag, attempt, system, user, out["text"], rec)
            continue
        rec.update(status="ok")
        _log(rec)
        _save(save_dir, tag, attempt, system, user, out["text"], rec)
        return out["text"], parsed, rec
    raise RuntimeError("%s %s %s failed after %d attempts: %s" % (seed_id, step, config_name, max_attempts, last_err))


def _log(rec):
    with open(os.path.join(LOGS, "calls.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _save(save_dir, tag, attempt, system, user, reply, rec):
    if not save_dir:
        return
    os.makedirs(save_dir, exist_ok=True)
    name = "%s_try%d.json" % (tag or "call", attempt)
    json.dump({"record": rec, "system": system, "user": user, "reply": reply},
              open(os.path.join(save_dir, name), "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def extract_json(text):
    """The last JSON object in a reply (models sometimes wrap it in a code fence or add words around it)."""
    if not text:
        return None
    cands = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if not cands:
        start = text.find("{")
        end = text.rfind("}")
        cands = [text[start:end + 1]] if 0 <= start < end else []
    for c in reversed(cands):
        try:
            v = json.loads(c)
            if isinstance(v, dict):
                return v
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------- WebPPL

def params_prelude(values):
    return "var PARAMS = %s;\n" % json.dumps(values)


def reference_code(seed_id, values):
    """The reference program with its numbers filled in: a PARAMS line followed by reference/<seed>.wppl."""
    body = open(os.path.join(REFERENCE, seed_id + ".wppl"), encoding="utf-8").read()
    return params_prelude(values) + body


def run_reference(seed_id, values, query=None, timeout=300):
    return grader.run_program(reference_code(seed_id, values), query=query, timeout=timeout)


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")
