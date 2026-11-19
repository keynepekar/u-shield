"""Compare exhaustive k-neighbor kernels on synthetic threshold and tie cases."""

import argparse
import json
import platform
from pathlib import Path
from time import process_time

import numpy as np
import scipy
import sklearn
from sklearn.neighbors import NearestNeighbors
from threadpoolctl import threadpool_limits

from ushield.compiled_support import blocked_cdist
from ushield.evaluation.policies import fit_rejection_threshold
from ushield.support import NeighborSupport

NEIGHBORS = 5


def fixture(seed):
    rng = np.random.default_rng(seed)
    centers = rng.normal(size=(4, 39))

    def clustered(size):
        groups = rng.choice(len(centers), size=size, p=(0.47, 0.30, 0.20, 0.03))
        shared = rng.normal(size=(size, 3)).repeat(13, axis=1)
        return centers[groups] + 0.5 * shared + rng.normal(0, 0.15, size=(size, 39))

    train = clustered(2700)
    anchors = train[:16].copy()
    train[-96:] = np.repeat(anchors, 6, axis=0)
    validation, test = clustered(1000), clustered(1200)
    validation[:120] = anchors[np.arange(120) % len(anchors)]
    test[:144] = anchors[np.arange(144) % len(anchors)]

    def near_anchors(size):
        points = anchors[np.arange(size) % len(anchors)]
        perturbations = rng.normal(0, 1e-10, size=points.shape)
        perturbations[::5] = 0
        return points + perturbations

    return train, {"mixed": (validation, test),
                   "near_zero": (near_anchors(100), near_anchors(120))}


@threadpool_limits.wrap(limits=1)
def compare(seed):
    train, cases = fixture(seed)
    support = NeighborSupport(neighbors=NEIGHBORS).fit(train)
    # Share the existing support representation to isolate only the distance kernel.
    reference = np.asarray(support._reference)
    compiled = NearestNeighbors(n_neighbors=NEIGHBORS, algorithm="brute",
                                metric="euclidean", n_jobs=1).fit(reference)
    cases_report = {}
    for case, (validation, test) in cases.items():
        projected = (np.concatenate((validation, test)) - support._means) / support._scales
        methods = {
            "python": lambda: np.asarray(support.distances(validation) + support.distances(test)),
            "sklearn_brute": lambda: compiled.kneighbors(projected)[0][:, -1],
            "blocked_cdist": lambda: blocked_cdist(reference, projected, neighbors=NEIGHBORS),
        }
        results = {}
        for name, score in methods.items():
            start = process_time()
            distances = score()
            cpu_seconds = process_time() - start
            if not np.isfinite(distances).all():
                raise ValueError(f"{name} returned non-finite distances")
            split = len(validation)
            frozen = fit_rejection_threshold(distances[:split], 0.9)
            cutoff = frozen["threshold"]
            if name == "python":
                baseline, baseline_cutoff = distances, cutoff
            disagreement = (distances <= cutoff) != (baseline <= baseline_cutoff)
            fixed_disagreement = (distances <= baseline_cutoff) != (baseline <= baseline_cutoff)
            results[name] = {
                "cpu_seconds": cpu_seconds,
                "validation_threshold": cutoff,
                "validation_coverage": frozen["actual_coverage"],
                "boundary_tie": frozen["boundary_tie"],
                "zero_validation_distances": int(np.count_nonzero(distances[:split] == 0)),
                "max_absolute_distance_error": float(np.max(np.abs(distances - baseline))),
                "validation_accept_disagreements": int(np.count_nonzero(disagreement[:split])),
                "test_accept_disagreements": int(np.count_nonzero(disagreement[split:])),
                "test_disagreements_with_python_cutoff": int(np.count_nonzero(fixed_disagreement[split:])),
            }
        cases_report[case] = {"validation_rows": len(validation), "test_rows": len(test),
                              "methods": results}
    return {"seed": seed, "train_rows": len(train), "features": train.shape[1], "cases": cases_report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; choose a new path")
    report = {"data_mode": "synthetic_smoke_test", "python": platform.python_version(),
              "sklearn": sklearn.__version__, "scipy": scipy.__version__,
              "native_thread_limit": 1, "neighbors": NEIGHBORS,
              "results": [compare(seed) for seed in (42, 43, 44)]}
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
