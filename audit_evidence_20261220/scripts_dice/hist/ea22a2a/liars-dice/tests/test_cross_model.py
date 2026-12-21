import unittest
from scripts.cross_model import recover, metrics, get_rows, sensitivity

class TestUnifiedScoring(unittest.TestCase):
    def test_recovery(self):
        for text in ['{"probability":0.25}', 'a calculation\n{"probability":0.25}', '~~~{"probability":0.25}~~~']:
            self.assertEqual(recover(text), .25)
        for text in ['0.25', '{"probability":true}', '{"probability":2}',
                     '{"probability":0.2} {"probability":0.25}', '{"probability":0.2,"extra":0}']:
            self.assertIsNone(recover(text))

    def test_portable_scores(self):
        rows = list(get_rows())
        self.assertEqual(len({(r['model'],r['method'],r['id']) for r in rows}), 288)
        self.assertEqual(metrics(rows)['valid'], 285)
        for model, method, passes, decisions in [
                ('haiku','direct',0,24), ('haiku','webppl',46,47),
                ('sonnet','direct',16,48), ('sonnet','webppl',48,48),
                ('deepseek','direct',0,19), ('deepseek','webppl',31,43)]:
            group = [r for r in rows if (r['model'],r['method']) == (model,method)]
            stats = metrics(group)
            self.assertEqual(stats['n'],48)
            self.assertEqual(stats['passes']['1e-06'],passes)
            self.assertEqual(stats['decisions'],decisions)
            self.assertEqual(sensitivity(group)['available'],14 if (model,method)==('deepseek','webppl') else 16)
