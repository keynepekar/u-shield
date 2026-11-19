import math
import unittest

from ushield.opinion import BinomialOpinion, opinion_from_probability
from ushield.support import NeighborSupport


class OpinionTests(unittest.TestCase):
    def test_vacuous_and_projection(self):
        op = BinomialOpinion.from_evidence(0, 0, base_rate=0.3)
        self.assertEqual((op.belief, op.disbelief, op.uncertainty), (0, 0, 1))
        self.assertEqual(op.projected_probability(), 0.3)
        op = BinomialOpinion.from_evidence(3, 1, prior_weight=2, base_rate=0.5)
        self.assertAlmostEqual(op.projected_probability(), 4 / 6)

    def test_evidence_changes_and_extreme_values(self):
        low = BinomialOpinion.from_evidence(1, 1)
        high = BinomialOpinion.from_evidence(10, 1)
        self.assertGreater(high.belief, low.belief)
        self.assertLess(high.uncertainty, low.uncertainty)
        extreme = BinomialOpinion.from_evidence(1e308, 1e308)
        self.assertAlmostEqual(extreme.belief + extreme.disbelief + extreme.uncertainty, 1)
        self.assertTrue(math.isfinite(extreme.projected_probability()))

    def test_invalid_inputs(self):
        for args in [(float("nan"), 0, 1), (-0.1, 0.1, 1), (0.2, 0.2, 0.2)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                BinomialOpinion(*args)
        for positive, negative, weight in [(-1, 0, 2), (0, 0, 0), (0, math.inf, 2)]:
            with self.subTest(positive=positive, negative=negative), self.assertRaises(ValueError):
                BinomialOpinion.from_evidence(positive, negative, prior_weight=weight)
        for p, n in [(-0.1, 1), (1.1, 1), (0.5, -1), (math.nan, 1)]:
            with self.subTest(p=p, n=n), self.assertRaises(ValueError):
                opinion_from_probability(p, n)

    def test_fixed_and_variable_evidence(self):
        first = opinion_from_probability(0.2, 10)
        second = opinion_from_probability(0.8, 10)
        self.assertAlmostEqual(first.uncertainty, second.uncertainty)
        uncertain = opinion_from_probability(0.8, 0)
        self.assertEqual(uncertain.uncertainty, 1)


class SupportTests(unittest.TestCase):
    def test_support_varies_and_never_fits_test_rows(self):
        support = NeighborSupport(neighbors=1).fit([[0], [1], [2]])
        near, far = support.score([[1], [100]])
        self.assertEqual(near, 1)
        self.assertLess(far, near)
        opinions = [opinion_from_probability(0.8, 10 * value) for value in (near, far)]
        self.assertGreater(opinions[1].uncertainty, opinions[0].uncertainty)
        self.assertEqual(support.score([[1]])[0], near)

    def test_validation_scale_and_unusable_scale(self):
        support = NeighborSupport(neighbors=1).fit([[0], [2]])
        self.assertEqual(support.calibrate_scale([[1], [1.5], [3]], quantile=0.9),
                         max(support.distances([[1], [1.5], [3]])))
        with self.assertRaises(ValueError):
            support.calibrate_scale([[1]], quantile=0)
        scale = support.calibrate_scale([[1], [1.5]])
        self.assertAlmostEqual(scale, 0.75)
        self.assertAlmostEqual(support.score([[1]])[0], math.exp(-1 / scale))
        self.assertEqual(support.calibrate_scale_from_distances(support.distances([[1], [1.5]])),
                         scale)
        with self.assertRaises(ValueError):
            support.calibrate_scale([[0], [2]])
        for distances in ([], [-1.0, 1.0], [float("inf")]):
            with self.subTest(distances=distances), self.assertRaises(ValueError):
                support.calibrate_scale_from_distances(distances)
        self.assertEqual(support.distance_scale, scale)

    def test_validation(self):
        with self.assertRaises(ValueError):
            NeighborSupport().score([[1]])
        for rows in ([], [[float("nan")]], [[1], [1, 2]]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                NeighborSupport(neighbors=1).fit(rows)
        with self.assertRaises(ValueError):
            NeighborSupport(neighbors=2).fit([[1]])
        with self.assertRaises(ValueError):
            NeighborSupport(neighbors=1).fit([[1]]).score([[1, 2]])


if __name__ == "__main__":
    unittest.main()
