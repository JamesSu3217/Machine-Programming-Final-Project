"""Token counts and US-dollar cost of one model call (PLAN.md section 8), shared by build_problems/ and schemeB-pilot/.

Prices come from task1-textbook/prices.json (dollars per million tokens). Every provider reports usage differently:
  Anthropic          input_tokens, cache_read_input_tokens, cache_creation_input_tokens, output_tokens (thinking
                     is billed as output and already counted in output_tokens, not reported apart)
  OpenAI-compatible  prompt_tokens (cached ones included), completion_tokens, total_tokens,
                     prompt_tokens_details.cached_tokens, completion_tokens_details.reasoning_tokens;
                     DeepSeek reports cache hits as prompt_cache_hit_tokens;
                     Gemini leaves its thinking tokens out of completion_tokens: they are total - prompt - completion.
Billed output = completion (or output) tokens plus any such hidden thinking tokens. Cached input is charged at the
cached price when prices.json has one, otherwise at the full input price. DeepSeek is priced at its peak rate
(the off-peak rate is half), so DeepSeek costs are an upper bound; calls keep their time so this can be redone.
Standard library only.
"""
import json, os

PRICES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prices.json")
_prices = None


def prices():
    global _prices
    if _prices is None:
        _prices = json.load(open(PRICES, encoding="utf-8"))["models"]
    return _prices


def split_usage(usage):
    """{"input": uncached input, "cached_input": cached input, "output": billed output (thinking included),
    "thinking": thinking tokens when the provider reports them, else None}, or None without usage."""
    if not usage:
        return None
    if "input_tokens" in usage:                                   # Anthropic
        return {"input": usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0),
                "cached_input": usage.get("cache_read_input_tokens", 0),
                "output": usage.get("output_tokens", 0), "thinking": None}
    prompt, comp = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
    hidden = max(usage.get("total_tokens", prompt + comp) - prompt - comp, 0)
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or usage.get("prompt_cache_hit_tokens") or 0
    reasoning = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
    return {"input": prompt - cached, "cached_input": cached, "output": comp + hidden,
            "thinking": reasoning if reasoning is not None else (hidden or None)}


def tokens(usage):
    """(input tokens with cached ones, billed output tokens), (0, 0) without usage."""
    u = split_usage(usage)
    return (0, 0) if not u else (u["input"] + u["cached_input"], u["output"])


def cost_usd(model_id, usage):
    """Dollars for one call, or None when the model has no price or the call has no usage (mock, API error)."""
    p, u = prices().get(model_id), split_usage(usage)
    if not p or not u:
        return None
    cached_price = p["cached_input"] if p.get("cached_input") is not None else p["input"]
    return round((u["input"] * p["input"] + u["cached_input"] * cached_price + u["output"] * p["output"]) / 1e6, 8)
