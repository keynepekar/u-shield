import importlib.util
import unittest
from pathlib import Path

@unittest.skipUnless(importlib.util.find_spec('sklearn'), 'install smoke extra')
class ControlledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('controlled',Path(__file__).resolve().parents[1]/'examples/controlled_experiment.py')
        cls.module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)

    def test_metric_denominators_and_zero_coverage(self):
        m=self.module.metrics([0,0,1,1],[1,0,1,0],[True,False,True,True])
        self.assertEqual(m['coverage'],.75)
        self.assertAlmostEqual(m['risk'],2/3)
        self.assertEqual(m['recall'],.5)
        self.assertEqual(m['missed_rate'],.5)
        self.assertEqual(m['fpr'],.5)
        zero=self.module.metrics([0,1],[0,1],[False,False])
        self.assertIsNone(zero['risk'])
        self.assertEqual(zero['recall'],0)
        self.assertEqual(zero['attack_abstention'],1)
        self.assertIn('risk',zero['undefined_reasons'])

    def test_ties_and_fixed_evidence_control(self):
        threshold=self.module.threshold
        self.assertEqual(threshold([.1,.1,.2,.9],.5),.1)
        scores=[1/6]*20
        cutoff=threshold(scores)
        self.assertTrue(all(s<=cutoff for s in scores))
        with self.assertRaises(ValueError): threshold([float('nan')])

    def test_scenarios_share_all_known_partitions(self):
        a,ma=self.module.generate(42,'far')
        for scenario in self.module.SCENARIOS:
            b,mb=self.module.generate(42,scenario)
            for partition in ('train','calibration','validation','id_test'):
                self.assertEqual(a[partition],b[partition])
                self.assertTrue(all(r.subtype!='held' for r in b[partition]))
            self.assertEqual(len(b['ood_attack']),100)
            self.assertEqual(sum(len(rs) for rs in b.values()),500)
        self.assertEqual(a,self.module.generate(42,'far')[0])
