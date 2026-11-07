# Data

The candidate source is [CICIoT2023 at UNB/CIC](https://www.unb.ca/cic/datasets/iotdataset-2023.html). Follow its download link and use the CSV distribution. Two additional files under `DoS-SYN_Flood/` can inform loader development and are outside the benign/DDoS target. The three files below were audited locally on 7 November 2026. Each has the same 39-column header and no label column. Folder names provide candidate labels, pending source verification. Each category currently has one file. A split across independent captures has yet to be established.

| Folder and filename | Rows | Invalid rows | Exact repeat rows | SHA-256 |
| --- | ---: | ---: | ---: | --- |
| `Benign_Final/BenignTraffic.pcap.csv` | 362361 | 19 | 1496 | `f0ee40b64ac395ecf3ce7cff7580343718554985a68ec6f07d7276d8f31b9ee6` |
| `DDoS-ICMP_Flood/DDoS-ICMP_Flood.pcap.csv` | 268010 | 3 | 135138 | `641a73fa306b129b6b5f5669b84e737bea15243bb3996c37d56248698a4d4cf4` |
| `DDoS-SYN_Flood/DDoS-SYN_Flood.pcap.csv` | 266024 | 5 | 89936 | `d91942c579cc1a7632ee2d64ae87bab44bfb4eca02467f612763d7a40f3b9ff3` |

Invalid rows have a field that is non-numeric or non-finite. Exact repeats count valid rows beyond the first occurrence of each numeric feature vector within a file. No identical numeric feature vectors were found across the three files in this audit. Independence across captures requires separate evidence. Public benchmark performance remains **not yet measured**.

After obtaining access, save a bounded, documented CSV subset under `data/raw/`. Record the source URL, archive and member names, retrieval date, applicable dataset terms, SHA-256 hashes, and sampling procedure. In PowerShell, `Get-FileHash -Algorithm SHA256 -LiteralPath <file>` computes a file hash. Audit the header, exact label values, counts, missing/invalid values, timestamp semantics, capture provenance and duplicates before fixing the split. The paper documents its feature extraction and experimental removal of the timestamp. Inspect the downloaded version directly.

Keep raw files local. Check the dataset's own terms before redistributing anything. The article's CC BY 4.0 license applies to the article.

Use a separately generated and labeled `synthetic_smoke_test` fixture for integration and invariants. Values computed on it describe only the synthetic run.
