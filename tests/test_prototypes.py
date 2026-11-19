import importlib.util
import math
import unittest


@unittest.skipUnless(importlib.util.find_spec("sklearn"), "install the smoke extra")
class PrototypeSupportTests(unittest.TestCase):
    def compare_groups(self, method, **options):
        from threadpoolctl import threadpool_limits

        from ushield.prototypes import PrototypeSupport

        training = [[offset + i / 20, i % 2] for offset in (-5, 5) for i in range(20)]
        queries = [[-4.5, 0.5], [12.0, 0.5]]
        support = PrototypeSupport(method=method, prototypes=2, seed=42, **options)
        with threadpool_limits(limits=1):
            support.fit(training)
        distances = support.distances(queries)
        self.assertTrue(all(math.isfinite(distance) for distance in distances))
        self.assertLess(*distances)
        support.calibrate_scale(queries, quantile=0.9)
        self.assertGreater(*support.score(queries))
        with self.assertRaisesRegex(ValueError, "more prototypes"):
            support.fit(training[:1])
        return support

    def test_minibatch_support_scores_in_training_space(self):
        support = self.compare_groups("minibatch-kmeans")
        self.assertEqual(support.settings["parameters"]["n_clusters"], 2)

    @unittest.skipUnless(importlib.util.find_spec("faiss"), "install the e-means extra")
    def test_emeans_cpu_records_revival_setting(self):
        support = self.compare_groups("e-means", em_disable_revival=True)
        self.assertTrue(support.settings["faiss_version"])
        self.assertEqual(support.settings["recipe"]["unused_threshold"], 0.0)
        self.assertEqual(support.settings["revived_clusters"], 0)
