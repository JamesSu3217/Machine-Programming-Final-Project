"""Check published Sonnet 5.5 metrics without depending on private archives."""
import csv
from pathlib import Path
import unittest
from statistics import mean

OUT = Path(__file__).resolve().parents[1] / 'results/sonnet55_72'


def load(name):
    with (OUT/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


class ProposalMetricsTests(unittest.TestCase):
    def test_scores_and_latency(self):
        rows = load('cases')
        self.assertEqual(len(rows), 288)
        self.assertEqual(len({(r['case'],r['setting'],r['method']) for r in rows}),288)
        self.assertEqual(sum(int(r['total']) for r in rows),995905)
        for r in rows:
            self.assertEqual(int(r['input'])+int(r['output']),int(r['total']))
            self.assertLessEqual(int(r['thinking']),int(r['output']))
            self.assertAlmostEqual(float(r['combined_s']),float(r['api_s'])+float(r['webppl_s'] or 0))
            if not r['prediction']:
                self.assertEqual((r['tvd'],r['regret'],r['decision_correct']),('','','0'))
                continue
            p,q=float(r['target']),float(r['prediction'])
            self.assertAlmostEqual(float(r['tvd']),abs(p-q))
            self.assertEqual(int(r['decision_correct']),(p>=0.5)==(q>=0.5))
            expected = 0 if (p>=0.5)==(q>=0.5) else 4*abs(p-0.5)
            self.assertAlmostEqual(float(r['regret']),expected)

    def test_denominators(self):
        rows=load('cases')
        for name,n in [('matched',70),('totals',72)]:
            groups=load(name)
            self.assertEqual(len(groups),4)
            for g in groups:
                values=[r for r in rows if (r['method'],r['setting'])==(g['method'],g['setting'])
                        and (n==72 or r['common']=='1')]
                self.assertEqual(len(values),n)
                self.assertEqual(int(g['valid']),sum(bool(r['prediction']) for r in values))
                for metric in ('regret','tvd'):
                    self.assertAlmostEqual(float(g['mean_'+metric]),
                                           mean(float(r[metric]) for r in values if r[metric]))
                self.assertAlmostEqual(float(g['decision_accuracy']),
                                       sum(int(r['decision_correct']) for r in values)/n)

    def test_semantic_evidence(self):
        checks=load('probes')
        self.assertEqual(len(checks),288)
        for r in load('cases'):
            if r['method']=='Direct':
                self.assertEqual((r['execution'],r['semantic_proxy']),('',''))
                continue
            probes=[x for x in checks if (x['case'],x['setting'])==(r['case'],r['setting'])]
            self.assertEqual({p['probe'] for p in probes},{'1','2'})
            ok=all(abs(float(x['prediction'])-float(x['reference']))<=1e-8 for x in probes)
            self.assertEqual(int(r['semantic_proxy']), ok and float(r['tvd'])<=1e-8)
            if r['correct']=='0':
                self.assertLessEqual(abs(float(r['diagnostic_only_value'])-float(r['target'])),1e-8)
