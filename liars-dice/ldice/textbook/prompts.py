# Adapted from task1-textbook/pilot/prompts.py at ad6db0cad20890794772633adef00b3856d765f1.
"""Prompt template for the pilot: the model translates a problem into a WebPPL program.

The model never computes the answer itself; we run its program with exact enumeration
and compare the output distribution with the reference (see grader.py).
"""

SYSTEM = "You are an expert in probability and in the probabilistic programming language WebPPL."

WEBPPL_PRIMER = """WebPPL quick reference (WebPPL is a functional subset of JavaScript):
- Define values with `var x = ...;`. No `for`/`while` loops and no reassignment; use recursion, `map`, `repeat(n, fn)`, `mapData({data: xs}, fn)`.
- Random choices: `flip(p)` (true with probability p), `uniformDraw([...])`, `randomInteger(n)` (0..n-1),
  `categorical({vs: [...], ps: [...]})`, `sample(dist)`.
- Distribution objects: `Bernoulli({p: ...})`, `Categorical({vs: [...], ps: [...]})`.
- Observations: `condition(boolean)`, `observe(dist, value)`, `factor(score)`.
- `mem(fn)` makes a random function return the same value every time it is called with the same arguments.
- Inference: `Infer({method: 'enumerate'}, thunk)` returns a distribution; `sample`, `expectation` work on distributions.
- The value of the last expression in a function body is returned, but prefer an explicit `return`."""

FORMALIZE_TEMPLATE = """Translate the following problem into a WebPPL program.

Problem:
{description}

Requirements:
- Define a function that takes no arguments: `var model = function() {{ ... }};`
- The return value of `model` must be: {return_spec}
- Use `condition`, `observe` or `factor` for observations where appropriate.
- Do NOT call `Infer` on `model` yourself and do not print anything: we will run exact enumeration on `model`.
  (If the problem requires reasoning inside the model, e.g. one agent reasoning about another, use
  `Infer({{method: 'enumerate'}}, ...)` for those inner computations.)
- Reply with exactly one code block: ```javascript ... ```

{primer}"""


def formalize_prompt(problem, primer=True):
    return FORMALIZE_TEMPLATE.format(description=problem["description"],
                                     return_spec=problem["return_spec"],
                                     primer=WEBPPL_PRIMER if primer else "").strip()


ENHANCED_GUIDELINES = """Additional WebPPL programming guidelines:

- Use WebPPL's built-in functional primitives.
- Use filter(function(x) { return ...; }, xs) instead of xs.filter(...) or _.filter(...).
- Use map(function(x) { return ...; }, xs) instead of xs.map(...).
- Avoid JavaScript array methods that accept callbacks.
- Prefer immutable data structures and functional recursion."""
