# Project status

Audit on 7 November 2026. The supplied course directory and the U-SHIELD project folder had no Git metadata. The project folder contained a master brief, a six-slide proposal deck dated 26 October, and a reference document. The project folder contained no implementation, scripts, tests, dataset, or run artifacts. The original materials were left in place and a separate working tree was created.

## Offline defense replay

The standalone CICIoT2023 replay combines three selected opinions, a sample explorer, a paired benign/SYN/ICMP batch, and the separate held-out UDP result with one opinion from that same test. Both policies in the mixed view use identical records and frozen predictions. The browser switches among exported counts with zero network calls. [Defense kit](../Présentation/Soutenance/README.md)

## Reference matrix and CPU closeout

- The ICMP reference reproduced on 16 CSV files. The 68-file matrix re-ran with identical split, prediction and metric files. The aggregate comparison records class denominators and unavailable matched-coverage points.
- Exact and compiled support agree across nine paired ICMP, SYN and UDP cells. The closeout records 23 CPU and peak-memory profiles and the coverage, score and advisory review diagnostics. [Closeout report](experiments/cpu-closeout-2026-11-20/CLOSEOUT.md)

## PC validation batches on 20 November 2026

- All six ICMP/SYN abstention-review cells passed the source, split and frozen-decision checks. The counts distinguish matched slots from a common review cap and include the alerts already issued.
- The optional support rejection caps held on known validation for all three tested subtypes. Held-out performance varied substantially across ICMP, SYN and UDP.
- Exact versus compiled support was tested on ICMP and SYN at seed 42. Results, references, CPU timings and split audits are indexed in the [PC batch report](experiments/pc-batches-2026-11-20/PC_BATCH_RESULTS.md).

## Integrated results on 20 November 2026

- The paired study reports nine file-disjoint comparisons over ICMP, SYN and UDP at seeds 42–44. The two arms use the same evaluation rows and training class counts. The evaluator and replay verified both public UDP arms, including the shared test IDs and the exposure plan. [Paired results](PAIRED_SUBTYPE_RESULTS.md) · [Artifact contract](ARTIFACT_CONTRACT.md)
- Ten verified public runs support the advisory review report. The abstention-queue comparator also passed on two public UDP runs. At 100, 500 and 1,000 review slots in the 43,999-row OOD cohort, both random-forest queues contain one withheld correct alert per slot. These are retrospective counts before reviewer decisions. [Public review](REVIEW_CAPACITY_RESULTS.md) · [Abstention review](ADVISORY_REVIEW.md)
- The UDP benchmark reports identical verdicts and a 9.55× median test-scoring speedup for `cdist` on one split. The 68 CSV files have checked hashes, with candidate PCAP paths and capture origins still to verify. [CPU benchmark](experiments/cpu-support-68/CPU_SUPPORT_68.md) · [Capture provenance](experiments/capture-provenance/PROVENANCE.md)
- The presentation kit contains the result slides, a speaker guide and an offline replay with a comparison view and the UDP aggregate. [Offline kit](../Pr%C3%A9sentation/Soutenance/README.md)

- The combined Git checkout passed 90 unit tests on Windows Python 3.12.10. The six replay views passed keyboard and click checks offline, and PowerPoint 16.0 rendered both result slides.

## Integrated evaluation and CPU preflight on 19 November 2026

- [PR #14](https://github.com/keynepekar/u-shield/pull/14) brings together the evaluator, validation threshold selection, calibration diagnostics, deterministic CSV sampling, Windows CPU preflight, and the classifier, support and review experiments. Logistic regression, random forest and exact support remain the default. The histogram classifier and the `cdist`, MiniBatchKMeans and e-means support options are opt-in.
- `PYTHONPATH=src python -m unittest discover -s tests -v` ran 83 tests under Python 3.12.14 with scikit-learn 1.9.1 and Faiss CPU 1.16.0. Under Python 3.15.2 with scikit-learn 1.9.1, the same command ran 83 tests with the optional Faiss test skipped. The CI job for Windows uses the hashed Python 3.12 wheels and compares exact support, MiniBatchKMeans and e-means on the same fixture.
- `python -m ushield.evaluation <run>` checked the stored metrics for a previous policy-specific smoke run. The 76-row historical smoke run matched with `--legacy-smoke`. The demo rendered with `--render-only` and `--recalculate --render-only`. The evaluator now rejects incomplete model, policy or evaluation exports even when the stored metrics are absent.
- `examples/synthetic_pipeline.py --hist-gradient-boosting --profile` completed with all four support options. The evaluator matched the stored metrics for each run. The support comparison, matched coverage, score diagnostics and advisory review at 5%, 10% and 20% also completed from those artifacts.

## Paired subtype split preflight on 19 November 2026

- `python -m ushield.data paired-fixture --seed 42 --output artifacts/paired-42.json` exports a verified synthetic split plan for the training-exposure comparison. Seeds 42–44 ran successfully and a repeat at seed 42 produced identical JSON. The [paired protocol](PAIRED_SUBTYPE.md) records the split rules and the remaining fit and reporting work.
- `PYTHONPATH=src python -m unittest discover -s tests -v` passed 88 tests on Python 3.12.14 with the locked CPU environment. On Python 3.15.2, the same suite ran with one optional Faiss test skipped.
- `examples/synthetic_pipeline.py --output <run>` produced identical predictions, split manifest and metrics before and after the split validator refactor.

## Remaining checks

- Establish capture independence. The [data inventory](../data/README.md) records the local CSV audit, and the folder labels passed a protocol consistency check on 9 November. Performance across verified independent captures remains to be measured.

## Initial evaluation candidate on 19 November 2026

- [PR #14](https://github.com/keynepekar/u-shield/pull/14) reconciles main's demo, archive inventory and roadmap with the evaluation branch, including [matched coverage](MATCHED_COVERAGE.md) and the [68-file pilot](EXPANDED_PILOT.md).
- Linked 76-row smoke artifacts can be replayed and checked against their historical aggregate metrics with `python -m ushield.evaluation <run> --legacy-smoke`. Current 380-row artifacts use the shared evaluator.
- The combined tree passed 66 tests with `python -m unittest discover -s tests -v` on Python 3.12.14 and 3.15.2, both with scikit-learn 1.9.1. The demo rendered from its recorded CSVs and a fresh synthetic run. The ten-seed controlled synthetic experiment also completed.
- Reproducing the file-disjoint ICMP reference run requires the checked local ZIP or its prepared CSVs and source manifest. The historical public results remain exploratory.
- The [CSV sampling benchmark](DATA_PIPELINE.md#csv-sampling-cpu-benchmark) measured the integer-ranked heap on a 500,000-row synthetic file. Median CPU time fell from 3.17 s to 2.35 s and the sample digest matched.

## CPU experiments on 19 November 2026

- The optional [histogram boosting baseline](CPU_CLASSIFIERS.md) completed the 570-row synthetic run with a checked split and matching recomputation.
- The [prototype support experiment](PROTOTYPE_SUPPORT.md) ran the exact, MiniBatchKMeans and Faiss e-means paths on the same synthetic split. The paired report verified identical calibrated probabilities and binary verdicts. The three-seed rare-group control also ran with both revival settings.
- `python -m unittest discover -s tests -v` passed 70 tests on Python 3.12.14 with scikit-learn 1.9.1 and Faiss CPU 1.16.0. The core suite on Python 3.15.2 passed with the optional Faiss test skipped. The CICIoT2023 classifier and support comparisons remain pending local data access.
- The [rejection report](MATCHED_COVERAGE.md#rejection-costs-and-generalized-risk) adds generalized risk, its descriptive area and paired counts for withheld correct alerts. The existing synthetic run produced byte-identical reports on repeated invocation. The three support modes also produced verified reports from existing profiled artifacts.
- The [CPU decision criteria](CPU_RUN_DECISION.md) record the resource budgets and paired comparisons for the local handoff before the next CICIoT2023 runs.
- The [support performance check](SUPPORT_PERFORMANCE.md) removed repeated distance passes. The three support modes reproduced the previous synthetic predictions, split manifests and metrics byte for byte. `python -m unittest discover -s tests -v` passed 73 tests in the locked Python 3.12 CPU environment.
- The [support variants](SUPPORT_EXPERIMENTS.md) compare three numeric kernels, pooled regularized Mahalanobis support and rejection thresholds by predicted verdict. The optional `cdist` mode produces a full run artifact and paired report. All 77 tests passed in the locked Python 3.12 CPU environment. Public-data timing and verdict parity remain to be checked.
- The [advisory review experiment](ADVISORY_REVIEW.md) keeps all binary verdicts visible and measures workload for two queues. The artifact report reproduced byte for byte on previous synthetic runs. All 80 tests passed in the locked Python 3.12 CPU environment. Public-data review workload remains to be measured.
- The advisory report also [compares equal queue capacities](ADVISORY_REVIEW.md#comparer-%C3%A0-capacit%C3%A9-de-revue-%C3%A9gale) and records sensitivity to ties. On the three overlap fixtures, the forest's support rank reviewed 82 missed attacks at 82 slots, versus 47–48 for margin. The aggregate report reproduced byte for byte on existing artifacts. All 82 tests passed in the locked Python 3.12 CPU environment.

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

## Pilot review — 9 November 2026

The [review](PILOT_REVIEW.md) checked folder labels on all 4,297,069 valid rows
(all 16 files pass), showed that a whole-file split keeping identical vectors
together is infeasible, added an `exploratory_file_disjoint` strategy, and
re-checked 18 runs (3 floods × 2 split strategies × seeds 42–44) from raw bytes
with zero violations. Several seed-42 statements were not robust and were
corrected in the pilot notes. The support scale is now the validation 90th
percentile: it changed none of 1,287,320 decisions and made benign opinions
informative again. `python -m unittest discover -s tests -v` passed 60 tests.

## Exploratory public pilot — 9 November 2026

`examples/public_pilot.py` ran the first traceable public-data evaluation:
1,000 deterministic rows per pilot CSV, folder labels checked against ICMP,
SYN-flag and UDP indicators (all passed), an exploratory feature-hash split and
three scenarios holding out ICMP, SYN and UDP. Each scenario took about one
minute on CPU, reran byte-identically and matched the evaluator's
recomputation. Results and limitations are in [the pilot notes](PUBLIC_PILOT.md).

Labels remain folder-derived (the archive README does not document the
folders) and capture groups unverified, so these are exploratory pilot
measurements, not CICIoT2023 benchmark performance. This run was done by the
evaluation package and was subsequently checked in the [pilot review](PILOT_REVIEW.md).

The pilot exposed a numeric issue: with the validation-median scale
(0.02–0.07), support underflows and `u` rounds to 1.0 for hundreds of rows,
which broke the whole-tie rule. SL policies now rank on the log-odds of `u`.
`python -m unittest discover -s tests -v` passed 55 tests.

## Peer manifest check — 9 November 2026

On a second machine (Windows, Python 3.12.10), the peer copy of `CSV.zip`
matched the expected SHA-256. `python -m ushield.data prepare-pilot --archive
../CSV.zip --raw-root data/raw` verified and extracted 16 members; `git
check-ignore` matched all 17 files under `data/raw/`. The observed member
hashes, sizes and labels agree with the peer `pilot_sources.json`, and `python
-m ushield.data audit ... --output artifacts/pilot-audit` (3 min 31 s)
reproduced every peer count, including the 24 cross-file pairs. Labels and
capture groups are still unverified, so no public split or fit was attempted.

## Baselines and policy evaluation — 9 November 2026

Branch `eval/baselines-and-metrics` adds `ushield.evaluation`: selective
metrics with explicit undefined rates, validation-frozen attack and rejection
thresholds with whole-tie acceptance, calibrated logistic regression and
random forest baselines, and an offline evaluator that recomputes metrics from
`predictions.csv` joined to the split manifest by `record_id`. See
[evaluation notes](EVALUATION.md).

The synthetic example now exports 380 rows, each with its `split` partition: two models, five policies
(`no_rejection`, `margin`, `sl_fixed_evidence`, `sl_support`,
`support_distance`) and the ID/OOD evaluations. All policies share each
model's calibrated score and binary decision. Thresholds and their digest are
recorded before test scoring.

On Python 3.12.10 with scikit-learn 1.9.1 (Windows),
`python -m unittest discover -s tests -v` passed 51 tests after the `split`
column was added. `python -m
ushield.evaluation <run>` reported that `metrics.json` matches the
recomputation, and replay displayed the policy-specific rows. The SL
uncertainty computed through the opinion varies by a few ulps with the
probability, so rejection ranks on the exact `W / (N + W)`; the fixed-evidence
control is then one accepted tie, and `sl_support` and `support_distance`
withhold the same rows. These are `synthetic_smoke_test` outputs; public
performance is **not yet measured**.
