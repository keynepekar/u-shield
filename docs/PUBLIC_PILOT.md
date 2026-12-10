# Exploratory CICIoT2023 pilot

First traceable run on public data, 9 November 2026. It is an **exploratory,
record-level pilot** on a bounded sample, not a benchmark: labels come from
archive folder names checked for protocol consistency, capture independence is
unverified, and partitions may share captures. Each run directory is labelled
`measured_public_dataset` and lists these limitations in `manifest.json`.
The [review](PILOT_REVIEW.md) checks the labels on the complete files,
re-checks the splits independently, adds a file-disjoint split and three seeds,
and corrects single-seed statements made in the first version of this page.

## Inputs and labels

The 16 pilot CSVs come from `CSV.zip` (SHA-256 `e211e878…a28dbd`), prepared
with `ushield.data prepare-pilot` and matched against the peer
`pilot_sources.json` (see [data inventory](../data/README.md)). The files
have no label column. `README_CSV.pdf` in the same archive (SHA-256
`76d79460…7e98`) describes a merged layout labelled by a `label` column and
does not document these per-attack folders, so it is not label evidence.

Folder labels were therefore checked against the flow features before any
model was fitted. `ushield.data.audit.label_consistency` requires each flood
folder's own indicator mean to reach 0.9 and the other flood indicators to stay
below 0.1; benign may not reach 0.9 on any of them. On the 1,000-row samples
per file (seed 42):

| Candidate subtype | ICMP | syn_flag_number | UDP |
| --- | ---: | ---: | ---: |
| benign | 0.008 | 0.013 | 0.146 |
| ICMP | 0.997 | 0.000 | 0.001 |
| SYN | 0.000 | 0.985 | 0.002 |
| UDP | 0.000 | 0.001 | 0.996 |

The run marks sources `label_verified` with this evidence spelled out in
`split_manifest.json`. It is consistency evidence for folder-level labels, not
an official per-row label.

## Sample and split

`ushield.data.sample_csv` streams each file and keeps the 1,000 rows with the
smallest `SHA-256(seed:file_sha:line)`, a uniform sample fixed by the file
bytes and the seed. Record IDs match `load_csv` (`file_sha:line`). By default
(`--split feature-hash`) the 16,000 rows are split with
`strategy="exploratory_feature_hash"`: identical feature
vectors stay in one partition, the held-out subtype goes only to `ood_attack`,
and known rows identical to an OOD vector would be excluded (none were; no
sampled row was invalid).

| Partition | Rows | Content |
| --- | ---: | --- |
| train | 6,600 | benign 2,200 + two known floods |
| calibration | 1,800 | benign 600 + two known floods |
| validation | 1,800 | benign 600 + two known floods |
| id_test | 1,800 | benign 600 + two known floods |
| ood_attack | 4,000 | the held-out flood |

The OOD evaluation reuses the 600 benign `id_test` rows. Fitting,
calibration and threshold selection follow [the evaluation notes](EVALUATION.md);
the held-out flood never enters them. Every operating threshold selected on
validation was 0.5 with validation balanced accuracy 1.0.

## Commands

To reproduce the 16-file, file-disjoint ICMP reference on Linux/macOS,
set `archive` to the checked local ZIP and choose unused output paths.
`prepare-pilot` verifies the archive digest and extracts the selected members
with their observed source manifest. The split review reads the raw CSVs
independently and checks the stored metrics.

```bash
archive=/path/to/CSV.zip
raw=data/raw/icmp-reference
sources="$raw/pilot_sources_observed.json"
run=artifacts/icmp-file-42
mkdir -p artifacts
.venv/bin/python -m ushield.data prepare-pilot --archive "$archive" --raw-root "$raw"
.venv/bin/python examples/public_pilot.py --raw-root "$raw" --sources "$sources" \
  --split file-disjoint --held-out ICMP --seed 42 --per-file 1000 --output "$run"
.venv/bin/python examples/review_pilot.py splits "$run" --raw-root "$raw" \
  --sources "$sources" --output artifacts/icmp-file-42-check.json
.venv/bin/python -m ushield.evaluation "$run"
```

The following commands reproduce the historical record-level comparison. For report results, use the file-disjoint denominator and thresholds from the [reference register](experiments/cpu-closeout-2026-11-20/CLOSEOUT.md).

```powershell
.\.venv\Scripts\python.exe examples/public_pilot.py --split feature-hash --held-out ICMP --output artifacts/pilot-icmp
.\.venv\Scripts\python.exe examples/public_pilot.py --split feature-hash --held-out SYN --output artifacts/pilot-syn
.\.venv\Scripts\python.exe examples/public_pilot.py --split feature-hash --held-out UDP --output artifacts/pilot-udp
.\.venv\Scripts\python.exe -m ushield.evaluation artifacts/pilot-icmp --curves artifacts/pilot-icmp-curves.csv
.\.venv\Scripts\python.exe -m ushield.replay artifacts/pilot-icmp --evaluation ood --decision ABSTAIN --limit 2
```

The three pilot runs above, rerun after the scale change, kept identical
decisions and metrics. A rerun with the same seed reproduced `split_manifest.json`, `predictions.csv`
and `metrics.json` byte for byte. Each `metrics.json` matched the evaluator's
recomputation, and `sl_support` and `support_distance` made identical decisions
in all three scenarios.

## Results (seed 42, record-level split)

These tables are one seed. Several cells vary strongly with the seed; see the
[review](PILOT_REVIEW.md#seed-and-split-sensitivity) for three seeds and a
file-disjoint split before drawing conclusions.

ID is `id_test` (600 benign, 1,200 known-flood attacks). OOD is 600 benign plus
4,000 held-out-flood attacks. Coverage is on test with thresholds frozen on
validation (target 90%). `support_distance` equals `sl_support` and is omitted.

**ICMP held out**

| Model | Policy | ID coverage | ID recall | OOD coverage | OOD risk | OOD recall | OOD attack abstention | OOD benign abstention |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LR | no_rejection | 1.000 | 1.000 | 1.000 | 0.869 | 0.000 | 0.000 | 0.000 |
| LR | margin | 0.918 | 0.932 | 0.131 | 0.113 | 0.000 | 0.983 | 0.110 |
| LR | sl_fixed_evidence | 1.000 | 1.000 | 1.000 | 0.869 | 0.000 | 0.000 | 0.000 |
| LR | sl_support | 0.906 | 0.993 | 0.095 | 0.000 | 0.000 | 1.000 | 0.268 |
| RF | no_rejection | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 0.000 |
| RF | margin | 0.987 | 0.997 | 0.126 | 0.000 | 0.000 | 1.000 | 0.032 |
| RF | sl_support | 0.906 | 0.993 | 0.095 | 0.000 | 0.000 | 1.000 | 0.268 |

**SYN held out**

| Model | Policy | ID coverage | ID recall | OOD coverage | OOD risk | OOD recall | OOD attack abstention | OOD benign abstention |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LR | no_rejection | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 0.000 |
| LR | margin | 0.907 | 0.908 | 0.987 | 0.000 | 1.000 | 0.001 | 0.097 |
| LR | sl_support | 0.901 | 0.993 | 0.094 | 0.000 | 0.000 | 1.000 | 0.282 |
| RF | no_rejection | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 0.000 |
| RF | margin | 0.994 | 0.998 | 0.128 | 0.000 | 0.000 | 1.000 | 0.015 |
| RF | sl_support | 0.901 | 0.993 | 0.094 | 0.000 | 0.000 | 1.000 | 0.282 |

**UDP held out**

| Model | Policy | ID coverage | ID recall | OOD coverage | OOD risk | OOD recall | OOD attack abstention | OOD benign abstention |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LR | no_rejection | 1.000 | 0.999 | 1.000 | 0.870 | 0.000 | 0.000 | 0.000 |
| LR | margin | 0.897 | 0.998 | 0.091 | 0.002 | 0.000 | 1.000 | 0.305 |
| LR | sl_support | 0.901 | 0.987 | 0.095 | 0.002 | 0.000 | 1.000 | 0.270 |
| RF | no_rejection | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 0.000 |
| RF | margin | 0.989 | 0.998 | 0.127 | 0.000 | 0.000 | 1.000 | 0.028 |
| RF | sl_support | 0.901 | 0.987 | 0.095 | 0.000 | 0.000 | 1.000 | 0.270 |

`sl_fixed_evidence` is identical to `no_rejection` in every row (one constant
tie). ID benign FPR is 0.000 and ID selective risk at most 0.001 everywhere.

## Reading the pilot

Statements below hold over the three seeds and both split strategies of the
[review](PILOT_REVIEW.md) unless marked as seed 42 only.

- Known floods are almost perfectly separated without rejection (ID recall
  ≥ 0.998, benign FPR ≤ 0.001), also when test files are unseen.
- Without rejection, the outcome on an unseen flood depends on the model. The
  random forest flags held-out floods as attacks (recall ≥ 0.97). Logistic
  regression detects held-out SYN and misses held-out ICMP (recall ≤ 0.105);
  on held-out UDP it misses everything with seed 42 but ranges from 0 to 0.999
  over seeds.
- Support-based SL abstains on every held-out ICMP and SYN row, and on every
  held-out UDP row on record-level splits (3–100% on file-disjoint splits). That
  turns logistic regression's silent misses into abstentions, but it also
  withholds the random forest's correct detections.
- The cost is on benign traffic: 24–29% of benign test rows abstain under
  `sl_support` on record-level splits (6–49% on file-disjoint splits) against
  a 10% validation budget.
- Seed 42 only: margin rejection on the random forest abstains on all held-out
  attacks while withholding 1.5–3.2% of benign rows. Over seeds, its held-out
  ICMP recall ranges from 0 to 0.99.
- The distance scale does not change any decision. Its first rule (validation
  median, 0.02–0.07) made most benign opinions vacuous; runs now use the
  validation 90th percentile (see [review](PILOT_REVIEW.md#distance-scale)).

These are exploratory pilot measurements on a 16,000-row sample with
folder-derived labels and possible residual dependence between partitions.
They should not be quoted as CICIoT2023 benchmark performance.

## Still open

- Verified capture groups for a capture-level split (needs evidence beyond
  file part numbers).
- Larger samples and more seeds to bound variability.
- A review independent of the author of the pilot.
- Decisions from the SL projected probability as a separate comparison.
