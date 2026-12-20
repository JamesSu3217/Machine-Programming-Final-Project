"""Run advanced pilot or reserve cases with cached Claude responses and offline grading."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import time
from datetime import datetime

from . import anthropic_cli
from .. import extension48, final24, joint
from ..advanced import candidates
from ..bedrock import BedrockClient
from .experiment import CONFIG, MODES, ROOT, run_case, prompt_for

CFG = next(c for c in CONFIG['models'] if c['name'] == 'claude-think')
OUT = ROOT / 'runs/textbook/advanced-pilot/sonnet55-thinking'
TASKS = [(c, m) for c in candidates() if c['split'] == 'pilot' for m in MODES]


def save(path, data):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, indent=2, allow_nan=False))
    temp.replace(path)


def request(system, messages):
    if CFG['provider'] == 'anthropic':
        return dict(model=CFG['model'], system=system, messages=list(messages),
                    max_tokens=CFG['max_tokens'], **CFG['textbook_extra_body'])
    return dict(modelId=CFG['profile'], system=[dict(text=system)],
                messages=[dict(role=m['role'], content=[dict(text=m['content'])]) for m in messages],
                inferenceConfig=dict(maxTokens=CFG['max_tokens']),
                additionalModelRequestFields=CFG['textbook_extra_body'])


def cache_path(body):
    digest = sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    return OUT / 'cache' / (digest + '.json')


def fetch(client, item):
    name, body = item
    path = cache_path(body)
    if path.exists():
        return
    start = time.monotonic()
    called = datetime.now().astimezone().isoformat(timespec='seconds')
    if CFG['provider'] == 'anthropic':
        data = anthropic_cli.generate(body, CFG['timeout'])
    else:
        result = client.converse(**body)
        blocks = result['output']['message']['content']
        data = dict(text=''.join(b['text'] for b in blocks if 'text' in b),
                    usage=result['usage'], stop_reason=result['stopReason'],
                    reasoning_block=any('reasoningContent' in b for b in blocks))
    data.update(called_at=called, latency_s=round(time.monotonic()-start, 3))
    save(path, data)
    print(name, data['stop_reason'], data['usage'], 'reasoning block', data['reasoning_block'], flush=True)


class Pending(Exception):
    pass


def grade(queue="pending.json"):
    pending = {}
    for case, mode in TASKS:
        name = case['id'] + '_' + mode
        if (case['difficulty'] == 'joint' or case.get('bank') in ('final24', 'extension48')) and (OUT / (name + '.json')).exists():
            previous = json.loads((OUT / (name + '.json')).read_text())
            if previous['settings'] == CFG and previous['prompt'] == prompt_for(case, mode, CFG.get('enhanced', False))[1]:
                continue

        def cached(cfg, system, messages):
            body = request(system, messages)
            path = cache_path(body)
            if not path.exists():
                pending[name] = body
                raise Pending
            return json.loads(path.read_text())

        try:
            row = run_case(case, CFG, mode, 0, cached)
        except Pending:
            continue
        row['settings'] = CFG
        save(OUT / (name + '.json'), row)
        print(name, row['n_calls'], row.get('key', row['grade']), row['grade']['status'])
    save(OUT / queue, pending)
    print('Pending', list(pending))
    return pending


def main():
    global CFG, OUT, TASKS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--provider', choices=['anthropic', 'bedrock'], default='bedrock')
    parser.add_argument('--enhanced', action='store_true', help='Run only WebPPL with additional language guidelines')
    parser.add_argument('--split', choices=['pilot', 'reserve', 'all', 'joint', 'final24', 'extension48'], default='pilot')
    parser.add_argument('--screen12', action='store_true', help='Use five matched positions in extension48')
    parser.add_argument('--jobs', type=int, default=2, choices=range(1, 9))
    parser.add_argument('--queued', action='store_true', help='Fetch the last offline grading queue only')
    parser.add_argument('--sonnet', choices=['4.6', '5.5'], default='5.5')
    parser.add_argument('--thinking', choices=['on', 'off'], default='on')
    parser.add_argument('operation', choices=['check', 'first', 'fetch', 'grade', 'run'])
    args = parser.parse_args()
    if args.screen12 and args.split != 'extension48':
        parser.error('--screen12 requires --split extension48')
    queue = 'pending-screen12.json' if args.screen12 else 'pending.json'
    modes = ('repair',) if args.enhanced else MODES
    if args.split in ('joint', 'final24', 'extension48'):
        source = {'final24': final24, 'joint': joint, 'extension48': extension48}[args.split]
        TASKS = [(c, m) for m in modes for c in source.candidates()]
    else:
        TASKS = [(c, m) for c in candidates() if args.split in ('all', c['split']) for m in modes]
    if args.screen12:
        TASKS = [(c,m) for c,m in TASKS if c['position_id'] in extension48.SCREEN]
    setting = 'claude-think' if args.thinking == 'on' else 'claude'
    CFG = next(c for c in CONFIG['models'] if c['name'] == setting)
    if args.sonnet == '4.6':
        CFG = dict(CFG, name='sonnet46-think', model='claude-sonnet-4-6',
                   profile='us.anthropic.claude-sonnet-4-6')
        if args.thinking == 'off':
            CFG = dict(CFG, name='sonnet46', textbook_extra_body={'thinking': {'type': 'disabled'}})
    folder = 'sonnet' + args.sonnet.replace('.', '')
    folder += '-thinking' if args.thinking == 'on' else '-off'
    bank = args.split if args.split in ('joint', 'final24', 'extension48') else 'advanced-' + args.split
    OUT = ROOT / 'runs/textbook' / bank / folder
    if args.provider == 'anthropic':
        CFG = dict(CFG, provider='anthropic', profile='default')
        CFG.pop('region')
        OUT = OUT.with_name('anthropic-' + folder)
    if args.enhanced:
        CFG = dict(CFG, enhanced=True)
        OUT = OUT.with_name(OUT.name + '-enhanced')
    if args.operation == 'check':
        if args.provider != 'anthropic':
            parser.error('check requires --provider anthropic')
        body = request('You are a helpful assistant.', [dict(role='user', content='Test')])
        result = anthropic_cli.invoke(body, 30, count=True)
        print(CFG['model'], body['thinking'], 'input tokens:', result['input_tokens'])
        return
    (OUT / 'cache').mkdir(parents=True, exist_ok=True)
    if args.operation == 'grade':
        grade(queue)
        return
    client = None
    if args.provider == 'bedrock':
        client = BedrockClient(CFG['profile'], CFG['region'], CFG['timeout']).client
    if args.operation == 'first':
        c, mode = TASKS[0]
        system, prompt = prompt_for(c, mode, args.enhanced)
        fetch(client, (c['id'], request(system, [dict(role='user', content=prompt)])))
        return
    if args.queued:
        if args.operation != 'fetch':
            parser.error('--queued requires fetch')
        batch = json.loads((OUT / queue).read_text())
        expected = request('', [])
        for key in ('system', 'messages'):
            expected.pop(key)
        if any(any(body.get(k) != v for k, v in expected.items()) for body in batch.values()):
            parser.error('Queue does not match model settings')
    else:
        batch = grade(queue)
    while batch:
        items = iter(batch.items())
        if not args.queued:
            fetch(client, next(items))
        with ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(lambda item: fetch(client, item), items))
        if args.operation == 'fetch':
            break
        batch = grade(queue)


if __name__ == '__main__':
    from botocore.exceptions import ClientError
    try:
        main()
    except ClientError as error:
        raise SystemExit(error.response['Error']['Message']) from None
