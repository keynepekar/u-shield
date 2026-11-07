"""Reproducible synthetic pipeline smoke test. No network traffic is used."""

import argparse
import csv
import json
import platform
import random
import subprocess
from pathlib import Path

import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ushield.opinion import opinion_from_probability
from ushield.support import NeighborSupport


def generate(seed):
    rng = random.Random(seed)
    partitions = {}
    # Synthetic distributions serve only to exercise the pipeline.
    for split, count in (("train", 100), ("calibration", 35),
                         ("validation", 35), ("id_test", 35)):
        rows = []
        for label, mean in ((0, 0.0), (1, 1.0)):
            for index in range(count):
                features = [rng.gauss(mean, 1.0) for _ in range(3)]
                rows.append({"id": f"{split}-{label}-{index}", "x": features,
                             "y": label, "subtype": "known" if label else "benign"})
        partitions[split] = rows
    partitions["ood_attack"] = [
        {"id": f"ood-{index}", "x": [rng.gauss(mean, 1.0) for mean in (1.2, -0.5, 0.7)],
         "y": 1, "subtype": "held_out"}
        for index in range(70)
    ]
    return partitions


def evaluate(rows, decisions):
    accepted = [(row, decision) for row, decision in zip(rows, decisions)
                if decision != "ABSTAIN"]
    benign = [i for i, row in enumerate(rows) if row["y"] == 0]
    attacks = [i for i, row in enumerate(rows) if row["y"] == 1]
    return {
        "records": len(rows),
        "coverage": len(accepted) / len(rows),
        "selective_risk": (sum(row["y"] != (decision == "ATTACK")
                               for row, decision in accepted) / len(accepted)
                           if accepted else None),
        "benign_fpr": sum(decisions[i] == "ATTACK" for i in benign) / len(benign),
        "attack_recall": sum(decisions[i] == "ATTACK" for i in attacks) / len(attacks),
        "attack_abstention": sum(decisions[i] == "ABSTAIN" for i in attacks) / len(attacks),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True,
                        help="new output directory, which must not already exist")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("output already exists; choose a new directory")

    splits = generate(args.seed)
    train = splits["train"]
    calibration = splits["calibration"]
    validation = splits["validation"]
    support = NeighborSupport(neighbors=5).fit([r["x"] for r in train])
    support.calibrate_scale([r["x"] for r in validation])
    # A laboratory mapping and validation coverage target, fixed before test.
    evidence_max = 10.0
    validation_u = sorted(
        opinion_from_probability(0.5, evidence_max * score).uncertainty
        for score in support.score([r["x"] for r in validation])
    )
    uncertainty_threshold = validation_u[int(0.90 * (len(validation_u) - 1))]
    benign_test = [row for row in splits["id_test"] if row["y"] == 0]
    evaluations = {"id": splits["id_test"], "ood": benign_test + splits["ood_attack"]}

    models = {
        "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression()),
        "random_forest": RandomForestClassifier(n_estimators=50, random_state=args.seed, n_jobs=1),
    }
    predictions = []
    metrics = {}
    for name, model in models.items():
        model.fit([r["x"] for r in train], [r["y"] for r in train])
        calibrated = CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid")
        calibrated.fit([r["x"] for r in calibration], [r["y"] for r in calibration])
        metrics[name] = {}
        for split, rows in evaluations.items():
            probabilities = calibrated.predict_proba([r["x"] for r in rows])[:, 1]
            supports = support.score([r["x"] for r in rows])
            no_rejection, selective = [], []
            for row, probability, support_score in zip(rows, probabilities, supports):
                opinion = opinion_from_probability(float(probability), evidence_max * support_score)
                decision = "ATTACK" if probability >= 0.5 else "BENIGN"
                selected = "ABSTAIN" if opinion.uncertainty > uncertainty_threshold else decision
                no_rejection.append(decision)
                selective.append(selected)
                predictions.append({
                    "model": name, "evaluation": split, "record_id": row["id"],
                    "truth": row["y"], "subtype": row["subtype"],
                    "probability": float(probability), "support": support_score,
                    "belief": opinion.belief, "disbelief": opinion.disbelief,
                    "uncertainty": opinion.uncertainty, "base_rate": opinion.base_rate,
                    "projected_probability": opinion.projected_probability(),
                    "decision": selected,
                })
            metrics[name][split] = {
                "baseline": evaluate(rows, no_rejection),
                "support_abstention": evaluate(rows, selective),
            }

    def git(*arguments):
        try:
            return subprocess.check_output(["git", *arguments], text=True,
                                           stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.CalledProcessError):
            return None

    manifest = {
        "data_mode": "synthetic_smoke_test",
        "description": "Artificial Gaussian records generated locally; no detection claims.",
        "seed": args.seed, "python": platform.python_version(), "sklearn": sklearn.__version__,
        "git_commit": git("rev-parse", "HEAD"), "git_status_porcelain": git("status", "--porcelain"),
        "support_neighbors": 5, "support_distance_scale": support.distance_scale,
        "evidence_max": evidence_max, "prior_weight": 2.0, "base_rate": 0.5,
        "attack_threshold": 0.5, "validation_target_coverage": 0.9,
        "validation_uncertainty_threshold": uncertainty_threshold,
        "ood_benign_reference": "reuses benign records from id_test",
        "split_ids": {name: [row["id"] for row in rows] for name, rows in splits.items()},
    }
    args.output.mkdir(parents=True)
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    with (args.output / "predictions.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=predictions[0].keys())
        writer.writeheader()
        writer.writerows(predictions)
    print(f"SYNTHETIC SMOKE TEST: wrote {len(predictions)} computed predictions to {args.output}")


if __name__ == "__main__":
    main()
