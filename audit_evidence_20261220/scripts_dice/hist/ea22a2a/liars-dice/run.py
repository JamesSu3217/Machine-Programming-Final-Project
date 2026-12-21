#!/usr/bin/env python3
"""Run matched direct-answer and WebPPL single-bid experiments."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import time

from ldice.bedrock import BedrockClient
from ldice.direct import parse_answer
from ldice.executor import execute, extract_source, resolve_webppl
from ldice.game import validate
from ldice.oracle import exact
from ldice.prompts import build_prompt, reference_program
from ldice.scoring import score
from ldice.requests import RequestPacer
from ldice.errors import safe_error

ROOT = Path(__file__).resolve().parent
GENERATION_SETTINGS = {'temperature': 0.5, 'max_tokens': 6400,
                       'thinking': 'not_explicitly_enabled', 'repair_attempts': 0}


def load_resume(path, cases, method, model_id, region):
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    prior = {}
    for row in rows:
        case_id = row['case']['id']
        if case_id in prior:
            raise ValueError('Duplicate case in resume records')
        prior[case_id] = row
    if set(prior) != {c['id'] for c in cases}:
        raise ValueError('Resume records must contain exactly the selected case IDs')
    for case in cases:
        row = prior[case['id']]
        if (row['case'] != case or row.get('mode') != 'bedrock'
                or row.get('method') != method or row.get('model_id') != model_id
                or row.get('region') != region
                or row.get('generation_settings') != GENERATION_SETTINGS
                or row.get('oracle') != exact(case)
                or row.get('prompt') != build_prompt(case, method)):
            raise ValueError(f'Resume settings, prompt or case differ: {case["id"]}')
    return prior


def retryable_record(row):
    return (row['status'] == 'generation_error'
            and row.get('error_type') == 'ThrottlingException')


def summarize(records, mode, method, model_id=None, region=None):
    groups = {}
    conditions = ['nonadversarial', 'adversarial']
    if any(r['case']['condition'] == 'private_hand' for r in records):
        conditions.append('private_hand')
    for condition in conditions:
        rows = [r for r in records if r['case']['condition'] == condition]
        scored = [r for r in rows if 'scores' in r]
        passes = sum(r['scores']['numeric_pass'] for r in scored)
        groups[condition] = {
            'tasks': len(rows),
            'executed': sum(r['execution_success'] is True for r in rows),
            'scored': len(scored),
            'passes': passes,
            'numeric_accuracy': passes / len(rows) if rows and mode != 'dry-run' else None,
            'decision_accuracy': (sum(r['scores']['decision_correct'] for r in scored)
                                  / len(rows)) if rows and mode != 'dry-run' else None,
            'mean_tvd': (sum(r['scores']['bernoulli_tvd'] for r in scored)
                         / len(scored)) if scored else None,
            'mean_regret': (sum(r['scores']['regret'] for r in scored)
                            / len(scored)) if scored else None,
            'errors': {status: sum(r['status'] == status for r in rows)
                       for status in ('generation_error', 'parsing_error', 'execution_error')},
        }
    return {
        'schema_version': 2, 'mode': mode, 'method': method, 'model_id': model_id,
        'region': region, 'generation_settings': GENERATION_SETTINGS,
        'case_ids': [r['case']['id'] for r in records], 'tasks': len(records),
        'groups': groups,
        'note': ('Dry-run prepares prompts; no model calls, execution or accuracy scores.'
                 if mode == 'dry-run' else
                 'Reference validates hand-written programs; Bedrock evaluates model responses. '
                 'Accuracy includes failed tasks; mean TVD/regret include scored tasks only. '
                 'Direct answers have no program execution; use scored count for valid answers.'),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--mode', choices=['dry-run', 'reference', 'bedrock'], default='dry-run')
    ap.add_argument('--method', choices=['webppl', 'direct'], default='webppl')
    ap.add_argument('--model', default='claude-haiku')
    ap.add_argument('--region', default=None)
    ap.add_argument('--cases', type=Path, default=ROOT / 'data/cases.jsonl')
    ap.add_argument('--out', type=Path, default=None)
    ap.add_argument('--limit', type=int, default=None)
    ap.add_argument('--timeout', type=float, default=30)
    ap.add_argument('--api-timeout', type=float, default=120)
    ap.add_argument('--webppl', default=None)
    ap.add_argument('--request-interval', type=float, default=10,
                    help='Minimum seconds between model request starts (default: 10).')
    ap.add_argument('--throttle-retries', type=int, default=3)
    ap.add_argument('--resume-results', type=Path,
                    help='Keep previous results and retry only service-throttled requests.')
    args = ap.parse_args()
    if not math.isfinite(args.request_interval) or args.request_interval < 0:
        ap.error('--request-interval must be finite and nonnegative')
    if args.throttle_retries < 0:
        ap.error('--throttle-retries must be nonnegative')
    if args.resume_results and args.mode != 'bedrock':
        ap.error('--resume-results requires --mode bedrock')
    if args.mode == 'reference' and args.method == 'direct':
        ap.error('Reference mode runs hand-written WebPPL; use --method webppl')
    if args.limit is not None and args.limit < 1:
        ap.error('--limit must be positive')
    cases = [json.loads(line) for line in args.cases.read_text().splitlines() if line.strip()]
    if args.limit is not None:
        cases = cases[:args.limit]
    if not cases:
        ap.error('The selected case set is empty')
    for c in cases:
        validate(c)
    if args.method == 'webppl' and args.mode != 'dry-run':
        resolve_webppl(args.webppl)
    out = args.out or ROOT / 'runs' / (
        args.method + '_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ'))
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        ap.error('Output directory is not empty; choose a fresh --out to preserve previous results')
    client = (BedrockClient(args.model, args.region, args.api_timeout)
              if args.mode == 'bedrock' else None)
    prior = (load_resume(args.resume_results, cases, args.method, client.model_id, client.region)
             if args.resume_results else {})
    pacer = RequestPacer(args.request_interval, args.throttle_retries)
    records = []
    with (out / 'results.jsonl').open('x') as log:
        for c in cases:
            start = time.perf_counter()
            prompt = build_prompt(c, args.method)
            (out / (c['id'] + '.prompt.txt')).write_text(prompt)
            old = prior.get(c['id'])
            if old is not None and not retryable_record(old):
                row = dict(old, reused_from=str(args.resume_results.resolve()))
                if 'source' in row:
                    (out / (c['id'] + '.wppl')).write_text(row['source'])
                log.write(json.dumps(row, allow_nan=False) + '\n')
                log.flush()
                records.append(row)
                print(c['id'], row['status'], '(kept original response)', flush=True)
                continue
            row = {
                'schema_version': 2, 'case': c, 'mode': args.mode, 'method': args.method,
                'model_id': client.model_id if client else None,
                'region': client.region if client else None,
                'generation_settings': GENERATION_SETTINGS,
                'oracle': exact(c), 'prompt': prompt, 'execution_success': None,
                'answer_valid': None,
                'request_policy': {'interval_s': args.request_interval,
                                   'throttle_retries': args.throttle_retries},
            }
            if old is not None:
                row['previous_record'] = old
                row['resumed_from'] = str(args.resume_results.resolve())
            stage = 'generation'
            try:
                generated = None
                if client:
                    generated, attempts = pacer.generate(client, prompt)
                    row['request_attempts'] = attempts
                    row['generation'] = generated
                if args.method == 'direct':
                    if generated is None:
                        row['status'] = 'dry_run_only'
                    else:
                        stage = 'parsing'
                        row['answer_valid'] = False
                        probability = parse_answer(generated['text'])
                        row['answer_valid'] = True
                        row['prediction'] = probability
                        row['scores'] = score(probability, row['oracle']['posterior'])
                        row['status'] = 'pass' if row['scores']['numeric_pass'] else 'numeric_mismatch'
                else:
                    stage = 'execution'
                    source = (extract_source(generated['text']) if generated
                              else reference_program(c))
                    row['source'] = source
                    (out / (c['id'] + '.wppl')).write_text(source)
                    if args.mode == 'dry-run':
                        row['status'] = 'dry_run_only'
                    else:
                        row['execution_success'] = False
                        tick = time.perf_counter()
                        row['execution'] = execute(source, args.timeout, args.webppl)
                        row['execution_latency_s'] = time.perf_counter() - tick
                        row['execution_success'] = True
                        row['answer_valid'] = True
                        probability = row['execution']['probability']
                        row['prediction'] = probability
                        row['scores'] = score(probability, row['oracle']['posterior'])
                        row['status'] = 'pass' if row['scores']['numeric_pass'] else 'numeric_mismatch'
            except Exception as exc:
                if hasattr(exc, 'request_attempts'):
                    row['request_attempts'] = exc.request_attempts
                if args.method == 'webppl' and stage == 'execution':
                    row['execution_success'] = False
                row.update(status=stage + '_error', error=safe_error(exc), error_type=type(exc).__name__)
            row['total_latency_s'] = time.perf_counter() - start
            log.write(json.dumps(row, allow_nan=False) + '\n')
            log.flush()
            records.append(row)
            print(c['id'], row['status'], flush=True)
    summary = summarize(records, args.mode, args.method,
                        client.model_id if client else None, client.region if client else None)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))
    print('Output:', out.resolve())
    return int(any(r['status'] not in ('pass', 'dry_run_only') for r in records))


if __name__ == '__main__':
    raise SystemExit(main())
