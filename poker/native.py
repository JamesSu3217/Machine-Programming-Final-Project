"""Explicit native endpoints. No credential discovery on import or fallback routing."""
import json
import os
import urllib.request as http
from http.client import HTTPException
from urllib.error import HTTPError, URLError

from .benchmark import ROOT

PROVIDERS = {
    "claude": ("Claude Sonnet 5.5", "CLAUDE_API_KEY", "https://api.anthropic.com/v1/messages"),
    "gpt": ("GPT-6.1 Terra", "GPT_API_KEY", "https://api.openai.com/v1/chat/completions"),
    "deepseek": ("DeepSeek V4.1 Flash", "DEEPSEEK_API_KEY", "https://api.deepseek.com/chat/completions"),
    "glm": ("GLM-5.2", "GLM_API_KEY", None),
}
GLM = ("https://open.bigmodel.cn/api/paas/v4", "https://api.z.ai/api/paas/v4")


def credentials(name, path=ROOT / ".env"):
    _, var, url = PROVIDERS[name]
    values = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            k, sep, v = line.partition("=")
            if sep and k.strip() in (var, "GLM_BASE_URL"):
                values[k.strip()] = v.strip().strip("'\"")
    key = os.getenv(var) or values.get(var)
    if not key or not key.isascii() or any(ch.isspace() for ch in key):
        raise ValueError(f"Missing or malformed {var}")
    if name == "glm":
        base = (os.getenv("GLM_BASE_URL") or values.get("GLM_BASE_URL", "")).rstrip("/")
        if base not in GLM:
            raise ValueError("Set GLM_BASE_URL to the native host matching the GLM key")
        url = base + "/chat/completions"
    return url, key


def payload(name, request, messages):
    field = "max_completion_tokens" if name == "gpt" else "max_tokens"
    body = {"model": request["model_id"], field: request["token_limit"],
            "messages": messages, **request["native_control_preview"]}
    if request.get("system"):
        if name == "claude":
            body["system"] = request["system"]
        else:
            body["messages"] = [{"role": "system", "content": request["system"]}, *messages]
    return body


class TransportError(RuntimeError):
    """Never expose provider messages, tokens or headers in logs."""
    def __init__(self, kind, status=None):
        self.kind, self.status = kind, status
        super().__init__(f"Provider failure ({kind}, HTTP {status})")


def classify(status, data):
    error = data.get("error", data) if isinstance(data, dict) else {}
    code = str(error.get("code", "")) if isinstance(error, dict) else ""
    message = str(error).lower()
    if status == 402 or code in ("1113", "insufficient_quota", "billing_hard_limit_reached") or any(
            s in message for s in ("credit balance", "insufficient balance", "余额不足", "insufficient_quota")):
        return TransportError("funds", status)
    if status in (401, 403):
        return TransportError("auth", status)
    if code in ("1302", "1305") or status in (429, 529):
        return TransportError("rate", status)
    return TransportError("transient" if status in (408, 409, 500, 502, 503, 504) else "request", status)


class NoRedirect(http.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def send(name, url, key, request, messages):
    headers = {"Content-Type": "application/json"}
    if name == "claude":
        headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
    else:
        headers["Authorization"] = "Bearer " + key
    data = json.dumps(payload(name, request, messages)).encode()
    req = http.Request(url, data=data, headers=headers)
    try:
        with http.build_opener(NoRedirect()).open(
                req, timeout=request["timeout_s"]) as reply:
            result = json.load(reply)
    except HTTPError as e:
        try:
            body = json.loads(e.read(16384))
        except (ValueError, OSError, HTTPException):
            body = {}
        raise classify(e.code, body) from None
    except (URLError, OSError, ValueError, HTTPException):
        raise TransportError("transient") from None
    try:
        if "error" in result:
            raise classify(200, result)
        if name == "claude":
            text = "".join(b["text"] for b in result["content"] if b["type"] == "text")
            stop = result.get("stop_reason")
        else:
            choice = result["choices"][0]
            text = choice["message"].get("content") or ""
            stop = choice.get("finish_reason")
        if not isinstance(text, str):
            raise ValueError
    except (KeyError, IndexError, TypeError, ValueError):
        raise TransportError("decode") from None
    return dict(response=text, stop_reason=stop, usage=result.get("usage"),
                returned_model=result.get("model"), response_id=result.get("id"))
