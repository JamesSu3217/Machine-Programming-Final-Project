"""Produce local manifests, never send them. Unresolved settings stay null."""
import json
from itertools import product
from pathlib import Path

from .benchmark import ROOT, DATA, prompt, read_rows, write_rows, digest

MODELS = {
    "Claude Sonnet 5.5": ("claude-sonnet-5-5", "us.anthropic.claude-sonnet-5-5"),
    "GPT-6.1 Terra": ("gpt-6.1-terra", "us.openai.gpt-6.1-terra"),
    "DeepSeek V4.1 Flash": ("deepseek-flash", None),
    "GLM-5.2": ("glm-5.2", None),
}


def controls(model, thinking):
    """Semantic previews for the native routes in the textbook branch."""
    on = thinking == "on"
    if model == "Claude Sonnet 5.5":
        if on:
            return {"thinking": {"type": "adaptive"}}
        return {"thinking": {"type": "between_tools"}, "output_config": {"effort": "medium"}}
    if model == "GPT-6.1 Terra":
        return {} if on else {"reasoning_effort": "none"}
    return {"thinking": {"type": "enabled" if on else "disabled"}}


def load_config(path=ROOT / "protocol.json"):
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    if set(cfg["models"]) != set(MODELS) or cfg["thinking"] != ["off", "on"]:
        raise ValueError("Expected all four models and both thinking settings")
    if cfg["methods"] != ["direct", "webppl"]:
        raise ValueError("Set python_control separately")
    if cfg["python_control"] is not None and type(cfg["python_control"]) is not bool:
        raise ValueError("python_control must be true, false or null")
    for key, minimum in (("samples", 1), ("max_repairs", 0)):
        v = cfg[key]
        if v is not None and (type(v) is not int or v < minimum):
            raise ValueError(key)
    for k, route in cfg["models"].items():
        if route not in (None, "native", "bedrock") or (route == "bedrock" and not MODELS[k][1]):
            raise ValueError(f"Unknown route for {k}")
    return cfg


def manifest(cfg, items):
    methods = cfg["methods"] + (["python"] if cfg["python_control"] else [])
    # Emit the first comparison block even when replication is undecided.
    for c, model, mode, method, rep in product(items, MODELS, cfg["thinking"], methods,
                                               range(1, (cfg["samples"] or 1) + 1)):
        route = cfg["models"][model]
        text = prompt(c, method)
        yield {
            "request_id": f"{c['id']}/{model}/{mode}/{method}/{rep}",
            "case_id": c["id"], "position_id": c["position_id"], "policy": c["policy"],
            "model": model, "thinking": mode, "method": method, "sample": rep,
            "route": route, "model_id": MODELS[model][route == "bedrock"] if route else None,
            "native_control_preview": controls(model, mode),
            "token_limit": cfg["max_tokens"][mode], "temperature": cfg["temperature"],
            "prompt": text, "prompt_sha256": digest(text),
        }


def plan(config, directory, position=None):
    cfg = load_config(config)
    items = read_rows(DATA / "cases.jsonl")
    if position:
        items = [c for c in items if c["position_id"] == position]
        if not items:
            raise ValueError("Unknown position")
    rows = list(manifest(cfg, items))
    directory.mkdir(parents=True, exist_ok=False)
    write_rows(directory / "requests.jsonl", rows)
    (directory / "protocol.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    print(f"{len(rows)} offline preview rows in {directory}. No API calls.")
    if cfg["samples"] is None or cfg["python_control"] is None:
        print("First comparison block only for pending factors. Final call count undecided.")


def repair_prompt(method, error):
    if method not in ("python", "webppl"):
        raise ValueError("Direct responses cannot be repaired as programs")
    if error not in {"syntax", "runtime", "timeout", "missing_output", "invalid_output"}:
        raise ValueError("Only execution or output failures permit feedback")
    return f"Your {method} program failed ({error}). Return only a corrected program for the same task."
