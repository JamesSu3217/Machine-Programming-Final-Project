"""Explicit native endpoints. No credential discovery on import or fallback routing."""
import json
import os
import urllib.request as http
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
    return {"model": request["model_id"], field: request["token_limit"],
            "messages": messages, **request["native_control_preview"]}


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
                req, timeout=1800 if request["thinking"] == "on" else 600) as reply:
            result = json.load(reply)
    except HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}. Stopped without retry.") from None
    except (URLError, OSError, ValueError):
        raise RuntimeError("Transport or decoding failure. Check billing before resuming.") from None
    if name == "claude":
        text = "".join(b["text"] for b in result["content"] if b["type"] == "text")
        stop = result.get("stop_reason")
    else:
        choice = result["choices"][0]
        text = choice["message"].get("content") or ""
        stop = choice.get("finish_reason")
    return dict(response=text, stop_reason=stop, usage=result.get("usage"),
                returned_model=result.get("model"), response_id=result.get("id"))
