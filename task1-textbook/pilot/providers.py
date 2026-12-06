"""Minimal model API clients using only the Python standard library.

Supported providers (set "provider" in models.json):
  anthropic          Anthropic Messages API (Claude)
  openai_compatible  any /chat/completions endpoint (DeepSeek, Qwen via DashScope, OpenRouter, ...)
  mock               offline fake model for testing the pipeline (no network)
"""
import json
import os
import random
import re
import time
import urllib.error
import urllib.request

RETRY_STATUS = {408, 409, 429, 500, 502, 503, 504, 529}
LIMIT_STATUS = {429, 529}     # "too many requests" / "overloaded": the caller may lower its concurrency (on_limit)
NO_BALANCE = ("Insufficient Balance", "余额不足")   # replies meaning the account has no money left
SPEND_LIMIT = "spend-based rate limit"   # Gemini API: dollars per rolling 10 minutes for the account's tier
SPEND_WAITS = 15                          # at most 15 one-minute waits per request for that limit


class ProviderError(Exception):
    pass


class ProviderTimeout(ProviderError):
    """No reply within the config's timeout, raised at once (no retry) when the config sets "retry_timeouts": false;
    schemeB-pilot/run_b.py then counts the request as one failed try (Yibo, 2026-12-04)."""


# The shared key file for the whole project (final project/.env), used by problem building and the experiments.
SHARED_ENV = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".env"))


def load_env(path=None):
    """Load KEY=VALUE lines into os.environ: first the shared final project/.env, then `path` if given.
    Variables that are already set win, so the shared file wins over `path`."""
    _load_env_file(SHARED_ENV)
    if path:
        _load_env_file(path)


def _load_env_file(path):
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def _post(url, headers, body, timeout, max_retries=5, on_limit=None, retry_timeouts=True):
    """POST JSON with retries. on_limit(status, message), if given, is called on every rate-limit reply (LIMIT_STATUS)
    before the retry, so a caller can lower how many requests it sends at once (schemeB-pilot/run_b.py)."""
    data = json.dumps(body).encode("utf-8")
    delay = 2.0
    spend_waits = 0
    attempt = -1
    while attempt < max_retries - 1:
        attempt += 1
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:3000]
            if any(t in msg for t in NO_BALANCE):
                # the account has run out of money (DeepSeek: HTTP 402; Zhipu GLM: HTTP 429 with code 1113): retrying or
                # sending fewer requests at once cannot help, so give up at once (2026-12-05)
                raise ProviderError("HTTP %d from %s (account balance used up): %s" % (e.code, url, msg))
            if on_limit is not None and e.code in LIMIT_STATUS:
                on_limit(e.code, msg)
            if e.code == 429 and SPEND_LIMIT in msg and spend_waits < SPEND_WAITS:
                # Gemini's spend-based limit counts dollars over a rolling 10 minutes: wait a minute and send again,
                # without using up one of the ordinary retries (2026-12-05)
                spend_waits += 1
                attempt -= 1
                time.sleep(60 + 10 * random.random())
                continue
            if e.code in RETRY_STATUS and attempt < max_retries - 1:
                time.sleep(delay + random.random())
                delay *= 2
                continue
            raise ProviderError("HTTP %d from %s: %s" % (e.code, url, msg))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            timed_out = isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError)
            if timed_out and not retry_timeouts:
                raise ProviderTimeout("no reply within %ss from %s" % (timeout, url))
            if attempt < max_retries - 1:
                time.sleep(delay + random.random())
                delay *= 2
                continue
            raise ProviderError("network error calling %s: %s" % (url, e))
    raise ProviderError("gave up after %d attempts" % max_retries)


def _api_key(cfg):
    env = cfg.get("api_key_env")
    key = os.environ.get(env) if env else None
    if not key:
        raise ProviderError("missing API key: set environment variable %s (or put it in final project/.env)" % env)
    return key


def _base_url(cfg, default=None):
    """The config's base_url, unless base_url_env names an environment variable (or a line of final project/.env)
    that is set: then that value, so a key and the address that goes with it can both live in .env (Qwen's Token
    Plan, 2026-12-05)."""
    env = cfg.get("base_url_env")
    url = (os.environ.get(env) or "").strip() if env else ""
    return (url or cfg.get("base_url") or default).rstrip("/")


def _messages(user):
    """`user` is one user message (a string) or a whole conversation: a list of {"role", "content"} dicts."""
    return list(user) if isinstance(user, list) else [{"role": "user", "content": user}]


def call_anthropic(cfg, system, user, temperature, on_limit=None):
    headers = {"x-api-key": _api_key(cfg), "anthropic-version": "2023-06-01", "content-type": "application/json"}
    body = {"model": cfg["model"], "max_tokens": cfg.get("max_tokens", 8000), "system": system,
            "messages": _messages(user)}
    if temperature is not None:
        body["temperature"] = temperature
    body.update(cfg.get("extra_body", {}))
    url = _base_url(cfg, "https://api.anthropic.com") + "/v1/messages"
    out = _post(url, headers, body, cfg.get("timeout", 600), max_retries=cfg.get("max_retries", 5), on_limit=on_limit,
                retry_timeouts=cfg.get("retry_timeouts", True))
    text = "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text")
    return {"text": text, "usage": out.get("usage"), "stop_reason": out.get("stop_reason")}


def call_openai_compatible(cfg, system, user, temperature, on_limit=None):
    headers = {"Authorization": "Bearer " + _api_key(cfg), "Content-Type": "application/json"}
    # OpenAI's reasoning models take max_completion_tokens instead of max_tokens ("max_tokens_field" in models.json)
    body = {"model": cfg["model"], cfg.get("max_tokens_field", "max_tokens"): cfg.get("max_tokens", 8000),
            "messages": [{"role": "system", "content": system}] + _messages(user)}
    if temperature is not None:
        body["temperature"] = temperature
    body.update(cfg.get("extra_body", {}))
    url = _base_url(cfg) + "/chat/completions"
    out = _post(url, headers, body, cfg.get("timeout", 600), max_retries=cfg.get("max_retries", 5), on_limit=on_limit,
                retry_timeouts=cfg.get("retry_timeouts", True))
    choice = (out.get("choices") or [{}])[0]
    msg = choice.get("message", {})
    return {"text": msg.get("content") or "", "usage": out.get("usage"),
            "stop_reason": choice.get("finish_reason"),
            "reasoning_chars": len(msg.get("reasoning_content") or "")}


def call_mock(cfg, system, user, temperature, context):
    """Offline fake model. behavior 'reference' returns the reference program; 'noisy' drops its first observation line."""
    code = context["reference"]
    if cfg.get("behavior", "reference") == "noisy":
        code = re.sub(r"^\s*(condition|observe)\(.*$", "", code, count=1, flags=re.M)
    return {"text": "```javascript\n%s\n```" % code, "usage": None, "stop_reason": "mock"}


def complete(cfg, system, user, temperature=None, context=None, on_limit=None):
    """user: a string (one user message) or a list of {"role", "content"} messages for a multi-turn conversation."""
    provider = cfg["provider"]
    t0 = time.time()
    if provider == "anthropic":
        out = call_anthropic(cfg, system, user, temperature, on_limit)
    elif provider == "openai_compatible":
        out = call_openai_compatible(cfg, system, user, temperature, on_limit)
    elif provider == "mock":
        out = call_mock(cfg, system, user, temperature, context)
    else:
        raise ProviderError("unknown provider: %s" % provider)
    out["latency_s"] = round(time.time() - t0, 2)
    return out
