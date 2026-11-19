# Data loader and split contract

The shared API is `ushield.data`. It uses the Python standard library and does
not fit preprocessing, classifiers, calibration or support references.

## Executable synthetic fixture

From a local installation, choose a fresh output directory:

```powershell
.\.venv\Scripts\python.exe -m ushield.data fixture --output artifacts/data-fixture
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The fixture generates 75 original artificial rows (three numeric features,
benign plus fictional `ddos_alpha` and `ddos_beta` attacks). It deliberately
contains a duplicate benign vector, an invalid row, and a known row identical
to an OOD vector. The default holds out `ddos_beta`. It writes `records.csv`
and `split_manifest.json` in `synthetic_smoke_test` mode. Both exports are
byte-reproducible with the same seed. This fixture establishes no detection
performance or real capture independence.

The manifest accounts for all input IDs: each belongs to exactly one partition
or one exclusion. With seed 42 there are 24 train, 8 calibration, 8 validation,
9 ID-test and 24 OOD-attack rows, plus 2 exclusions. `records.csv` mixes features
and metadata for interchange; do not pass the entire CSV to a model.

```python
from ushield.data import build_split, fixture, model_inputs

records, schema = fixture(seed=42)
splits, manifest = build_split(
    records, feature_schema=schema, held_out_subtype="ddos_beta", seed=42,
    generator={"name": "ushield.data.fixture", "version": 1, "seed": 42},
)
X_train, y_train = model_inputs(splits["train"])
# Fit transforms, classifier and support only on X_train.
# Use calibration for probability calibration and validation for thresholds.
```

`Record` fields are `record_id`, `features` (ordered numeric tuple), `label`
(0 benign, 1 DDoS), `subtype`, `group_id`, `group_verified` and `source`.
`model_inputs` returns only features and a separate target list. The ordered
feature schema rejects common label/provenance column names and is hashed in
the manifest. The declared schema is still the caller's responsibility.

## Leakage policy

`build_split` defaults to `verified_capture`. Missing verified groups refuse
this mode; CSV part numbers are not capture evidence. Synthetic groups are
declared only within the artificial fixture. For known rows, capture groups
linked by identical vectors form a single connected component. That component
is never broken. Known rows sharing an OOD capture are excluded.

Before assignment, non-finite rows are excluded, known OOD feature twins are
excluded, and remaining binary-label conflicts are excluded. Valid held-out
rows enter only `ood_attack`. Known components are bucketed by their label
sets, deterministically shuffled and allocated against 55/15/15/15 target
ratios. Group sizes can prevent exact ratios. Insufficient groups/classes
fail rather than falling back to a row shuffle. Every known partition must
contain both classes. No scaler or statistical transform is fitted here.

`strategy="exploratory_file_disjoint"` keeps each known source file whole in
one partition (files of each subtype shuffled with the seed and dealt to train,
calibration, validation and ID test) and excludes every vector found in two
known files as `cross_file_feature_twin`. It needs at least four files per
known class and makes no claim that files are independent captures.

`strategy="exploratory_feature_hash"` must be explicitly requested when
capture provenance is unavailable. It groups identical feature vectors only
and records possible residual dependence. It makes no claim of capture-level
generalization. The validator checks group disjointness in capture mode and
feature/ID/OOD isolation in both modes. Identical features remain together;
repeat rows are not automatically deleted or reweighted.

Fingerprints use finite float64 numeric values in schema order and normalize
signed zero, so `1`, `1.0` and `-0.0`/`0.0` aliases are treated numerically.
They do not detect near duplicates; float64 is the declared numeric precision.

`load_csv(path, source=relative_path, label=..., subtype=...)` returns records
and source metadata. IDs are `source_sha256:physical_start_line`, independent
of checkout location. Wrong column counts and schema/order mismatches refuse
loading. Non-numeric cells become invalid rows for explicit split exclusion.
This materializing loader is intended for bounded inputs; audit large inputs
with the disk-backed command below. Real `source` paths and metadata remain
outside the feature vector.

A `measured_public_dataset` split additionally requires sources with verified
label evidence and record IDs tied to source digests. Capture mode requires
group evidence matching each source. Callers must obtain this evidence; the
API does not verify a source by accepting a caller's boolean alone.

## Bounded public sample and label check

`sample_csv(path, source=..., label=..., subtype=..., size=..., seed=...)`
streams a CSV without materializing it and keeps the `size` rows with the
smallest `SHA-256(seed:file_sha:line)`. IDs match `load_csv`; invalid rows can
be sampled and are excluded by `build_split`. `expected_sha256` and
`expected_schema` refuse a changed file.

`ushield.data.audit.label_consistency` checks folder-derived labels against
the ICMP, `syn_flag_number` and UDP indicator means and raises on a swapped or
mixed folder. It is the label evidence used by the
[exploratory public pilot](PUBLIC_PILOT.md), together with the archive digest;
it does not replace an official per-row label.

## Local public pilot audit

The model example also uses this shared fixture and its split checks:

```powershell
.\.venv\Scripts\python.exe examples/synthetic_pipeline.py --output artifacts/integrated-smoke
.\.venv\Scripts\python.exe -m ushield.replay artifacts/integrated-smoke --evaluation ood --decision ABSTAIN --limit 2
```

It exports `split_manifest.json` with included-record metadata, and links its
SHA-256 from `manifest.json`. Replay validates the link and checks prediction
IDs against ID test, or OOD attack plus the reused ID-test benign reference.
The default run has 76 predictions across two models and two evaluations.
This is a runnable integration example; shared evaluator/policy export work
remains as described in the artifact contract.

```powershell
.\.venv\Scripts\python.exe -m ushield.data prepare-pilot --archive ../CSV.zip --raw-root data/raw
.\.venv\Scripts\python.exe -m ushield.data audit --raw-root data/raw --sources data/raw/pilot_sources_observed.json --output artifacts/pilot-audit
```

The preparation command checks the fixed expected archive SHA-256 before
extraction and selects exactly the unnumbered, 1, 2 and 3 files under
`Benign_Final`, `DDoS-ICMP_Flood`, `DDoS-SYN_Flood`, and `DDoS-UDP_Flood`.
`DoS-SYN_Flood` is excluded. It preserves relative names, verifies member CRC,
size and SHA-256 and refuses to overwrite differing existing files. Matching
existing members can be reused if no output source manifest exists. The
observed source manifest itself is never overwritten.

`pilot_sources_observed.json` records locally computed member digests. It is
not the peer manifest `pilot_sources.json`. On 9 November the two were compared
on a second machine: archive digest, member paths, sizes, SHA-256 and labels
agree for all 16 files (see [data inventory](../data/README.md#peer-manifest-comparison--9-november-2026)).
Subtype names differ: the peer uses folder names (`DDoS-ICMP_Flood`), the code
uses `ICMP`, `SYN`, `UDP`. Archive and member hashes do not verify labels,
capture groups, retrieval date or dataset redistribution rights.

The [official CIC page](https://www.unb.ca/cic/datasets/iotdataset-2023.html)
lists ICMP/SYN/UDP flood within DDoS, describes the CSV distribution, and
separately lists DoS. Its linked download portal returned a server error
during this check. Exact local release folder mapping remains candidate;
the source manifest sets `label_verified=false` and `group_verified=false`.
No public fitting/split is claimed from this audit. Preserve these gates
until source evidence is available, even for exploratory splitting.

The audit writes `audit.json`, `invalid_rows.csv` (all invalid source IDs and
reasons), and a disk-backed `feature_index.sqlite`. It counts valid rows,
within-file repeats beyond each first valid vector, global repeats, and
shared distinct vectors for every intersecting file pair. Repeats exclude
invalid rows; cross-file pair counts are not numbers of independent captures.
The three prospective scenarios ICMP/SYN/UDP are declared before scoring.
No test score chooses a subtype, method or threshold. Subsequent
[16-file](PUBLIC_PILOT.md) and [68-file](EXPANDED_PILOT.md) pilots provide
exploratory results. Performance across verified independent captures
remains to be measured. Raw sources named in local manifests must resolve
within the raw data directory, including when links are present.

All raw, observed-manifest and generated audit/run outputs stay ignored by
Git. Verify `git check-ignore data/raw/<file>` and the staged file list before
committing. The source archive stays outside the Git repository.

## CSV sampling CPU benchmark

The heap stores the negative unsigned big-endian integer value of each
SHA-256 rank. The digest width stays fixed, so integer order preserves
byte order and the chosen physical lines. The file checksum, sampling
rule, output record order and data manifest stay the same.

On Linux with Python 3.12.14, three passes through a deterministic,
500,000-row, 39-column synthetic CSV (97,500,146 bytes) had median process
CPU times of **3.17 s before and 2.35 s after**. This covers hashing the
file, reading and parsing the CSV, ranking its rows and materializing the
sample. Fixture generation occurs before timing. The 1,000 selected IDs
and feature vectors had the same serialized SHA-256 on both revisions.
The result measures a warmed local workload.

From this checkout, point `previous_checkout` at the checkout before the
heap change. Both commands use the same benchmark script and Python.

```bash
previous_checkout=/path/to/checkout-before-change
mkdir -p artifacts
PYTHONPATH="$previous_checkout/src" python examples/benchmark_sampling.py --output artifacts/sample-before.json
PYTHONPATH=src python examples/benchmark_sampling.py --output artifacts/sample-after.json
```

Compare `source_sha256`, `sample_sha256` and `median_cpu_seconds` in the two
reports. Each report is labelled `synthetic_smoke_test`.
