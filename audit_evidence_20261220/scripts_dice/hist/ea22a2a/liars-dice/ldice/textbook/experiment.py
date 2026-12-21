"""Paired Scheme B evaluation. Providers receive only settings and prompt messages."""
import json
import time
from datetime import datetime
from pathlib import Path

from ..oracle import exact
from ..prompts import scenario
from ..scoring import score
from . import grader, prompts, protocol as rules

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads(Path(__file__).with_name('models.json').read_text())
CASES = [json.loads(line) for line in (ROOT / 'data/v2/cases.jsonl').read_text().splitlines()]
MODES = ('direct', 'repair')
MAX_TRIES = 3


def prompt_for(case, mode, enhanced=False):
    description, question = scenario(case).strip().rsplit('\n', 1)
    if mode == 'direct':
        return rules.DIRECT_SYSTEM, rules.DIRECT_TEMPLATE.format(description=description, question=question)
    if mode != 'repair':
        raise ValueError(mode)
    claim = 'final' if case.get('difficulty') in ('T3', 'T4', 'joint', 'nested', 'sensor', 'dual') else 'fixed'
    prompt = prompts.formalize_prompt({
        'description': description,
        'return_spec': f'a Boolean, true exactly when the {claim} claim is true across both hands.'
    })
    if enhanced:
        prompt += '\n\n' + prompts.ENHANCED_GUIDELINES
    return prompts.SYSTEM, prompt


def evaluate(text, mode, target):
    if mode == 'direct':
        try:
            value = rules.extract_answer(text)
        except (ZeroDivisionError, OverflowError):
            value = None
        key = rules.grade_value(target, value if value is not None and 0 <= value <= 1 else None)
        return None, key, key
    code = grader.extract_code(text)
    dist = {k: v for k, v in [('true', target), ('false', 1-target)] if v > 0}
    grade = grader.grade_program(dist, code, tol=1e-3, timeout=60)
    if grade['status'] in rules.RUN_ERRORS:
        return code, grade, None
    value = grade.pop('probability')
    return code, grade, rules.grade_value(target, value)


def run_case(case, cfg, mode, sample, complete):
    """complete(cfg, system, messages) returns a textbook response or raises TimeoutError."""
    target = exact(case)['posterior']
    system, prompt = prompt_for(case, mode, cfg.get("enhanced", False))
    messages = [{'role': 'user', 'content': prompt}]
    attempts = []
    for _ in range(MAX_TRIES):
        start = time.monotonic()
        called = datetime.now().astimezone().isoformat(timespec='seconds')
        try:
            response = complete(cfg, system, messages.copy())
        except TimeoutError:
            response = dict(text=None, stop_reason='timeout')
            code, grade, key = None, dict(rules.TIMEOUT_KEY), None
        else:
            response = dict(response)
            response.setdefault('latency_s', round(time.monotonic()-start, 3))
            code, grade, key = evaluate(response['text'], mode, target)
        response.setdefault('called_at', called)
        response.setdefault('latency_s', round(time.monotonic()-start, 3))
        attempts.append(rules.attempt_record(messages[-1]['content'], response, code, grade, key))
        if grade['status'] not in rules.TRY_AGAIN:
            break
        if grade['status'] in rules.RUN_ERRORS:
            messages.extend([dict(role='assistant', content=response['text'] or '(empty reply)'),
                             dict(role='user', content=rules.FEEDBACK_TEMPLATE.format(
                                 error=rules.error_message(grade)))])
    final = key or (rules.TIMEOUT_KEY if grade['status'] == 'api_timeout'
                    else rules.grade_value(target, None))
    value = final['value']
    bank = 'liars_dice_v3' if 'signal' in case else 'liars_dice_v2'
    if case['difficulty'] in ('T3', 'T4'):
        bank = 'liars_dice_advanced'
    if case['difficulty'] == 'joint':
        bank = 'liars_dice_joint'
    if case.get('bank') in ('final24', 'extension48'):
        bank = 'liars_dice_' + case['bank']
    rec = dict(task_family='liars_dice', problem_set=bank, problem=case['id'],
               position_id=case['position_id'], category=case['condition'], level=case['difficulty'],
               model=cfg['name'], model_id=cfg['model'], thinking=cfg['thinking'], provider=cfg['provider'],
               profile=cfg.get('profile'), temperature=None, sample=sample, mode=mode,
               prompt=prompt, attempts=attempts, n_attempts=len(attempts), n_calls=len(attempts),
               grade=grade, first_attempt_correct=(attempts[0]['key'] or {}).get('status') == 'pass',
               final_correct=final['status'] == 'pass',
               game_metrics=score(value, target) if value is not None else None)
    if mode == 'repair':
        rec.update(key=final, max_retries=MAX_TRIES-1)
    else:
        rec.update({k: attempts[-1][k] for k in ('response','usage','latency_s','stop_reason','called_at')})
        rec['timeouts'] = [a for a in attempts if a['grade']['status'] == 'api_timeout']
    return rec
