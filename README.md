# U-SHIELD

Uncertainty-aware IoT DDoS detection using Subjective Logic. This research prototype asks whether a detector can use evidence support to decide when to abstain on traffic from attack subtypes withheld from training.

**Status on 7 November 2026:** repository bootstrap and protocol draft. Public-dataset performance: **not yet measured**.

- [Project status](docs/STATUS.md)
- [Integration plan and team work packages](docs/CHECKPOINT_PLAN.md)
- [Run artifact contract](docs/ARTIFACT_CONTRACT.md)
- [Research protocol](docs/RESEARCH_PROTOCOL.md)
- [Data acquisition and provenance](data/README.md)
- [Executable fixture, loader and split checks](docs/DATA_PIPELINE.md)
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
calibration uses the median distance to the kth training neighbor and fails
if that median is zero. Multiply its support by a declared
maximum evidence quantity and pass it with the classifier score to
`opinion_from_probability`. Comparisons and calibration remain to be evaluated.


## Synthetic pipeline smoke test

This generates artificial records and runs two fitted and calibrated CPU models,
Subjective Logic and an abstention policy. It writes a run manifest, calculated
predictions, evaluation metrics and a checksummed split manifest from the shared
`ushield.data` fixture. It exports 76 model/evaluation rows with seed 42.
These artifacts exercise the pipeline and
are not CICIoT2023 research results.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[smoke]"
.\.venv\Scripts\python.exe examples/synthetic_pipeline.py --output artifacts/synthetic-smoke
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Choose a new output path for each run. The ID benign test records are reused
for the OOD evaluation. Model probability uses a fixed 0.5 attack threshold,
and the SL support threshold is selected on synthetic validation data.
The threshold accepts the entire boundary tie and records actual validation
coverage. The tiny fixture uses two-fold scoring of a frozen classifier for
sigmoid calibration on the separate calibration partition. No base model is
refitted on that partition.

## Controlled oral experiment (synthetic only)

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[experiment]"
.\.venv\Scripts\python.exe examples/controlled_experiment.py --output artifacts/oral-controls
```

Runs ten predeclared seeds with paired no-rejection, margin, fixed-evidence
and support-SL controls. Exports predictions, frozen validation settings,
split manifests, metrics, PNG/SVG figures and a French oral report. The benign
control and three artificial shifts show both successes and failures.
These Gaussian vectors are pedagogical constructions, not CICIoT2023
measurements or actual network attacks. An abstention is never counted as
detection. See the [exploratory CICIoT2023 pilot review](https://github.com/keynepekar/u-shield/blob/e96b22d/docs/PILOT_REVIEW.md) for public-data measurements and their limits.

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
```
