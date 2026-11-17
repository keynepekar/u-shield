# CICIoT2023 ZIP inventory

Run from the repository root, choosing a new output file:

```powershell
py -3.15 examples/inventory_zip.py "C:/Users/keyne/Downloads/CSV.zip" --output artifacts/zip-inventory.json
```

Create the output parent directory first. The script reads the ZIP directory and computes the archive SHA-256. The JSON records each CSV path, folder, compressed and uncompressed sizes, and CRC-32 from the ZIP directory. It does not extract files. It refuses duplicate CSV member names and existing output paths.

On the locally available ZIP, Python 3.15.2 returned 309 CSV members and SHA-256 e211e878d2f39226ea3a854683f91ae6175b628807ee96eeecb7a04a36a28dbd. Four files are under Benign_Final. The twelve DDoS folders contain 176 CSV files. ICMP, SYN and UDP Flood account for 27, 16 and 21 files respectively.

This inventory is a starting point for selecting data. It does not validate member bytes, CSV schemas, per-row labels, duplicate feature vectors, or capture independence. Archive CRC values are recorded metadata. Before training or evaluation, audit the selected members and build checked split manifests. Keep the inventory and raw data local unless their sharing terms and content have been reviewed.
