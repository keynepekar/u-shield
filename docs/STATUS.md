# Project status

Audit on 7 November 2026. The supplied course directory and the U-SHIELD project folder had no Git metadata. The project folder contained a master brief, a six-slide proposal deck dated 26 October, and a reference document. The project folder contained no implementation, scripts, tests, dataset, or run artifacts. The original materials were left in place and a separate working tree was created.

## Initial project inventory

- Project proposal, course requirements and an initial research protocol.
- Private GitHub repository, contribution rules, data acquisition notes, and a prioritized checkpoint plan.

## Status on 17 November 2026

- Main runs the shared synthetic fixture, binomial opinions, nearest-neighbor support, and offline replay with split verification. The [checkpoint demo](../Pr%C3%A9sentation/Demo/README.md) uses recorded predictions.
- The shared evaluator and CICIoT2023 pilot are on the [evaluation branch](https://github.com/keynepekar/u-shield/tree/e96b22d). The pilot samples 16 CSV files. Labels are derived from folders and checked for consistency. File-disjoint experiments leave capture independence unresolved.
- The [roadmap](ROADMAP.md) covers integration, wider ZIP sampling, classifier and rejection comparisons, and an optional CPU prototype experiment.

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

Python 3.15.2 also passed the 7 local unit tests. GitHub-hosted CI passed on Python 3.12 and 3.15 after the initial billing issue was resolved.

## Data package check — 7 November 2026

Branch `data/audit-and-splits` adds `ushield.data`: a bounded CSV loader,
deterministic original fixture, capture/feature-component split builder and
leakage validator, plus local archive preparation and disk-backed numeric audit.
See [commands and the shared record contract](DATA_PIPELINE.md).

On Python 3.14.7, `python -m unittest discover -s tests -v` passed all 27 tests
in 11.297 seconds, including the existing synthetic model reproducibility
test. `python -m compileall -q src/ushield/data` and `git diff --check` passed.
The fixture command produced 73 included records and 2 reasoned exclusions
from 75 generated rows; all five partitions are nonempty, known partitions
contain both classes, and held-out feature twins cannot enter fitting data.
Outputs are `synthetic_smoke_test`; no public detection claim is made.

The trusted local archive digest was checked before extracting exactly 16
pilot members. Per-member CRC, size and SHA-256 were checked and every raw
CSV is ignored by Git. An independently observed source manifest is local;
comparison against the unavailable peer source manifest is pending. Candidate
folder labels and independent capture groups still require verification.
The current public inputs therefore cannot pass the verified-capture split
gate, and no public classifier, threshold or performance was fitted/measured.

The full 16-file audit completed: 4,297,179 rows, 39 features, 110 invalid
rows, 1,449,513 within-file repeats and 1,757,741 global repeats among valid
rows. There are 2,539,328 distinct valid vectors. Exactly 24 file pairs share
vectors, all within a candidate category. Full per-file hashes, invalid IDs
and collision counts are local; aggregate counts are in the
[data inventory](../data/README.md#expanded-local-pilot-audit--7-november-2026).

## Shared fixture and replay integration — 7 November 2026

PRs #4 and #5 were reviewed and merged. The combined 28-test suite passed
locally, and CI passed on the merged `main`. The integration now exports
the shared split manifest, its SHA-256, record metadata, fitted-stage settings,
the tie rule and actual validation coverage. The default run produces 76
model/evaluation predictions. The tiny calibration partition uses two-fold
scoring of an already frozen classifier; its preprocessing and classifier
remain fitted only on train.

Replay checks the complete predictions file before display, including the
split digest, membership, OOD isolation, truth/subtype agreement and finite
support. A filter/limit cannot hide a malformed later row. Legacy artifacts
remain supported with an explicit unlinked-split notice. The CI workflow now
also tests later PR head updates.

`python -m unittest discover -s tests -v` passed 33 tests on Python 3.14.7
in 11.953 seconds. The pipeline test compares split and prediction bytes
between two runs and exercises the linked offline replay. These remain
`synthetic_smoke_test` results. The example's original aggregate evaluator
is retained until the shared evaluation package is available; the complete
policy-comparison artifact contract is not yet implemented.
