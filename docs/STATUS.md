# Project status

Audit on 7 November 2026. The supplied course directory and the U-SHIELD project folder had no Git metadata. The project folder contained a master brief, a six-slide proposal deck dated 26 October, and a reference document. The project folder contained no implementation, scripts, tests, dataset, or run artifacts. The original materials were left in place and a separate working tree was created.

## Available

- Project proposal, course requirements and an initial research protocol.
- Private GitHub repository, contribution rules, data acquisition notes, and a prioritized checkpoint plan.

## Pending

- The opinion/support component and synthetic pipeline from PRs #1 and #2 are on `main`. The shared data API described below is ready for integration; the synthetic example still uses its original private fixture. Public label/capture verification and measured results remain pending. The offline replay is in PR #4.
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
