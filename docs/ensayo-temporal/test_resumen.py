import unittest
from resumen import classify

def fixture():
    v=dict(full=120,common=100,paired=40,reference=10,history=38,recent=33,repeat=5,fallback=1)
    for k in 'ACEFG':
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
            list(classify('2025-05-31',dict(fixture(),E_fp=6)))
    def test_unmatched_reference(self):
        with self.assertRaises(AssertionError):
            list(classify('2025-05-31',dict(fixture(),E_fn=6)))

    def test_partial(self):
        v=dict(fixture(),paired=39,history=36)
        self.assertEqual(next(classify("2026-01-14",v))["grupo"],"parcial")
    def test_cannot_recover_without_repeat(self):
        v=dict(fixture(),repeat=0,E_tp=7,E_fn=3)
        with self.assertRaises(AssertionError):
            list(classify("2025-05-31",v))
    def test_temporal_steps(self):
        v=dict(fixture(),E_tp=5,E_fn=5,F_tp=7,F_fn=3,G_fp=4)
        a,c,e,f,g=list(classify("2026-08-30",v))
        self.assertLess(e["sensibilidad"],f["sensibilidad"])
        self.assertGreater(c["precision"],g["precision"])

if __name__=='__main__':
    unittest.main()
