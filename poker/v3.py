"""Frozen game prompts and one-shot model harness for poker-v3."""
import json
import re

from . import styles
from .benchmark import problem

# Standard primer from liars-dice/ldice/textbook/prompts.py at 977d174.
PRIMER = """WebPPL quick reference (WebPPL is a functional subset of JavaScript):
- Define values with `var x = ...;`. No `for`/`while` loops and no reassignment; use recursion, `map`, `repeat(n, fn)`, `mapData({data: xs}, fn)`.
- Random choices: `flip(p)` (true with probability p), `uniformDraw([...])`, `randomInteger(n)` (0..n-1),
  `categorical({vs: [...], ps: [...]})`, `sample(dist)`.
- Distribution objects: `Bernoulli({p: ...})`, `Categorical({vs: [...], ps: [...]})`.
- Observations: `condition(boolean)`, `observe(dist, value)`, `factor(score)`.
- `mem(fn)` makes a random function return the same value every time it is called with the same arguments.
- Inference: `Infer({method: 'enumerate'}, thunk)` returns a distribution; `sample`, `expectation` work on distributions.
- The value of the last expression in a function body is returned, but prefer an explicit `return`."""


def prompt(case, method):
    two_streets = "turn_action" in case
    common = "Problem:\n" + (styles.problem(case) if two_streets else problem(case))
    if method == "direct":
        return "You are an expert in probability.", (
            "Answer the following probability question. You may reason step by step, "
            "but do not write or run any code.\n\n" + common +
            "\nGive probabilities in [0,1] summing to one, each with at least eight decimal places. "
            "End your reply with a final line in this format (illustrative numbers only):\n"
            'FINAL ANSWER: {"win":0.25000000,"tie":0.15000000,"lose":0.60000000}')
    if method != "webppl":
        raise ValueError(method)
    fields = ("turnCategory (turn), category (river) and outcome" if two_streets else "category and outcome")
    observation = "both observed opponent actions" if two_streets else "the observed bet"
    return "You are an expert in probability and in the probabilistic programming language WebPPL.", (
        "Translate the following problem into a WebPPL program.\n\n" + common + f"""
Requirements:
- Define a zero-argument function `var model = function() {{ ... }};`.
- We supply `hands`, the table above in order as an array of objects with fields
  cards (array of two strings), weight (number), {fields} (strings as shown).
  Use this array without redeclaring it. Sample the hidden hand from the prior explicitly.
- Condition on {observation} using condition, observe or factor.
- Return exactly one string from model: "win", "tie" or "lose" from your perspective.
- We will run exact enumeration on model. Do not call Infer yourself or print anything.
  Do not hardcode the answer. No imports, external packages or file operations.
- Reply with exactly one code block: ```javascript ... ```

""" + PRIMER)


FENCE = re.compile(r"```[ \t]*[\w.+-]*[ \t]*\r?\n(.*?)```", re.S)
MODEL = re.compile(r"\bvar\s+model\s*=\s*function\s*\(\s*\)")
# Markdown emphasis can close before or after the colon, or wrap the answer.
# Keep the original JSON untouched and measure literal prompt compliance separately.
MARKER = re.compile(r"FINAL ANSWER\*{0,3}\s*[:：][\s*]*", re.I)


def source(text):
    blocks = FENCE.findall(text)
    if blocks:
        return next((b.strip() for b in reversed(blocks) if MODEL.search(b)), blocks[-1].strip())
    return text.strip() if "```" not in text else ""


def direct(text, parse):
    """Use the last valid marked object. Only unmarked replies get the unique-object fallback."""
    parts = MARKER.split(text)
    if len(parts) == 1:
        return parse(text, "direct", "recovered")
    for part in reversed(parts[1:]):
        obj = re.match(r"(\{[^{}]*\})", part)
        if obj:
            try:
                return parse(obj[1], "direct", "strict")
            except ValueError:
                pass
    raise ValueError("Missing valid marked distribution")


def compliant(text, method):
    if method == "webppl":
        block = FENCE.fullmatch(text.strip())
        return bool(block and "```" not in block[1] and MODEL.search(block[1]))
    line = text.strip().split("\n")[-1]
    match = re.fullmatch(r"FINAL ANSWER:\s*(\{[^{}]*\})", line)
    return bool(match and len(re.findall(r":\s*[01]\.\d{8,}\s*(?=[,}])", match[1])) == 3)


def harness(code, case, marker):
    # Only the table in the question enters the sandbox. Tag the harness output per execution.
    fields = styles.FIELDS if "turn_action" in case else ("cards", "weight", "category", "outcome")
    table = [{k: h[k] for k in fields} for h in case["hands"]]
    return "var hands = JSON.parse(" + json.dumps(json.dumps(table)) + ");\n" + code + """
;
var __d = Infer({method: 'enumerate'}, model);
var __rows = map(function(x) { return [x, Math.exp(__d.score(x))]; }, __d.support());
console.log('""" + marker + """' + JSON.stringify(__rows));
"""


def feedback(status, text):
    from .plan import diagnostic
    if status in ("missing_output", "invalid_output"):
        detail = ('Define var model = function() { ... }; returning just "win", "tie" or "lose". '
                  'Use the supplied hands. Do not run inference or print results.')
    elif status in ("runtime", "timeout", "syntax"):
        detail = diagnostic(status, text)
    else:
        raise ValueError("Only program failures permit feedback")
    return (f"WebPPL 0.9.15 exact enumeration failed ({status}). {detail}\n"
            "Keep the original requirements. Return the complete corrected program in one code block.")
