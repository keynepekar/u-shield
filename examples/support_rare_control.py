"""Measure support rejection of a small, isolated known group in synthetic data."""

import argparse
import json
import statistics
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from ushield.evaluation.policies import fit_rejection_threshold
from ushield.prototypes import PrototypeSupport
from ushield.support import NeighborSupport


@threadpool_limits.wrap(limits=1)
def compare(seed, with_emeans):
    rng = np.random.default_rng(seed)
    centers = np.array([[-3, 0, 0, 0], [3, 0, 0, 0], [0, 8, 8, 8]])

    def generate(large, rare):
        return [rng.normal(center, 0.45, size=(n, 4))
                for center, n in zip(centers, (large, large, rare))]

    train = np.concatenate(generate(500, 9))
    validation = np.concatenate(generate(200, 4))
    *common, rare = generate(200, 12)
    methods = [NeighborSupport(neighbors=5),
               PrototypeSupport(method="minibatch-kmeans", prototypes=8, seed=seed)]
    if with_emeans:
        methods.extend(PrototypeSupport(method="e-means", prototypes=8, seed=seed,
                                         em_disable_revival=disable)
                       for disable in (False, True))

    results = []
    for support in methods:
        support.fit(train)
        frozen = fit_rejection_threshold(support.distances(validation), 0.9)
        result = {"support": getattr(support, "settings", {"method": "exact"}),
                  "threshold": frozen["threshold"],
                  "validation_coverage": frozen["actual_coverage"]}
        for name, rows in (("common", np.concatenate(common)), ("rare_known", rare)):
            scores = support.distances(rows)
            result[name] = {"records": len(scores), "median_distance": statistics.median(scores),
                            "abstentions": sum(score > frozen["threshold"] for score in scores)}
        results.append(result)
    return {"data_mode": "synthetic_smoke_test", "seed": seed, "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-emeans", action="store_true", help="include both revival settings")
    parser.add_argument("--output", type=Path, required=True, help="new JSON output path")
    args = parser.parse_args()
    try:
        report = [compare(seed, args.with_emeans) for seed in (42, 43, 44)]
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write("\n")
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
