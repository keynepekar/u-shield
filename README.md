# U-SHIELD

Uncertainty-aware IoT DDoS detection using Subjective Logic. This research prototype asks whether a detector can use evidence support to decide when to abstain on traffic from attack subtypes withheld from training.

**Status as of 17 November 2026.** The CPU smoke test and offline replay run on main. The CICIoT2023 pilot is exploratory and lives on the evaluation branch. Its file-disjoint splits do not establish independent captures. See the [pilot review and limitations](https://github.com/keynepekar/u-shield/blob/e96b22d/docs/PILOT_REVIEW.md).

## Quick start on Windows

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[smoke]"
.\.venv\Scripts\python.exe examples/synthetic_pipeline.py --output artifacts/synthetic-smoke
.\.venv\Scripts\python.exe -m ushield.replay artifacts/synthetic-smoke --evaluation ood --limit 5
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Use a fresh output path. The smoke test fits logistic regression and random forest on a synthetic fixture and writes verifiable run artifacts.

## Project navigation

| Goal | Start here |
| --- | --- |
| Pick a work package | [Roadmap and agent handoff](docs/ROADMAP.md) |
| Understand the evaluation | [Research protocol](docs/RESEARCH_PROTOCOL.md) and [artifact contract](docs/ARTIFACT_CONTRACT.md) |
| Prepare data | [Acquisition and provenance](data/README.md) and [data pipeline](docs/DATA_PIPELINE.md) |
| Open the checkpoint demo | [Offline demo](Pr%C3%A9sentation/Demo/README.md) |
| Contribute | [Agent and contributor instructions](AGENTS.md), [status and history](docs/STATUS.md), [ethics](docs/ETHICS_AND_ATTRIBUTION.md) and [references](docs/REFERENCES.md) |

Develop on a short-lived branch and open a pull request against `main`. Keep datasets, private materials, secrets, and generated model files outside Git. Each experimental PR should identify the data mode, report the commands it actually ran, and link its tests or run artifacts.

## Subjective Logic component

U-SHIELD provides a standalone binomial opinion
and a small nearest-neighbor support estimator. Evidence from model scores is
an explicit engineering hypothesis. Its uncertainty is not a measured error
probability. The exact neighbor search scans the full reference and is intended
for a bounded pilot, not a large-scale benchmark.

Fit `NeighborSupport` only on training features. Choose its distance scale on
known validation data with `calibrate_scale`, or fix it in advance. The
calibration uses the median distance to the kth training neighbor and fails
if that median is zero. Multiply its support by a declared
maximum evidence quantity and pass it with the classifier score to
`opinion_from_probability`. The shared policy comparison is documented on the [evaluation branch](https://github.com/keynepekar/u-shield/blob/e96b22d/docs/EVALUATION.md).


## Synthetic pipeline smoke test

This generates artificial records and runs two fitted and calibrated CPU models,
Subjective Logic and an abstention policy. It writes a run manifest, calculated
predictions, evaluation metrics and a checksummed split manifest from the shared
`ushield.data` fixture. It exports 76 model/evaluation rows with seed 42.
These artifacts exercise the pipeline and
are not CICIoT2023 research results.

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
