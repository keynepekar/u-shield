"""Reproducible synthetic pipeline smoke test. No network traffic is used."""

import argparse
import csv
import json
import hashlib
import math
import platform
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
from ushield.data import build_split, fixture, model_inputs


def generate(seed):
    records, schema = fixture(seed)
    splits, manifest = build_split(
        records, feature_schema=schema, held_out_subtype="ddos_beta", seed=seed,
        generator={"name": "ushield.data.fixture", "version": 1, "seed": seed},
    )
    partitions = {}
    manifest["record_metadata"] = {}
    for split, rows in splits.items():
        features, labels = model_inputs(rows)
        partitions[split] = [{"id": r.record_id, "x": x, "y": y, "subtype": r.subtype}
                             for r, x, y in zip(rows, features, labels)]
        for r in rows:
            manifest["record_metadata"][r.record_id] = {
                "label": r.label, "subtype": r.subtype,
                "group_id": r.group_id, "source": r.source,
            }
    return partitions, manifest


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

    splits, split_manifest = generate(args.seed)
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
    uncertainty_threshold = validation_u[math.ceil(0.90 * len(validation_u)) - 1]
    validation_coverage = sum(u <= uncertainty_threshold for u in validation_u) / len(validation_u)
    benign_test = [row for row in splits["id_test"] if row["y"] == 0]
    evaluations = {"id": splits["id_test"], "ood": benign_test + splits["ood_attack"]}

    models = {
        "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression(random_state=args.seed)),
        "random_forest": RandomForestClassifier(n_estimators=50, random_state=args.seed, n_jobs=1),
    }
    predictions = []
    metrics = {}
    for name, model in models.items():
        model.fit([r["x"] for r in train], [r["y"] for r in train])
        # FrozenEstimator never refits the classifier on calibration. Two folds
        # supply calibration scores with only four examples of each class here.
        calibrated = CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid", cv=2)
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
                                           cwd=Path(__file__).resolve().parents[1],
                                           stderr=subprocess.DEVNULL).strip()
        except (OSError, subprocess.CalledProcessError):
            return None

    split_bytes = (json.dumps(split_manifest, indent=2, allow_nan=False) + "\n").encode("utf-8")
    manifest = {
        "schema_version": 1,
        "data_mode": "synthetic_smoke_test",
        "description": "Shared artificial fixture with validated groups and OOD isolation; no detection claims.",
        "seed": args.seed, "python": platform.python_version(), "sklearn": sklearn.__version__,
        "git_commit": git("rev-parse", "HEAD"), "git_status_porcelain": git("status", "--porcelain"),
        "support_neighbors": 5, "support_distance_scale": support.distance_scale,
        "evidence_max": evidence_max, "prior_weight": 2.0, "base_rate": 0.5,
        "attack_threshold": 0.5, "validation_target_coverage": 0.9,
        "validation_uncertainty_threshold": uncertainty_threshold,
        "validation_actual_coverage": validation_coverage,
        "tie_rule": "accept entire boundary tie: uncertainty <= threshold",
        "feature_schema": split_manifest["feature_schema"],
        "split_manifest_sha256": hashlib.sha256(split_bytes).hexdigest(),
        "classifier_settings": {
            "logistic_regression": {"preprocessing": "StandardScaler fitted on train", "random_state": args.seed},
            "random_forest": {"n_estimators": 50, "random_state": args.seed, "n_jobs": 1},
        },
        "calibrator": {"method": "sigmoid", "cv": 2, "fit_partition": "calibration", "base_estimator": "frozen"},
        "fit_partition": "train", "support_reference_partition": "train",
        "support_scale_partition": "validation", "threshold_partition": "validation",
        "ood_benign_reference": "reuses benign records from id_test",
        "split_ids": {name: [row["id"] for row in rows] for name, rows in splits.items()},
    }
    args.output.mkdir(parents=True)
    (args.output / "split_manifest.json").write_bytes(split_bytes)
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    with (args.output / "predictions.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=predictions[0].keys())
        writer.writeheader()
        writer.writerows(predictions)
    print(f"SYNTHETIC SMOKE TEST: wrote {len(predictions)} computed predictions to {args.output}")


if __name__ == "__main__":
    main()
