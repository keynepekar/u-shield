# U-SHIELD

Uncertainty-aware IoT DDoS detection using Subjective Logic. This research prototype asks whether a detector can use evidence support to decide when to abstain on traffic from attack subtypes withheld from training.

## Results and presentation

In the exploratory 68-file UDP run at seed 42, 136,000 rows were sampled across partitions. In the held-out test, the random forest flagged 41,997 of 42,000 held-out attacks. With support rejection, 13 alerts were issued and 604 of 1,999 benign records received no verdict. Labels come from dataset folders. Capture-session independence remains unverified. [Result table and presentation](Pr%C3%A9sentation/Soutenance/README.md) · [Data provenance](docs/experiments/capture-provenance/PROVENANCE.md)

The paired study covers ICMP, SYN and UDP across three seeds. The offline replay shows three selected records from the 16-file ICMP pilot, plus the aggregate from the separate UDP run. [Paired study](docs/PAIRED_SUBTYPE_RESULTS.md) · [Offline kit](Pr%C3%A9sentation/Soutenance/README.md)

## Quick start

Run from a Git clone of this repository. The evaluator uses the commit in the run manifest to identify the source revision.

### Linux and macOS

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -e '.[smoke]'
.venv/bin/python examples/synthetic_pipeline.py --output artifacts/synthetic-smoke
.venv/bin/python -m ushield.evaluation artifacts/synthetic-smoke
.venv/bin/python -m ushield.replay artifacts/synthetic-smoke --evaluation ood --limit 5
.venv/bin/python -m unittest discover -s tests -v
```

### Windows

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[smoke]"
.\.venv\Scripts\python.exe examples/synthetic_pipeline.py --output artifacts/synthetic-smoke
.\.venv\Scripts\python.exe -m ushield.evaluation artifacts/synthetic-smoke
.\.venv\Scripts\python.exe -m ushield.replay artifacts/synthetic-smoke --evaluation ood --limit 5
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Use a fresh output path. The smoke test fits logistic regression and random forest on a synthetic fixture and writes verifiable run artifacts.

For CICIoT2023 on Windows, use the [locked CPU setup and prototype commands](docs/PROTOTYPE_SUPPORT.md#passation-au-pc-avec-ciciot2023). Start with the 16-file ICMP run at seed 42 before extending to the 68-file comparisons. The [CPU run criteria](docs/CPU_RUN_DECISION.md) specify the per-run budgets and the paired checks. [Local run tracker](https://github.com/keynepekar/u-shield/issues/23)

## Project navigation

| Goal | Start here |
| --- | --- |
| Resume the project | [Handoff and remaining work](docs/HANDOFF.md), [research roadmap](docs/ROADMAP.md) |
| Understand the evaluation | [Research protocol](docs/RESEARCH_PROTOCOL.md) and [artifact contract](docs/ARTIFACT_CONTRACT.md) |
| Prepare data | [Acquisition and provenance](data/README.md) and [data pipeline](docs/DATA_PIPELINE.md) |
| Reproduce a public pilot | [16-file pilot](docs/PUBLIC_PILOT.md), [68-file pilot](docs/EXPANDED_PILOT.md) |
| Compare rejection policies | [Evaluator](docs/EVALUATION.md), [matched coverage](docs/MATCHED_COVERAGE.md) |
| Compare classifier, support and review methods | [CPU classifiers](docs/CPU_CLASSIFIERS.md), [support variants](docs/SUPPORT_EXPERIMENTS.md), [advisory review](docs/ADVISORY_REVIEW.md), [research ideas](docs/RESEARCH_IDEAS.md) |
| Present or replay the results | [Defense kit](Pr%C3%A9sentation/Soutenance/README.md) and [replay generator](Pr%C3%A9sentation/Demo/README.md) |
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
calibration uses a quantile of the distance to the kth training neighbor and fails
if that quantile is zero. The component defaults to the median and the shared evaluator uses 0.9. Multiply its support by a declared
maximum evidence quantity and pass it with the classifier score to
`opinion_from_probability`. The shared policy comparison is documented in the [evaluation notes](docs/EVALUATION.md).


## Synthetic pipeline smoke test

The default fixture writes 380 prediction rows for two models, five rejection
policies and both evaluations. The attack and rejection thresholds are frozen on
synthetic validation data before test scoring. The evaluator joins predictions to
the linked split manifest and checks the recorded metrics. For earlier linked
76-row smoke runs, use `python -m ushield.evaluation <run> --legacy-smoke` to
check their original aggregate metrics.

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
detection. See the [exploratory CICIoT2023 pilot review](docs/PILOT_REVIEW.md) for public-data measurements and their limits.

## Offline replay

Read the artifacts from a completed run and display recorded decisions, scores
and opinions. The CLI labels synthetic data and checks the recorded provenance.
The order shown is the order in the predictions file.
Linked runs verify the split digest, partition IDs and truth/subtype metadata
before displaying any row, even with a filter or limit. Replay identifies
unlinked legacy runs and displays their recorded predictions.

```powershell
.\.venv\Scripts\python.exe -m ushield.replay artifacts/synthetic-smoke --evaluation ood --limit 5
.\.venv\Scripts\python.exe -m ushield.replay artifacts/synthetic-smoke --decision ABSTAIN --limit 3
```
