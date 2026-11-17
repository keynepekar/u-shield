# Expanded CICIoT2023 pilot on 68 CSV files

The expansion uses all CSVs in the same four folders as the 16-file pilot. It checks the trusted ZIP hash and verifies each extracted member without overwriting existing files. The selection comprises 4 benign, 27 ICMP, 16 SYN and 21 UDP files. A separate full-file indicator audit checked 17,769,828 valid rows and found 274 invalid rows. All 68 files met the expected folder-level protocol indicator rule. The audit supports the folder labels. Capture independence and per-row ground truth remain unverified.

## UDP held out, seed 42

The run sampled 1,000 rows per file. It excluded 11,298 instances of vectors shared across known files. The remaining 56,702 rows comprised 9,183 train, 9,273 calibration, 9,049 validation, 8,197 ID test and 21,000 UDP-only rows. The OOD evaluation reuses 999 benign ID rows, for 21,999 records.

| Random forest policy | UDP alerts / 21,000 | UDP abstentions / 21,000 | Benign abstentions / 999 | Coverage |
| --- | ---: | ---: | ---: | ---: |
| No rejection | 20,999 | 0 | 0 | 100.00% |
| Margin | 20,941 | 59 | 51 | 99.50% |
| SL support | 0 | 20,999 | 448 | 2.51% |

The support policy withheld almost every alert in this test. Its remaining UDP verdict was benign. These operating points use the original validation rules. The policies realize different test coverages. With score ties kept intact, the forest has no shared OOD coverage within five percentage points of the 25%, 50%, 75% or 90% reporting targets. This is one exploratory seed with a different selection and test mix from the 16-file pilot. A comparison across matched seeds and held-out subtypes is still needed to assess the effect of expanding the file selection.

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
