# ICMP pilot — comparing rejection at matched coverage

This analysis reuses the three file-disjoint ICMP runs from the [pilot review](PILOT_REVIEW.md), seeds 42–44. Each OOD evaluation uses 4,000 ICMP records and 1,000 benign records from the ID test. Folder-derived labels and unverified capture independence limit the interpretation.

## Method

Keep the calibrated score, attack threshold and binary verdict for each row fixed. Sweep the existing rejection scores as a descriptive analysis. Each distinct score enters as a complete tie group. For each target (25%, 50%, 75%, 90%), find the nearest accept count shared by both policies. Report it if it falls within five percentage points of the target, or leave the point unavailable. Targets and tolerance are reporting choices. Test cutoffs are used only to compute the retrospective comparison. The original validation-fitted policy metrics are preserved separately in the export.

## Results on ICMP held out

Logistic regression at exactly 50% coverage. Each policy issued 2,500 verdicts. Risk is the proportion of errors among those verdicts, and recall uses all 4,000 attacks.

| Seed | Margin risk | SL support risk | Margin attacks flagged | SL support attacks flagged |
| --- | ---: | ---: | ---: | ---: |
| 42 | 53.96% | 57.08% | 152 | 73 |
| 43 | 57.04% | 56.48% | 74 | 94 |
| 44 | 90.44% | 59.88% | 0 | 3 |

The change in risk varies by seed. Across these rows, recall ranges from 0% to 3.8%. In seed 44, support substantially reduces errors among issued verdicts while still detecting only three attacks.

For the **random forest**, ties make most target coverages unavailable. Two of the twelve seed-target combinations have a common point within the stated tolerance. At the 75% target in seed 43, both rules issue 3,876 verdicts (77.52%) with zero errors. Their accepted traffic differs.

| Policy | ICMP flagged / 4,000 | ICMP abstained / 4,000 | Benign abstained / 1,000 |
| --- | ---: | ---: | ---: |
| Margin | 3,876 | 124 | 1,000 |
| SL support | 2,882 | 1,118 | 6 |

At the 25% target in seed 44, both issue 1,009 verdicts (20.18%). Margin flags 23 ICMP and abstains on 14 benign rows. Support flags eight ICMP, labels one ICMP benign, and issues verdicts on all benign rows. These comparisons describe trade-offs in this sample and support no claim of improvement across subtypes.

## Reproduce

From the evaluation branch with this change, point the script to existing seed 42–44 run directories. Each needs its manifest, linked split manifest, predictions and stored metrics. Raw CSVs are not needed for this step.

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
py -3.15 examples/compare_coverage.py artifacts/icmp-file-42 artifacts/icmp-file-43 artifacts/icmp-file-44 --output artifacts/icmp-matched-coverage.json
```

Verified on Python 3.15.2. The script recomputed and checked the original metrics, and two passes produced identical JSON. Keep that export with the local runs. The report here contains aggregate results.

## Additional SYN and UDP runs

On 17 November, six additional file-disjoint runs were computed locally with SYN or UDP held out and seeds 42–44. The existing 16 CSV selection and 1,000 sampled rows per file were retained, as were the frozen policy definitions. The independent raw-data split check reported zero violations for all six runs and recomputed the stored metrics. Results are exploratory and share the original provenance limitations.

For the forest, the 90% target yields a common point within five percentage points in two of three SYN runs. In seed 42, both policies accept 90.46% and flag 3,523 of 4,000 SYN attacks, with no benign abstentions. Seed 43 yields 89.32% coverage. No common point within tolerance occurs for seed 44. These are retrospective test points.

For UDP seed 42, the 75% target yields a common coverage of 78.04% (3,902 of 5,000 records). Margin flags 3,902 of 4,000 attacks and abstains on all 1,000 benign records. Support flags 3,113 attacks and abstains on 211 benign records. Both abstain on the remainder. In seeds 43 and 44, the forest has a matched point near 25%, where accepted sets also differ. These descriptive points do not select a deployable threshold.

Across SYN and UDP, the availability of matched forest points varies by seed because ties are preserved. Report the points available at each target and avoid comparing unmatched coverages as though they were equal.

The six run artifacts, comparison JSON and independent check log are stored locally. The review_pilot.py split check was executed against the raw CSVs before compare_coverage.py. The documented command accepts the six SYN/UDP run directories.
