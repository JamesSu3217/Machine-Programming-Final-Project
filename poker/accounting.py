"""Local estimates based on the P01 rate assumptions. No provider balance queries."""
import json
import re
from decimal import Decimal

from .native import GLM

# Currency, uncached input, cached read, cache write, output per million.
# Use peak DeepSeek and the more expensive Claude write tier for conservative planning.
RATES = {
    "claude": ("USD", 2, .1, 4, 10),
    "gpt": ("USD", 1, .05, 1.25, 5),
    "deepseek": ("CNY", 2, .04, 2, 8),
    "glm": ("CNY", 8, 2, 8, 28),
}


def tokens(usage):
    u = usage or {}
    for k in ("total_tokens", "totalTokens"):
        if type(u.get(k)) is int:
            return u[k]
    for i, o in (("input_tokens", "output_tokens"), ("prompt_tokens", "completion_tokens"),
                 ("inputTokens", "outputTokens")):
        if type(u.get(i)) is int and type(u.get(o)) is int:
            return u[i] + u[o] + (u.get("cache_creation_input_tokens", 0) +
                                  u.get("cache_read_input_tokens", 0) if i == "input_tokens" else 0)
    return None


def reasoning(usage):
    u = usage or {}
    return (u.get("completion_tokens_details") or {}).get(
        "reasoning_tokens", (u.get("output_tokens_details") or {}).get("thinking_tokens"))


def price(rates, usage):
    """Integer nanounits avoid floating point accumulation across reservations."""
    u = usage or {}
    if "input_tokens" in u:
        costs = (u["input_tokens"], u.get("cache_read_input_tokens", 0),
                 u.get("cache_creation_input_tokens", 0), u.get("output_tokens"))
    elif type(u.get("prompt_tokens")) is int:
        details = u.get("prompt_tokens_details") or {}
        hit = details.get("cached_tokens", u.get("prompt_cache_hit_tokens", 0))
        write = details.get("cache_write_tokens", 0)
        costs = (u["prompt_tokens"] - hit - write, hit, write, u.get("completion_tokens"))
    else:
        return None
    if any(type(n) is not int or n < 0 for n in costs):
        return None
    return sum(int(Decimal(str(rate)) * 1000) * n for rate, n in zip(rates, costs, strict=True))


def settings(name, endpoint, options):
    currency, *rates = RATES[name]
    if name == "glm" and endpoint.startswith(GLM[1]) and not {"rates", "currency"} <= options.keys():
        raise ValueError("Supply the international GLM currency and rates explicitly")
    account = options.get("account", "default")
    currency = options.get("currency", currency)
    rates = options.get("rates", rates)
    if (options.keys() - {"account", "currency", "rates", "limit"}
            or not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", account)
            or not re.fullmatch(r"[A-Z]{3}", currency) or len(rates) != 4
            or any(type(v) not in (float, int) or not 0 < v <= 100000
                   or Decimal(str(v)).as_tuple().exponent < -3 for v in rates)):
        raise ValueError("Invalid billing settings")
    limit = Decimal(str(options["limit"])) if "limit" in options else None
    if limit is not None and (not limit.is_finite() or limit <= 0):
        raise ValueError("Invalid currency limit")
    return dict(provider=name, account=account, currency=currency, rates=rates), (
        None if limit is None else int(limit * 10**9))


def reserve(billing, body, output_limit):
    # Conservative input proxy, including previous turns. Provider tokenizers may differ.
    size = len(json.dumps(body, ensure_ascii=False).encode()) + 256
    rates = billing["rates"]
    return price([max(rates[:3]), *rates[1:]],
                 dict(input_tokens=size, output_tokens=output_limit))


def ledger(reservations, calls, failures):
    """Unmatched reservations, missing usage and ambiguous failures retain their allowance."""
    replies = {c["reservation"]: c for c in calls}
    errors = {f["reservation"]: f for f in failures}
    groups = {}
    for r in reservations:
        b = r["billing"]
        key = (b["provider"], b["account"], b["currency"])
        g = groups.setdefault(key, dict(zip(("provider", "account", "currency"), key),
                                        http_calls=0, failures=0, uncertain=0, estimate_nano=0, held_nano=0))
        g["http_calls"] += 1
        rid = r["reservation"]
        cost = None
        if rid in replies:
            cost = price(b["rates"], replies[rid].get("usage"))
        if rid in errors:
            g["failures"] += 1
            if errors[rid]["kind"] in ("rate", "auth", "funds", "request"):
                cost = 0
        if cost is None:
            g["held_nano"] += r["allowance_nano"]
            g["uncertain"] += 1
        else:
            g["estimate_nano"] += cost
    return list(groups.values())
