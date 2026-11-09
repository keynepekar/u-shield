# Review of the exploratory pilot

Review of the labels, splits and support scale behind the
[exploratory CICIoT2023 pilot](PUBLIC_PILOT.md), 9 November 2026. It was done
inside the evaluation work package, without a separate reviewer; every check
below is scripted and rerunnable with `examples/review_pilot.py`.

## Labels on the complete files

The pilot checked folder labels on 1,000 sampled rows per file. The review
applies the same rule to every valid row of each of the 16 files
(`review_pilot.py labels`, 35 s): each flood folder's own indicator mean must
reach 0.9, the other flood indicators must stay below 0.1, and benign may not
reach 0.9 on any of them.

| Candidate folder | Files | Valid rows | Own indicator mean | Largest other flood indicator |
| --- | ---: | ---: | --- | ---: |
| Benign_Final | 4 | 1,098,126 | none; UDP 0.130–0.178 is the largest | 0.178 |
| DDoS-ICMP_Flood | 4 | 1,062,459 | ICMP 0.995–0.997 | 0.001 |
| DDoS-SYN_Flood | 4 | 1,069,981 | syn_flag_number 0.974–0.996 | 0.002 |
| DDoS-UDP_Flood | 4 | 1,066,503 | UDP 0.994–0.996 | 0.001 |

All 16 files pass. The labels are consistent with their folders at file level;
they remain folder-derived rather than official per-row labels.

## Why the split is record-level

A capture-level split needs capture groups, which the release does not give.
Keeping whole files together is the next best proxy, but exact feature vectors
are shared between files: in the 16,000-row sample, the four files of each
flood are all linked by shared vectors, and two benign files are linked too.
A split that keeps both whole files and identical vectors together has only
two known flood components for four partitions, so it is infeasible.

The review adds a second exploratory strategy, `exploratory_file_disjoint`
(`--split file-disjoint` in the pilot). Each known file goes whole to one
partition (the files of each subtype are shuffled with the seed and dealt to
train, calibration, validation and ID test), and every vector occurring in two
known files is excluded (338–470 rows per run). Models then meet test files
they never saw. Train holds one file per known category, about a quarter of
the known rows. It is still not capture-level: numbered files are not proven
to be independent captures.

## Independent split re-check

`review_pilot.py splits <runs>` reloads every included `record_id` from the
raw CSV bytes, recomputes its feature hash and checks, outside the code path
that built the split:

- no vector in two partitions;
- metadata label and subtype equal to the source manifest;
- the held-out flood only in `ood_attack`, and nothing else there;
- no file split across partitions (file-disjoint mode);
- `metrics.json` equal to the recomputation from `predictions.csv`.

All 18 runs below passed with zero violations. As a negative control, the same
check with SYN and UDP swapped in the source manifest reported 8,000 label
mismatches and exited with an error.

## Seed and split sensitivity

Each scenario was rerun with seeds 42, 43 and 44 (the seed changes the sample,
the split and the models) under both split strategies: 18 runs. Values are the
mean, with the range over seeds in parentheses. ID benign FPR is at most 0.001
everywhere and is omitted. `sl_fixed_evidence` equals `no_rejection` and
`support_distance` equals `sl_support` in every run.

**Record-level split (feature hash), ICMP held out**

| Model | Policy | ID coverage | ID recall | OOD recall | OOD attack abstention | OOD benign abstention |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LR | no_rejection | 1.000 | 1.000 | 0.003 (0.000–0.008) | 0.000 | 0.000 |
| RF | no_rejection | 1.000 | 1.000 (0.999–1.000) | 1.000 (1.000–1.000) | 0.000 | 0.000 |
| LR | margin | 0.896 (0.878–0.918) | 0.914 (0.902–0.932) | 0.000 (0.000–0.000) | 0.994 (0.983–1.000) | 0.140 (0.110–0.172) |
| RF | margin | 0.988 (0.986–0.991) | 0.996 (0.992–0.998) | 0.330 (0.000–0.990) | 0.670 (0.010–1.000) | 0.028 (0.025–0.032) |
| LR | sl_support | 0.906 (0.900–0.914) | 0.987 (0.982–0.993) | 0.000 | 1.000 | 0.256 (0.235–0.268) |
| RF | sl_support | 0.906 (0.900–0.914) | 0.987 (0.982–0.993) | 0.000 | 1.000 | 0.256 (0.235–0.268) |

**Record-level split (feature hash), SYN held out**

| Model | Policy | ID coverage | ID recall | OOD recall | OOD attack abstention | OOD benign abstention |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LR | no_rejection | 1.000 | 1.000 (0.999–1.000) | 1.000 (1.000–1.000) | 0.000 | 0.000 |
| RF | no_rejection | 1.000 | 1.000 (0.999–1.000) | 1.000 (0.999–1.000) | 0.000 | 0.000 |
| LR | margin | 0.905 (0.895–0.912) | 0.912 (0.892–0.936) | 1.000 (0.999–1.000) | 0.000 (0.000–0.001) | 0.111 (0.097–0.135) |
| RF | margin | 0.991 (0.988–0.994) | 0.995 (0.993–0.998) | 0.000 | 1.000 | 0.017 (0.012–0.023) |
| LR | sl_support | 0.902 (0.895–0.909) | 0.990 (0.988–0.993) | 0.000 | 1.000 | 0.275 (0.252–0.292) |
| RF | sl_support | 0.902 (0.895–0.909) | 0.990 (0.988–0.993) | 0.000 | 1.000 | 0.275 (0.252–0.292) |

**Record-level split (feature hash), UDP held out**

| Model | Policy | ID coverage | ID recall | OOD recall | OOD attack abstention | OOD benign abstention |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LR | no_rejection | 1.000 | 1.000 (0.999–1.000) | 0.342 (0.000–0.998) | 0.000 | 0.000 |
| RF | no_rejection | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| LR | margin | 0.898 (0.897–0.900) | 0.998 (0.996–1.000) | 0.009 (0.000–0.025) | 0.991 (0.975–1.000) | 0.301 (0.292–0.307) |
| RF | margin | 0.990 (0.988–0.993) | 0.999 (0.998–1.000) | 0.000 | 1.000 | 0.026 (0.020–0.030) |
| LR | sl_support | 0.906 (0.901–0.911) | 0.990 (0.987–0.993) | 0.000 | 1.000 (1.000–1.000) | 0.261 (0.248–0.270) |
| RF | sl_support | 0.906 (0.901–0.911) | 0.990 (0.987–0.993) | 0.000 (0.000–0.000) | 1.000 (1.000–1.000) | 0.261 (0.248–0.270) |

**File-disjoint split, ICMP held out**

| Model | Policy | ID coverage | ID recall | OOD recall | OOD attack abstention | OOD benign abstention |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LR | no_rejection | 1.000 | 1.000 (0.999–1.000) | 0.056 (0.001–0.105) | 0.000 | 0.000 |
| RF | no_rejection | 1.000 | 1.000 (0.999–1.000) | 1.000 (1.000–1.000) | 0.000 | 0.000 |
| LR | margin | 0.872 (0.760–0.959) | 0.864 (0.679–0.994) | 0.000 (0.000–0.001) | 0.667 (0.001–1.000) | 0.114 (0.085–0.150) |
| RF | margin | 0.919 (0.815–0.984) | 0.911 (0.749–0.992) | 0.327 (0.000–0.980) | 0.673 (0.020–1.000) | 0.066 (0.033–0.106) |
| LR | sl_support | 0.878 (0.788–0.947) | 0.911 (0.752–0.992) | 0.000 | 1.000 | 0.186 (0.136–0.278) |
| RF | sl_support | 0.878 (0.788–0.947) | 0.911 (0.752–0.992) | 0.000 | 1.000 | 0.186 (0.136–0.278) |

**File-disjoint split, SYN held out**

| Model | Policy | ID coverage | ID recall | OOD recall | OOD attack abstention | OOD benign abstention |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LR | no_rejection | 1.000 | 1.000 (0.999–1.000) | 1.000 (1.000–1.000) | 0.000 | 0.000 |
| RF | no_rejection | 1.000 | 0.999 (0.998–1.000) | 0.991 (0.972–1.000) | 0.000 | 0.000 |
| LR | margin | 0.902 (0.885–0.921) | 0.908 (0.865–0.936) | 0.999 (0.999–1.000) | 0.001 (0.000–0.001) | 0.109 (0.076–0.170) |
| RF | margin | 0.981 (0.969–0.990) | 0.989 (0.984–0.992) | 0.000 | 1.000 | 0.035 (0.000–0.074) |
| LR | sl_support | 0.887 (0.817–0.946) | 0.988 (0.978–0.994) | 0.000 | 1.000 | 0.304 (0.143–0.487) |
| RF | sl_support | 0.887 (0.817–0.946) | 0.988 (0.978–0.994) | 0.000 | 1.000 | 0.304 (0.143–0.487) |

**File-disjoint split, UDP held out**

| Model | Policy | ID coverage | ID recall | OOD recall | OOD attack abstention | OOD benign abstention |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LR | no_rejection | 1.000 | 0.999 (0.998–1.000) | 0.333 (0.000–0.999) | 0.000 | 0.000 |
| RF | no_rejection | 1.000 | 1.000 | 0.999 (0.997–1.000) | 0.000 | 0.000 |
| LR | margin | 0.858 (0.761–0.964) | 0.918 (0.756–0.999) | 0.332 (0.000–0.997) | 0.667 (0.003–1.000) | 0.256 (0.104–0.435) |
| RF | margin | 0.988 (0.983–0.992) | 0.995 (0.987–1.000) | 0.333 (0.000–0.999) | 0.666 (0.001–1.000) | 0.024 (0.000–0.049) |
| LR | sl_support | 0.861 (0.745–0.977) | 0.906 (0.761–0.997) | 0.000 | 0.677 (0.031–1.000) | 0.224 (0.060–0.325) |
| RF | sl_support | 0.861 (0.745–0.977) | 0.906 (0.761–0.997) | 0.323 (0.000–0.968) | 0.677 (0.031–1.000) | 0.224 (0.060–0.325) |

### What holds and what does not

- **Robust across seeds and splits.** Without rejection, known floods are
  detected (ID recall ≥ 0.998) with at most 0.1% false alerts, even on unseen
  files. The random forest flags held-out floods as attacks (OOD recall ≥ 0.97
  in every run). Logistic regression always detects held-out SYN floods and
  almost never held-out ICMP floods (recall ≤ 0.105).
- **Seed-dependent.** Logistic regression on held-out UDP ranges from 0 to
  0.999 recall depending on the seed, and random-forest margin rejection on
  held-out ICMP from 0 to 0.99. The single-seed statements about these cells in
  the first version of the pilot notes were not robust and have been corrected.
- **Record-level optimism.** It mostly affects rejection, not detection. On
  file-disjoint splits, the ID coverage reached by thresholds frozen at 90% on
  validation spreads from 0.75 to 0.99, ID recall under rejection drops to
  0.75 in the worst seed, and support-based abstention on held-out UDP falls
  from 100% to 3–100%. Validation drawn from other files is a much weaker guide
  to test behaviour than a record-level split suggests.
- **Support-based SL** abstains on every held-out ICMP and SYN row in all runs,
  and on all held-out UDP rows on record-level splits. It also withholds 6–49%
  of benign test rows against a 10% validation budget.

## Distance scale

**Decisions do not depend on the scale.** With a fixed evidence cap, the SL
rejection score `log W - log N_max + d / scale` is an increasing affine function
of the distance for every positive scale, so a validation-frozen threshold
selects the same rows as distance rejection whatever the scale.
`test_support_rejection_is_invariant_to_distance_scale` checks this for scales
from 0.02 to 10,000. On the real data, rerunning all 18 runs with a different
scale rule changed **0 of 1,287,320 decisions** and left every `metrics.json`
byte-identical.

**The scale decides whether the opinions say anything.** With the median of
validation kth-neighbor distances, the scale was 0.02–0.07 on record-level
splits: two thirds of validation rows are highly repetitive flood rows with
tiny distances. Benign rows sit far from that scale, so `u ≥ 0.99` for 90–94%
of benign test rows (median `u` = 1.0), and their opinions were vacuous.

**Decision.** The run now sets the scale at the validation quantile matching
the coverage target (`SUPPORT_SCALE_QUANTILE = 0.9`, nearest rank). A row at the
acceptance boundary of the support policy then has support `exp(-1)`, and
`u ≈ 0.35` with `N_max = 10`, `W = 2`. The scale becomes 2.2–2.5 on record-level
splits and 2.5–6.0 on file-disjoint splits. Benign test rows with `u ≥ 0.99`
drop to at most 1% (median `u` ≈ 0.27). Held-out ICMP and SYN rows stay vacuous
(`u` ≈ 1), and held-out UDP rows get a median `u` of 0.45.
`NeighborSupport.calibrate_scale` keeps the median as its default.

## Commands

```powershell
.\.venv\Scripts\python.exe examples/review_pilot.py labels --output artifacts/pilot-review/labels.json
.\.venv\Scripts\python.exe examples/public_pilot.py --held-out UDP --split file-disjoint --seed 43 --output artifacts/review/file-disjoint-43-udp
.\.venv\Scripts\python.exe examples/review_pilot.py splits artifacts/review/file-disjoint-43-udp --output artifacts/pilot-review/splits.json
.\.venv\Scripts\python.exe examples/review_pilot.py summary artifacts/review/file-disjoint-43-udp --output artifacts/pilot-review/summary.json
```

The 18 runs use every combination of `--held-out ICMP|SYN|UDP`,
`--split feature-hash|file-disjoint` and `--seed 42|43|44`. `splits` and
`summary` accept several run directories at once.

## Remaining limits

- No capture-level split: the release gives no capture groups, and shared
  vectors link files of the same category.
- Three seeds on 1,000 rows per file show variability but do not bound it.
- Labels are consistent with folders at file level; individual rows inside a
  flood file could still be background traffic.
- This review was not independent of the author of the pilot.
