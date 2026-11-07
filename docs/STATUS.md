# Project status

Audit on 7 November 2026. The supplied course directory and the U-SHIELD project folder had no Git metadata. The project folder contained a master brief, a six-slide proposal deck dated 26 October, and a reference document. The project folder contained no implementation, scripts, tests, dataset, or run artifacts. The original materials were left in place and a separate working tree was created.

## Available

- Project proposal, course requirements and an initial research protocol.
- Private GitHub repository, contribution rules, data acquisition notes, and a prioritized checkpoint plan.

## Pending

- Installable CPU prototype, synthetic fixture, anti-leakage tests, and a clean-install smoke run.
- CICIoT2023 CSV files and schema audit. The official download link led to a form showing a server error during inspection. Public-dataset benchmark, split manifest, and run manifests are **not yet measured / generated**.
- Checkpoint deck and rehearsal. The October deck covers the proposal. Monday requires a 10-minute presentation with a minimal runnable system.

## Decisions

| Decision | Reason and impact |
| --- | --- |
| Choose the exact CSV release and withheld subtype after schema and label-count audit | Determines whether the pilot has sufficient benign and attack records and whether a credible capture-based split exists |
| Freeze coverage target and false-alert budget before opening test results | Controls comparisons and separates a validation target from realized test performance |
| Confirm roster, GitHub accounts and code licensing | The proposal cover and master brief list different team sizes. Confirm presentation credits and private-repository access before sharing. Choose a project license before any external reuse |
