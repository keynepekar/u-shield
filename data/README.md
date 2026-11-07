# Data

The candidate source is [CICIoT2023 at UNB/CIC](https://www.unb.ca/cic/datasets/iotdataset-2023.html). Follow its download link and use the CSV distribution. Two local CSVs supplied under `DoS-SYN_Flood/` have matching 39-column headers and no label column. They can inform loader development. For the pilot, obtain benign data and at least two distinct DDoS subtypes. Keep the original folder and capture filenames. Derive labels from the original directory only after verifying the mapping against the source.

After obtaining access, save a bounded, documented CSV subset under `data/raw/`. Record the source URL, archive and member names, retrieval date, applicable dataset terms, SHA-256 hashes, and sampling procedure. In PowerShell, `Get-FileHash -Algorithm SHA256 -LiteralPath <file>` computes a file hash. Audit the header, exact label values, counts, missing/invalid values, timestamp semantics, capture provenance and duplicates before fixing the split. The paper documents its feature extraction and experimental removal of the timestamp. Inspect the downloaded version directly.

Keep raw files local. Check the dataset's own terms before redistributing anything. The article's CC BY 4.0 license applies to the article.

Use a separately generated and labeled `synthetic_smoke_test` fixture for integration and invariants. Values computed on it describe only the synthetic run.
