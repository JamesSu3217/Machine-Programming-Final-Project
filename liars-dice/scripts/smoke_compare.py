"""Run one matched case or a full paired comparison with private token entry."""
import argparse
from datetime import datetime, timezone
import getpass
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--v2', action='store_true', help='Use the 48-case V2 dataset.')
    parser.add_argument('--model', default='claude-haiku')
    parser.add_argument('--full', action='store_true',
                        help='Run all cases per method (V1: 16, V2: 48), instead of one.')
    parser.add_argument('--resume', type=Path,
                        help='Previous full run directory; retry only throttled requests.')
    parser.add_argument('--prompt-token', action='store_true',
                        help='Read a Bedrock bearer token privately; never save it to a file.')
    parser.add_argument('--dry-run', action='store_true', help='Prepare prompts without API calls.')
    args = parser.parse_args()
    if args.resume and (not args.full or args.dry_run):
        parser.error('--resume requires --full and cannot be used with --dry-run')
    if args.resume:
        for method in ('direct', 'webppl'):
            if not (args.resume / method / 'results.jsonl').is_file():
                parser.error(f'Missing previous {method} records')
    env = os.environ.copy()
    if args.prompt_token and not args.dry_run:
        if not sys.stdin.isatty():
            parser.error('Token entry requires an interactive terminal')
        token = getpass.getpass('Bedrock token (hidden input): ').strip()
        if not token:
            parser.error('No token entered; no requests made')
        env['AWS_BEARER_TOKEN_BEDROCK'] = token
    prefix = 'full_resume_' if args.resume else ('full_' if args.full else 'smoke_')
    if args.v2:
        prefix = 'v2_' + prefix
    root = ROOT / 'runs' / (prefix + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ'))
    for method in ('direct', 'webppl'):
        output = root / method
        command = [sys.executable, str(ROOT / 'run.py'), '--mode',
                   'dry-run' if args.dry_run else 'bedrock', '--method', method,
                   '--model', args.model, '--out', str(output)]
        if args.v2:
            command += ['--cases', str(ROOT / 'data/v2/cases.jsonl')]
        if not args.full:
            command += ['--limit', '1']
        if args.resume:
            command += ['--resume-results', str((args.resume / method / 'results.jsonl').resolve())]
        result = subprocess.run(command, env=env)
        records_path = output / 'results.jsonl'
        if not records_path.exists():
            print('Run could not start. Check the environment/login; no comparison produced.')
            return result.returncode or 1
        rows = [json.loads(line) for line in records_path.read_text().splitlines() if line.strip()]
        if rows and all(row['status'] == 'generation_error' for row in rows):
            print('All model requests in this method failed. Stopped before the other method.')
            print('Logs:', output)
            return 1
        # A numeric mismatch or answer-format error remains an experimental
        # result; continue to collect the matched response from the other method.
        if result.returncode and not rows:
            return result.returncode
    if args.dry_run:
        print('Prompts prepared only; no model requests or accuracy claims.')
        print('Output:', root)
        return 0
    report = subprocess.run([sys.executable, str(ROOT / 'compare.py'),
                             str(root / 'direct'), str(root / 'webppl')],
                            capture_output=True, text=True, env=env)
    print(report.stdout, end='')
    if report.stderr:
        print(report.stderr, file=sys.stderr, end='')
    if report.returncode == 0:
        (root / 'comparison.json').write_text(report.stdout)
    print('Output:', root)
    return report.returncode


if __name__ == '__main__':
    raise SystemExit(main())
