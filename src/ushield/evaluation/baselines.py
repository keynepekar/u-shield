"""Calibrated CPU baselines. Requires the ``smoke`` extra (scikit-learn).

Preprocessing and classifiers are fitted on ``train`` only. The sigmoid
calibrator sees ``calibration`` only, through a frozen base estimator that is
never refitted. Thresholds are chosen later on ``validation``.
"""

from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

MODELS = ("logistic_regression", "random_forest")
HISTOGRAM_MODEL = "hist_gradient_boosting"


def baseline_settings(seed, *, calibration_cv=2):
    return {
        "logistic_regression": {"preprocessing": "StandardScaler fitted on train",
                                "random_state": seed},
        "random_forest": {"n_estimators": 50, "random_state": seed, "n_jobs": 1},
        HISTOGRAM_MODEL: {"learning_rate": 0.1, "max_iter": 100, "max_leaf_nodes": 15,
                          "min_samples_leaf": 5, "early_stopping": False, "random_state": seed},
        "calibrator": {"method": "sigmoid", "cv": calibration_cv,
                       "fit_partition": "calibration", "base_estimator": "frozen"},
    }


def _model(name, seed):
    if name == "logistic_regression":
        return make_pipeline(StandardScaler(), LogisticRegression(random_state=seed))
    if name == "random_forest":
        return RandomForestClassifier(n_estimators=50, random_state=seed, n_jobs=1)
    if name == HISTOGRAM_MODEL:
        return HistGradientBoostingClassifier(**baseline_settings(seed)[name])
    raise ValueError(f"unknown baseline {name!r}")


def fit_calibrated(name, train_x, train_y, calibration_x, calibration_y, *, seed,
                   calibration_cv=2):
    """Return a calibrated classifier whose ``predict_proba[:, 1]`` is P(attack)."""
    for labels, partition in ((train_y, "train"), (calibration_y, "calibration")):
        if set(labels) != {0, 1}:
            raise ValueError(f"{partition} requires both classes")
    model = _model(name, seed).fit(train_x, train_y)
    # cv folds only split the calibration rows; the frozen model is not refitted.
    calibrated = CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid",
                                        cv=calibration_cv)
    return calibrated.fit(calibration_x, calibration_y)


def attack_probabilities(model, rows):
    classes = list(model.classes_)
    if classes != [0, 1]:
        raise ValueError("calibrated model must have classes [0, 1]")
    return [float(p) for p in model.predict_proba(rows)[:, 1]]
