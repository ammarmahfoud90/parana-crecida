import unittest
from resumen import classify

def fixture():
    v=dict(full=120,common=100,paired=40,reference=10,risk=3)
    for k in 'ABCD':
        v.update({k+'_tp':8,k+'_fp':2,k+'_fn':2})
    return v

class TestTrial(unittest.TestCase):
    def test_metrics(self):
        a,*_=classify('2026-06-07',fixture())
        self.assertEqual(a['grupo'],'principal')
        self.assertAlmostEqual(a['iou'],2/3)
        self.assertEqual(a['error_abs'],0)
        self.assertEqual(a['sensibilidad'],.8)
    def test_empty(self):
        a,*_=classify('2025-09-28',{k:0 for k in fixture()})
        self.assertIsNone(a['iou'])
        self.assertEqual(a['grupo'],'sin_par')
    def test_control(self):
        self.assertEqual(next(classify('2026-11-10',fixture()))['grupo'],'control')
    def test_bad_subset(self):
        with self.assertRaises(AssertionError):
            list(classify('2025-05-31',dict(fixture(),D_fp=6)))
    def test_unmatched_reference(self):
        with self.assertRaises(AssertionError):
            list(classify('2025-05-31',dict(fixture(),D_fn=6)))

if __name__=='__main__':
    unittest.main()
