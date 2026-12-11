# Frozen forest, external transfer and review workload

All three studies run offline on public, previously recorded traffic. The
JSON files store aggregate results. Source CSVs, row identifiers and detector
weights remain local. The commands below use Python 3.12 and the project
experiment dependencies. Use the [68-file pilot instructions](../../EXPANDED_PILOT.md)
to prepare `data/raw/pilot_sources_observed.json` and the source CSVs.

## Frozen-forest ablation

[Ablation results](ablation.json) cover three target subtypes and seeds
42–44, with 1,000 samples per source file. The pair uses the existing
file-disjoint split builder and its exact-twin checks. In each pair we fit
one forest and sigmoid calibrator with the target absent. The attack threshold
and the standardization fitted on original training rows remain frozen.
Both reference sets have equal class counts. The exposed reference replaces
up to a quarter of the training attack rows with examples from target
files outside the target test. The same validation rows set each reference's
fifth-neighbor cutoff, including the entire boundary tie to reach 90%
coverage. A distance cutoff ranks rows equivalently to the Subjective Logic
rejection score for positive fixed scale and evidence prior.

## Transfer to CICIoMT2024

[Transfer results](transfer.json) compare the source ID and UDP tests to
an external test on [CICIoMT2024 Wi-Fi/MQTT](https://www.unb.ca/cic/datasets/iomt-dataset-2024.html)
from a different laboratory testbed. Cite [Dadkhah et al.](https://doi.org/10.1016/j.iot.2024.101351).
Download the zip containing `CIC_IoMT_2024_WiFi_MQTT_test.csv` from the
[Kaggle mirror](https://www.kaggle.com/datasets/limamateus/cic-iomt-2024-wifi-mqtt).
The individual-file download returns a ZIP with one CSV instead of the complete
four-file mirror archive. The measured ZIP passed the member CRC check.

The script uses 13 features, the same order in both corpora. It maps
`Duration` to `Time_To_Live` and excludes fields sensitive to extraction
definitions, including IAT, Number, total byte sum and rates. See the
[published feature audit](https://doi.org/10.1007/s43926-026-00582-6).
It rebuilds the file-disjoint source split and excludes exact cross-partition
twins after selecting the shared columns. An external transfer cannot check
the parent sessions of the source files. Use the external results as a test
of a source-trained reduced-input detector in a different lab and extraction
domain.

The 2024 data enters test only. We take a uniform, deterministic reservoir
sample of up to 10,000 windows per original label. The ICMP and UDP evaluations
pool two publisher test labels each and also report them individually.
Every test reuses the same 10,000 sampled benign windows. The `novel`
results restrict each class to vectors absent from source train, calibration
and validation. Counts describe benchmark batches and sample weights.
Windows from one scenario can be dependent.

The mirrored test file has 1,614,182 rows across 21 publisher labels,
matching the published inventory. Three seeds use the same 60,000 external
windows. The saved runs reused the exact 68,000 source sample IDs from
each seed's verified manifest and refit every evaluated forest. The
manifest digests are recorded in both JSON files. The commands below
regenerate those source samples directly from the verified CSVs.

## Review with one analyst

[Review results](review-capacity.json) verify the published 136,000-sample
UDP run, including its frozen policy hash and recalculated metrics. The
three caps are 240, 480 and 960 lines, corresponding to eight hours at
120, 60 or 30 seconds of uninterrupted work per line. Read the same used
slots for each rejection policy in `policies`, and each policy at the
requested cap in `policies_at_requested_cap`. The latter allows shorter
queues to run out. Labels are read after ranking by the frozen attack
probability. The JSON contains the tie sensitivity and random-review
reference.

For each policy, add the withheld correct alerts selected for review to
the already issued correct alerts for the ceiling on recovered forest
alerts. Multiply the selected withheld correct alerts by an assumed
reviewer sensitivity to compute an expected count under that assumption.
The result depends on queue composition as well as reviewer performance.
At 60 seconds per row, the support queue in the main UDP test takes about
710 staff-hours to clear, including about ten hours of benign reviews.
At 480 slots in the known-traffic test, 291 of the 480 support reviews are
benign. For an hourly staff cost \(C\), the labor cost under these
assumptions is \(C\) times the staff-hours used. Capture files have no
verified case or incident IDs, and this batch cannot determine queue delay.

To measure actual performance, replay alerts grouped into time-bounded
cases with the context that an analyst would have at arrival. Blind reviewers
to corpus labels and policy identity, assign queues in a counterbalanced
order, and restrict each session to the same time budget. Record the time
to disposition, true escalations, false escalations, unfinished cases and
agreement. The experimental unit for that study would be the case.

## Commands

```powershell
New-Item -ItemType Directory -Path artifacts -Force | Out-Null
python examples/check_followup.py ablation data/raw artifacts/ablation.json
python examples/check_followup.py transfer data/raw artifacts/transfer.json --external-zip artifacts/ciciomt2024-test.zip
python examples/compare_abstention_review.py artifacts/expanded-udp-file-42 --slots 240 --slots 480 --slots 960 --output artifacts/review-capacity.json
```

Use the large 68-file, seed-42, 2,000-rows-per-file `cdist` export for the
review command. Preserve the original run artifacts when reproducing it.
