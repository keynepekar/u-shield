# Data

## Current data workflow

The final report uses recorded CICIoT2023 features from the checked CSV archive. The 16-file ICMP reference supplies the overview replay examples. The 68-file file-disjoint analysis supplies the main result and checks across ICMP, SYN and UDP.

1. Obtain the CSV archive through the [UNB/CIC dataset page](https://www.unb.ca/cic/datasets/iotdataset-2023.html).
2. Follow the [68-file reproduction guide](../docs/EXPANDED_PILOT.md#reproduce-the-large-udp-result) to verify and extract the expected files and rerun the result with compiled exact support.
3. Use the [run register](../docs/experiments/cpu-closeout-2026-11-20/CLOSEOUT.md) for archived settings and measured outputs.

Folder names supply labels, corroborated by protocol indicator checks. Files are disjoint in the primary evaluation. Independent capture sessions remain unverified.

## Historical acquisition notes

The following entries record the progression from candidate files to the first label checks. They describe the state at the time of each audit.

The candidate source is [CICIoT2023 at UNB/CIC](https://www.unb.ca/cic/datasets/iotdataset-2023.html). Follow its download link and use the CSV distribution. Two additional files under `DoS-SYN_Flood/` can inform loader development and are outside the benign/DDoS target. The three files below were audited locally on 7 November 2026. Each has the same 39-column header and no label column. Folder names provide candidate labels, pending source verification. Each category currently has one file. A split across independent captures has yet to be established.

| Folder and filename | Rows | Invalid rows | Exact repeat rows | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `Benign_Final/BenignTraffic.pcap.csv` | 362361 | 19 | 1496 | `f0ee40b64ac395ecf3ce7cff7580343718554985a68ec6f07d7276d8f31b9ee6` |
| `DDoS-ICMP_Flood/DDoS-ICMP_Flood.pcap.csv` | 268010 | 3 | 135138 | `641a73fa306b129b6b5f5669b84e737bea15243bb3996c37d56248698a4d4cf4` |
| `DDoS-SYN_Flood/DDoS-SYN_Flood.pcap.csv` | 266024 | 5 | 89936 | `d91942c579cc1a7632ee2d64ae87bab44bfb4eca02467f612763d7a40f3b9ff3` |

Invalid rows have a field that is non-numeric or non-finite. Exact repeats count valid rows beyond the first occurrence of each numeric feature vector within a file. No identical numeric feature vectors were found across the three files in this audit. Independence across captures requires separate evidence. Performance measurement was still pending at this checkpoint.

After obtaining access, save a bounded, documented CSV subset under `data/raw/`. Record the source URL, archive and member names, retrieval date, applicable dataset terms, SHA-256 hashes, and sampling procedure. In PowerShell, `Get-FileHash -Algorithm SHA256 -LiteralPath <file>` computes a file hash. Audit the header, exact label values, counts, missing/invalid values, timestamp semantics, capture provenance and duplicates before fixing the split. The paper documents its feature extraction and experimental removal of the timestamp. Inspect the downloaded version directly.

Keep raw files local. Check the dataset's own terms before redistributing anything. The article's CC BY 4.0 license applies to the article.

Use a separately generated and labeled `synthetic_smoke_test` fixture for integration and invariants. Values computed on it describe only the synthetic run.

## Expanded local pilot audit — 7 November 2026

The earlier three-file inventory above is historical. The bounded local pilot
now audits the unnumbered and parts 1, 2 and 3 files in each of four folders:
16 CSVs, 39 identically ordered numeric feature columns, no label column,
4,297,179 rows before exclusions. See [reproducible commands and split
policy](../docs/DATA_PIPELINE.md).

| Candidate folder category | Rows | Invalid rows | Within-file repeat rows |
| --- | ---: | ---: | ---: |
| Benign_Final | 1,098,191 | 65 | 2,681 |
| DDoS-ICMP_Flood | 1,062,467 | 8 | 535,796 |
| DDoS-SYN_Flood | 1,070,002 | 21 | 408,109 |
| DDoS-UDP_Flood | 1,066,519 | 16 | 502,927 |
| Total | 4,297,179 | 110 | 1,449,513 |

Among 4,297,069 valid rows there are 2,539,328 distinct numeric feature
vectors and 1,757,741 repetitions globally, including repeats crossing files.
Exactly 24 file pairs share vectors, all within the same candidate category;
no cross-category feature collisions were observed in this selected subset.
Within-file and global repeat counts are different quantities and must not
be added together. Invalid rows are excluded from duplicate counts.

The archive SHA-256 matched
`e211e878d2f39226ea3a854683f91ae6175b628807ee96eeecb7a04a36a28dbd`
before extraction. Member CRCs, sizes and SHA-256 hashes were checked;
an observed source manifest and the full audit remain local and ignored.
The peer `pilot_sources.json` was unavailable, so no comparison against
that manifest is claimed. The archive remains outside the repository.

Folder labels are still candidates pending exact release mapping evidence.
Capture independence is unverified. Current sources therefore refuse
verified-capture splitting, and even an exploratory feature-group split
requires verified labels first. ICMP, SYN and UDP are declared as the three
candidate held-out scenarios before any performance scoring. No public
fitting or performance evaluation occurred; performance measurement was still pending at this checkpoint.

## Peer manifest comparison — 9 November 2026

The archive copied from the peer machine had SHA-256
`e211e878d2f39226ea3a854683f91ae6175b628807ee96eeecb7a04a36a28dbd`.
`prepare-pilot` extracted the 16 members into ignored `data/raw/` (17 files,
including the observed manifest, all confirmed by `git check-ignore`).
Against the peer `pilot_sources.json`, every member path, size, SHA-256 and
label agrees. The full audit reproduced every per-file row, invalid and
within-file repeat count, the 39-column schema, the 24 file pairs with shared
vectors and their shared distinct-vector counts, although the peer used a
BLAKE2b fingerprint and this audit SHA-256. No vector is shared across
candidate labels.

The two manifests name subtypes differently (`DDoS-ICMP_Flood` versus `ICMP`).
This comparison confirms the bytes, not the labels or capture independence:
folder labels remain candidates, the split gates are unchanged and public
performance measurement was still pending at this checkpoint.

## Label consistency check — 9 November 2026

`README_CSV.pdf` in the archive describes a merged layout with a `label`
column and does not document the per-attack folders used here. Folder labels
were instead checked on 1,000 sampled rows per file: ICMP, SYN-flag and UDP
indicator means are 0.997, 0.985 and 0.996 in their own flood folders, below
0.003 in the other flood folders, and at most 0.146 in benign. The
[exploratory pilot](../docs/PUBLIC_PILOT.md) records this as its label
evidence. Capture independence remains unverified.
