import json
import unittest
from collections import Counter
from ldice import extension48, final24
from ldice.dataset import DATASET
from ldice.oracle import exact
from ldice.prompts import scenario, reference_model
from ldice.textbook.experiment import prompt_for, run_case


class ExtensionTests(unittest.TestCase):
    def test_bank(self):
        rows = extension48.candidates()
        self.assertEqual(rows, list(extension48.generate()))
        self.assertEqual(len({scenario(c) for c in final24.candidates()+rows}), 72)
        self.assertEqual(Counter(c['difficulty'] for c in rows),
                         dict(T2=12, nested=12, sensor=12, dual=12))
        keys = [json.loads(s) for s in (DATASET/'answers.jsonl').read_text().splitlines()][24:]
        self.assertEqual([x['id'] for x in keys], [c['id'] for c in rows])
        for c,k in zip(rows,keys):
            self.assertEqual(exact(c)['posterior_exact'], k['posterior_exact'])
            self.assertIn(scenario(c).splitlines()[-1],prompt_for(c,'direct')[1])
            self.assertIn('final claim' if 'histories' in c else 'fixed claim',
                          prompt_for(c,'repair')[1])

    def test_pair_and_metadata(self):
        rows = extension48.candidates()
        for a,b in zip(rows[12::2],rows[13::2]):
            self.assertEqual(a['position_id'],b['position_id'])
            self.assertGreaterEqual(abs(exact(a)['posterior']-exact(b)['posterior']),.065)
        for c in rows[::12]:
            cfg=dict(name='test',model='test',thinking='off',provider='offline')
            def answer(*args):
                return dict(text='FINAL ANSWER: '+str(exact(c)['posterior']))
            result = run_case(c,cfg,'direct',0,answer)
            self.assertEqual(result['problem_set'],'liars_dice_extension48')
            self.assertTrue(result['final_correct'])

    def test_adjacent_bounds(self):
        c=next(x for x in extension48.candidates() if x.get('signal')=='adjacent')
        self.assertIn('dice[3]',reference_model(c))
        self.assertNotIn('dice[4]',reference_model(c))

    def test_screen_and_balance(self):
        rows = extension48.candidates()
        screen = [c for c in rows if c['position_id'] in extension48.SCREEN]
        self.assertEqual(len(screen),12)
        self.assertEqual(sum(exact(c)['posterior'] >= .5 for c in screen),6)
        for tier in ['nested','sensor','dual']:
            for n in [4,5,6]:
                cells = [c for c in rows if c['difficulty']==tier and len(c['offers'])==n]
                self.assertEqual(len(cells),4)
                self.assertEqual(sum(exact(c)['posterior'] >= .5 for c in cells),2)
