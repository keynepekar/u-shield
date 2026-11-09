# U-SHIELD

Uncertainty-aware IoT DDoS detection using Subjective Logic. This research prototype asks whether a detector can use evidence support to decide when to abstain on traffic from attack subtypes withheld from training.

**Status on 9 November 2026:** synthetic smoke test, shared evaluator and an exploratory record-level CICIoT2023 pilot on a 16,000-row sample ([pilot notes](docs/PUBLIC_PILOT.md)). Capture-level benchmark performance: **not yet measured**.

- [Project status](docs/STATUS.md)
- [Integration plan and team work packages](docs/CHECKPOINT_PLAN.md)
- [Run artifact contract](docs/ARTIFACT_CONTRACT.md)
- [Research protocol](docs/RESEARCH_PROTOCOL.md)
- [Data acquisition and provenance](data/README.md)
- [Executable fixture, loader and split checks](docs/DATA_PIPELINE.md)
- [Baselines, rejection policies and metrics](docs/EVALUATION.md)
- [Exploratory CICIoT2023 pilot](docs/PUBLIC_PILOT.md) and its [review](docs/PILOT_REVIEW.md)
- [Ethics and attribution](docs/ETHICS_AND_ATTRIBUTION.md)
- [Agent and contributor instructions](AGENTS.md)
- [Sources consulted](docs/REFERENCES.md)

Develop on a short-lived branch and open a pull request against `main`. Keep datasets, private materials, secrets, and generated model files outside Git. Each experimental PR should identify the data mode, report the commands it actually ran, and link its tests or run artifacts.

## Subjective Logic component

U-SHIELD provides a standalone binomial opinion
and a small nearest-neighbor support estimator. Evidence from model scores is
an explicit engineering hypothesis. Its uncertainty is not a measured error
probability. The exact neighbor search scans the full reference and is intended
for a bounded pilot, not a large-scale benchmark.

With Python 3.10 or newer, create a local environment, install the project, and
run the tests:

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Fit `NeighborSupport` only on training features. Choose its distance scale on
known validation data with `calibrate_scale`, or fix it in advance. The
calibration uses a quantile of the distance to the kth training neighbor (the
median by default; the evaluation runs use 0.9) and fails if it is zero. Multiply its support by a declared
maximum evidence quantity and pass it with the classifier score to
`opinion_from_probability`. Comparisons and calibration remain to be evaluated.


## Synthetic pipeline smoke test

This generates artificial records and runs two fitted and calibrated CPU models
and five rejection policies that share each model's score and binary decision.
It writes a run manifest, calculated predictions, evaluation metrics and a
checksummed split manifest from the shared `ushield.data` fixture. It exports
380 model/policy/evaluation rows with seed 42. These artifacts exercise the
pipeline and are not CICIoT2023 research results.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[smoke]"
.\.venv\Scripts\python.exe examples/synthetic_pipeline.py --output artifacts/synthetic-smoke
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Choose a new output path for each run. The ID benign test records are reused
for the OOD evaluation. The attack threshold and every rejection threshold are
selected on synthetic validation data and frozen, with their digest, before
test rows are scored. Each threshold accepts the entire boundary tie and
records actual validation coverage. With 8 validation rows, the 90% target
needs all 8, so validation coverage is 1.0 for every policy. The tiny fixture uses two-fold scoring of a frozen classifier for
sigmoid calibration on the separate calibration partition. No base model is
refitted on that partition.

## Policy evaluation

`ushield.evaluation` provides the shared metrics, validation-frozen policies and
calibrated baselines (see the [evaluation notes](docs/EVALUATION.md)). Its CLI
recomputes every metric from `predictions.csv`, joining truth to
`split_manifest.json` by `record_id`, and fails if `metrics.json` differs.

```powershell
.\.venv\Scripts\python.exe -m ushield.evaluation artifacts/synthetic-smoke
.\.venv\Scripts\python.exe -m ushield.evaluation artifacts/synthetic-smoke --curves artifacts/synthetic-smoke-curves.csv
```

## Exploratory public pilot

With the 16 pilot CSVs prepared under `data/raw/`, one command samples 1,000
rows per file, checks folder labels against protocol features, builds an
exploratory record-level split with one DDoS flood held out and runs the same
policy evaluation. Results and limitations are in the
[pilot notes](docs/PUBLIC_PILOT.md); they are not benchmark results.

```powershell
.\.venv\Scripts\python.exe examples/public_pilot.py --held-out ICMP --output artifacts/pilot-icmp
.\.venv\Scripts\python.exe -m ushield.evaluation artifacts/pilot-icmp
```

## Offline replay

Read the artifacts from a completed run and display recorded decisions, scores
and opinions. The CLI labels synthetic data and checks the recorded provenance.
The order shown is the order in the predictions file.
New runs verify the split digest, partition IDs and truth/subtype metadata
before displaying any row, even with a filter or limit. Older smoke artifacts
remain readable and explicitly report that split membership was not checked.

```powershell
.\.venv\Scripts\python.exe -m ushield.replay artifacts/synthetic-smoke --evaluation ood --limit 5
.\.venv\Scripts\python.exe -m ushield.replay artifacts/synthetic-smoke --decision ABSTAIN --limit 3
.\.venv\Scripts\python.exe -m ushield.replay artifacts/synthetic-smoke --evaluation ood --decision ABSTAIN --limit 2
```
