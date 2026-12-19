import contextlib
import io
import unittest
from unittest.mock import patch
from model import Model, OUT, r6


class StoneCostTests(unittest.TestCase):
    def setUp(self):
        self.p = r6.read(OUT / 'observed/G3A18.json')

    def test_no_effect_on_simulation(self):
        b = Model(self.p).watch_stones()
        a = Model(self.p)
        self.assertEqual(a.run(110), b.run(110))
        self.assertEqual(a.checks, b.checks)
        self.assertEqual(len(b.cost_watch.rows), sum(c['ok'] for c in b.checks))

    def test_legal_only(self):
        b = Model(self.p).watch_stones()
        b.run(140, pause=20.68)
        w = b.cost_watch
        w.first = w.best = w.latest = None
        b.dp = 2
        a = self.p['events'][w.index]
        q = tuple(a['pos'])
        with patch.object(b, 'visible', return_value=[dict(id=10, pos=q, air=False)]):
            w.sample(b)
        self.assertIsNone(w.best)
        with patch.object(b, 'visible', return_value=[]):
            with patch.object(b, 'stock', 0):
                w.sample(b)
            with patch.object(b, 'last_stone', b.t-3.9):
                w.sample(b)
            with patch.object(b, 'reserved', return_value={q}):
                w.sample(b)
            with patch.object(b, 'dp', -4):
                w.sample(b)
            self.assertIsNone(w.best)
            w.sample(b)
            self.assertEqual(w.best['extra'], 0)
            b.t = a['t']
            b.dp = 18
            b.device(a)
        self.assertEqual(w.warnings()[-1]['saving'], 10)
        with contextlib.redirect_stderr(io.StringIO()) as output:
            w.emit()
        self.assertIn('WARNING Stone', output.getvalue())

    def test_debt_is_not_savings(self):
        b = Model(self.p).watch_stones()
        b.run(110)
        self.assertTrue(all(x['extra']==0 for x in b.cost_watch.rows if x['dp']<=2))
        self.assertFalse(any(x['extra']==0 for x in b.cost_watch.warnings()))
