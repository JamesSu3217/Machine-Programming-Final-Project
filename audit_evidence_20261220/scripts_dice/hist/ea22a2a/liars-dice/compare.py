"""Compare two matched live-model runs; reject dry-run and reference records."""
import argparse
import json
from pathlib import Path


def load_run(path, method):
    path = Path(path)
    if path.is_dir():
        path = path / 'results.jsonl'
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if not rows:
        raise ValueError('Cannot compare an empty run')
    result = {}
    for row in rows:
        if row.get('mode') != 'bedrock' or row.get('method') != method:
            raise ValueError(f'Expected live Bedrock {method} records, not dry-run/reference results')
        case_id = row['case']['id']
        if case_id in result:
            raise ValueError(f'Duplicate case ID: {case_id}')
        result[case_id] = row
    return result


def compare_runs(direct_path, webppl_path):
    direct = load_run(direct_path, 'direct')
    webppl = load_run(webppl_path, 'webppl')
    if direct.keys() != webppl.keys():
        raise ValueError('Runs must contain the same case IDs')
    pairs = []
    settings = None
    for case_id, a in direct.items():
        b = webppl[case_id]
        if a['case'] != b['case'] or a['oracle'] != b['oracle']:
            raise ValueError(f'Case or oracle differs: {case_id}')
        for row in (a, b):
            current = (row.get('model_id'), row.get('region'), row.get('generation_settings'))
            if not all(current):
                raise ValueError('Missing model, region or generation settings')
            if settings is None:
                settings = current
            elif current != settings:
                raise ValueError('Model, region and generation settings must match across all records')
        pairs.append((a, b))
    groups = {}
    conditions = ['nonadversarial', 'adversarial']
    if any(r['case']['condition'] == 'private_hand' for r in direct.values()):
        conditions.append('private_hand')
    for condition in conditions + ['overall']:
        selected = [(a, b) for a, b in pairs
                    if condition == 'overall' or a['case']['condition'] == condition]
        both_scored = [(a, b) for a, b in selected if 'scores' in a and 'scores' in b]
        group = {'tasks': len(selected), 'both_scored': len(both_scored)}
        for index, method in enumerate(('direct', 'webppl')):
            rows = [pair[index] for pair in selected]
            scored = [r for r in rows if 'scores' in r]
            passes = sum(r['scores']['numeric_pass'] for r in scored)
            group[method] = {
                'scored': len(scored), 'passes': passes,
                'numeric_accuracy': passes / len(rows) if rows else None,
                'decision_accuracy': (sum(r['scores']['decision_correct'] for r in scored)
                                      / len(rows)) if rows else None,
                'failed_or_invalid': len(rows) - len(scored),
            }
        group['mean_tvd_difference_webppl_minus_direct_on_both_scored'] = (
            sum(b['scores']['bernoulli_tvd'] - a['scores']['bernoulli_tvd']
                for a, b in both_scored) / len(both_scored) if both_scored else None)
        groups[condition] = group
    return {
        'model_id': settings[0], 'region': settings[1], 'generation_settings': settings[2],
        'all_requests_returned_responses': all('generation' in row for pair in pairs for row in pair),
        'infrastructure_errors': sum(row['status'] == 'generation_error'
                                     for pair in pairs for row in pair),
        'groups': groups,
        'note': 'Accuracy includes all tasks. TVD difference uses only pairs with two valid answers. '
                'Generation/API failures are infrastructure failures; if present, '
                'the run is incomplete and overall accuracy is not a clean measure of model quality. '
                'One sample per task; this comparison does not establish statistical significance.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('direct_run', type=Path)
    parser.add_argument('webppl_run', type=Path)
    args = parser.parse_args()
    try:
        result = compare_runs(args.direct_run, args.webppl_run)
    except (ValueError, KeyError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
