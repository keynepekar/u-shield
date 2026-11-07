# Project status

Audit on 7 November 2026. The supplied course directory and the U-SHIELD project folder had no Git metadata. The project folder contained a master brief, a six-slide proposal deck dated 26 October, and a reference document. The project folder contained no implementation, scripts, tests, dataset, or run artifacts. The original materials were left in place and a separate working tree was created.

## Available

- Project proposal, course requirements and an initial research protocol.
- Private GitHub repository, contribution rules, data acquisition notes, and a prioritized checkpoint plan.

## Pending

- The installable opinion/support component is in [PR #1](https://github.com/keynepekar/u-shield/pull/1). [PR #2](https://github.com/keynepekar/u-shield/pull/2) runs the synthetic pipeline with two calibrated classifiers and exports 350 predictions plus a manifest and metrics for the default seed. Its eight tests passed on Python 3.12 and 3.15 in CI. The synthetic example provides a starting point for integration. The shared loader, public split validation and replay remain pending.
- Local CSV audit completed for one candidate benign file and two candidate DDoS subtype files, plus two out-of-scope DoS files. The CSVs lack a label column. Folder-to-label mapping and independent capture groups require source verification. Exact repeats and invalid rows are documented in the [data inventory](../data/README.md). Public-dataset performance is **not yet measured**. Split and run manifests are pending.
- Checkpoint deck and rehearsal. The October deck covers the proposal. Monday requires a 10-minute presentation with a minimal runnable system.

## Decisions

| Decision | Reason and impact |
| --- | --- |
| Choose the exact CSV release and withheld subtype after schema and label-count audit | Determines whether the pilot has sufficient benign and attack records and whether a credible capture-based split exists |
| Freeze coverage target and false-alert budget before opening test results | Controls comparisons and separates a validation target from realized test performance |
| Confirm roster, GitHub accounts and code licensing | The proposal cover and master brief list different team sizes. Confirm presentation credits and private-repository access before sharing. Choose a project license before any external reuse |

## Local component check — 7 November 2026

On branch `feature/subjective-logic`, a Python 3.12 virtual environment was
created and `python -m pip install -e .` completed. The command
`python -m unittest discover -s tests -v` passed 7 tests. The component
implements an opinion and a small exact-neighbor support estimator. Dataset
integration, baselines and measured ID/OOD results remain pending. The median neighbor
distance can be fitted on known validation data as a declared scale rule.

Python 3.15.2 also passed the 7 local unit tests. GitHub-hosted CI could not start because GitHub reported an account billing or spending-limit issue. Local test commands remain available while this is resolved.
