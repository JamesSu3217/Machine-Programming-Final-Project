"""Produce local manifests without network access."""
import json
import re
from itertools import product
from pathlib import Path

from .benchmark import ROOT, DATA, prompt, read_rows, write_rows, digest
from . import styles, v3

MODELS = {
    "Claude Sonnet 5.5": ("claude-sonnet-5-5", "us.anthropic.claude-sonnet-5-5"),
    "GPT-6.1 Terra": ("gpt-6.1-terra", "us.openai.gpt-6.1-terra"),
    "DeepSeek V4.1 Flash": ("deepseek-flash", None),
    "GLM-5.2": ("glm-5.2", None),
}


def controls(model, thinking):
    """Extra native request fields from Yibo's textbook benchmark."""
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


def style_config():
    return dict(load_config(), dataset=styles.DATASET, prompt_variant="styles-original-v1",
                table_schema="turn-river-v1")


def data_directory(cfg):
    return styles.DIRECTORY if cfg.get("dataset") == styles.DATASET else DATA


def manifest(cfg, items):
    methods = cfg["methods"] + (["python"] if cfg["python_control"] else [])
    for c, model, mode, method, rep in product(items, MODELS, cfg["thinking"], methods,
                                               range(1, (cfg["samples"] or 1) + 1)):
        route = cfg["models"][model]
        extra = {}
        if (cfg.get("dataset") == styles.DATASET) != ("turn_action" in c):
            raise ValueError("Mismatched dataset and case")
        if cfg.get("protocol") == "poker-v3" and method != "python":
            system, text = v3.prompt(c, method)
            extra = dict(system=system, task="texas-holdem", dataset=cfg["dataset"],
                         protocol=cfg["protocol"], prompt_variant=cfg["prompt_variant"],
                         split="pilot" if c["position_id"] in ("P01", "S00") else "evaluation",
                         range_size=len(c["hands"]), timeout_s=cfg["timeout_s"][mode],
                         harness_sha256=digest(v3.harness("", c, "MARKER")) if method == "webppl" else None)
            if "turn_action" in c:
                extra.update(turn_action=c["turn_action"], table_schema=cfg["table_schema"])
        else:
            text = prompt(c, method)
        yield {
            **extra,
            "request_id": f"{c['id']}/{model}/{mode}/{method}/{rep}",
            "case_id": c["id"], "position_id": c["position_id"], "policy": c["policy"],
            "model": model, "thinking": mode, "method": method, "sample": rep,
            "route": route, "model_id": MODELS[model][route == "bedrock"] if route else None,
            "native_control_preview": controls(model, mode),
            "token_limit": cfg["max_tokens"][mode], "temperature": cfg["temperature"],
            "prompt": text, "prompt_sha256": digest(text),
        }


def plan(config, directory, position=None, *, supplement=False):
    cfg = style_config() if supplement else load_config(config)
    items = styles.verify() if cfg.get("dataset") == styles.DATASET else read_rows(DATA / "cases.jsonl")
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


def diagnostic(error, text):
    """Only expose recognized error forms. The program controls its own output."""
    if error == "timeout":
        return "Execution exceeded 60 seconds during exact enumeration."
    if error in {"missing_output", "invalid_output"}:
        if text == "Ambiguous or incomplete code fence":
            return "Submit one complete program without Markdown fences."
        return ("Print exactly one RESULT_JSON: line with a JSON object containing only "
                "win, tie and lose as numbers in [0,1] summing to one.")
    # Keep the error and optional line number, never a source excerpt or stack trace.
    patterns = [
        r'ReferenceError: [a-zA-Z_$][\w$]{0,63} is not defined',
        r'Error: Parameter "\w{1,40}" missing from \w{1,40} distribution\.',
        r'Error: Parameter "\w{1,40}" should be of type "[\w ,\[\]()\.]{1,80}"\.',
        r'Error: Line \d+: You tried to assign to a field of [\w$]+, but you can only assign to fields of globalStore',
        r'Error: Line \d+: Did you mean var [\w$]+ = \?',
        r"TypeError: Cannot read properties of (?:undefined|null) \(reading '[\w$]+'\)",
        r'TypeError: [\w$.]+ is not a function',
        r'(?:SyntaxError|Error): Line \d+: Unexpected (?:token .|identifier|end of input)',
    ]
    for pattern in patterns:
        match = re.search("^" + pattern, text, re.MULTILINE | re.ASCII)
        if match:
            location = re.search(r'\bat task\.wppl:(\d{1,6})\b', text)
            prefix = f"Line {location[1]}. " if location else ""
            return prefix + match[0][:200]
    if re.search(r"(?m)^ForStatement \{", text):
        return "Unsupported ForStatement in WebPPL."
    if error == "syntax":
        return "WebPPL could not parse the program."
    return "WebPPL execution failed without a recognized diagnostic."


def repair_prompt(method, error, text=""):
    if method not in ("python", "webppl"):
        raise ValueError("Direct responses cannot be repaired as programs")
    if error not in {"syntax", "runtime", "timeout", "missing_output", "invalid_output"}:
        raise ValueError("Only execution or output failures permit feedback")
    if method == "python":
        return f"Your {method} program failed ({error}). Return only a corrected program for the same task."
    return (f"Your program failed in WebPPL 0.9.15 ({error}).\n"
            f"Diagnostic: {diagnostic(error, text)}\n"
            "Keep all original requirements. Return only the complete corrected WebPPL program.")
