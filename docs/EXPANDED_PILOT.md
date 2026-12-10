# Expanded CICIoT2023 pilot on 68 CSV files

The expansion uses all CSVs in the same four folders as the 16-file pilot. It checks the trusted ZIP hash and verifies each extracted member without overwriting existing files. The selection comprises 4 benign, 27 ICMP, 16 SYN and 21 UDP files. A separate full-file indicator audit checked 17,769,828 valid rows and found 274 invalid rows. All 68 files met the expected folder-level protocol indicator rule. The audit supports the folder labels. Capture independence and per-row ground truth remain unverified.

## Reproduce the large UDP result

The headline run uses 68 files, seed 42, a file-disjoint split, and a 2,000-row budget per file. It sampled 136,000 rows, retained 105,465 and evaluated 42,000 held-out UDP attacks plus 1,999 benign rows. Run the following in PowerShell from a Git checkout with an activated Python 3.12 environment.

~~~powershell
python -m pip install --only-binary=:all: --require-hashes -r requirements/windows-cpu-py312.txt
python -m pip install -e . --no-deps
$archive = 'C:/path/to/CSV.zip'
$raw = 'data/raw/expanded'
$sources = Join-Path $raw 'pilot_sources_observed.json'
$run = 'artifacts/udp-file-42-large'
python -m ushield.data prepare-pilot --archive $archive --raw-root $raw --all-files
python examples/public_pilot.py --raw-root $raw --sources $sources --split file-disjoint --held-out UDP --seed 42 --per-file 2000 --support cdist --hist-gradient-boosting --profile --output $run
python -m ushield.evaluation $run
~~~

Use a fresh output directory. The forest should issue 41,997 correct alerts with no rejection, 9 with margin rejection, and 13 with support rejection. Support rejection should abstain on 604 benign rows at 3.20% coverage. For recorded hashes, timings and all nine subtype-and-seed cells, see the [run register](experiments/cpu-closeout-2026-11-20/CLOSEOUT.md).

## Earlier 1,000-row UDP benchmark, seed 42

The run sampled 1,000 rows per file. It excluded 11,298 instances of vectors shared across known files. The remaining 56,702 rows comprised 9,183 train, 9,273 calibration, 9,049 validation, 8,197 ID test and 21,000 UDP-only rows. The OOD evaluation reuses 999 benign ID rows, for 21,999 records.

| Random forest policy | UDP alerts / 21,000 | UDP abstentions / 21,000 | Benign abstentions / 999 | Coverage |
| --- | ---: | ---: | ---: | ---: |
| No rejection | 20,999 | 0 | 0 | 100.00% |
| Margin | 20,941 | 59 | 51 | 99.50% |
| SL support | 0 | 20,999 | 448 | 2.51% |

The support policy withheld almost every alert in this test. Its remaining UDP verdict was benign. These operating points use the original validation rules. The policies realize different test coverages. With score ties kept intact, the forest has no shared OOD coverage within five percentage points of the 25%, 50%, 75% or 90% reporting targets. This is one exploratory seed with a different selection and test mix from the 16-file pilot. The [reference matrix](experiments/cpu-closeout-2026-11-20/CLOSEOUT.md) extends this comparison to seeds 42–44 across three held-out subtypes.

## Reproduce locally

Use a fresh directory for the local archive outputs and an environment with the smoke dependencies. Run from the repository root.

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
$archive = 'C:/path/to/CSV.zip'
$raw = 'C:/path/to/raw-expanded'
$sources = Join-Path $raw 'pilot_sources_observed.json'
$run = 'artifacts/expanded-udp-file-42'
py -3.15 -m ushield.data prepare-pilot --archive $archive --raw-root $raw --all-files
py -3.15 examples/review_pilot.py labels --raw-root $raw --sources $sources --output artifacts/expanded-labels.json
py -3.15 examples/public_pilot.py --raw-root $raw --sources $sources --split file-disjoint --held-out UDP --seed 42 --per-file 1000 --output $run
py -3.15 examples/review_pilot.py splits $run --raw-root $raw --sources $sources --output artifacts/expanded-split-checks.json
```

Create the artifacts directory first and keep the expanded raw copies, per-row artifacts, and audit outputs outside Git. The existing preparation command without the flag selects the original 16 files for reproduction. The expanded run produced 301,960 predictions on Python 3.15.2 using the CPU.

The independent split audit passed for the expanded run, with zero cross-partition feature twins, mismatched labels, misplaced subtypes, or files crossing partitions. It also recomputed the recorded metrics. All 60 existing unit tests passed with the expanded preparation option.
