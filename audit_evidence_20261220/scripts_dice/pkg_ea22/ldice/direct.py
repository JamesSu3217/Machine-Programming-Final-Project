"""Parse a direct probability answer without evaluating model-produced code."""
import json
import math
import re


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_answer(text):
    text = text.strip()
    if text.startswith('```'):
        match = re.fullmatch(r'```(?:json)?\s*\n(.*?)\n```', text, re.S)
        if not match:
            raise ValueError('Malformed JSON code fence')
        text = match.group(1)
    answer = json.loads(text, object_pairs_hook=_unique_object)
    if not isinstance(answer, dict) or set(answer) != {'probability'}:
        raise ValueError('Expected exactly one JSON object with key probability')
    probability = answer['probability']
    if (type(probability) not in (int, float) or not math.isfinite(probability)
            or not 0 <= probability <= 1):
        raise ValueError('Probability must be a finite number between 0 and 1')
    return float(probability)
