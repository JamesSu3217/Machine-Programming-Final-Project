"""The published row order is shared by the booklet, keys and result tables."""
import json
from pathlib import Path

DATASET = Path(__file__).resolve().parents[1] / 'dataset'


def load_cases(bank=None):
    with (DATASET / 'cases.jsonl').open(encoding='utf-8') as f:
        cases = [json.loads(line) for line in f]
    return [c for c in cases if bank is None or c['bank'] == bank]
