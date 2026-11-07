# Project status

Audit on 7 November 2026. The supplied course directory and the U-SHIELD project folder had no Git metadata. The project folder contained a master brief, a six-slide proposal deck dated 26 October, and a reference document. The project folder contained no implementation, scripts, tests, dataset, or run artifacts. The original materials were left in place and a separate working tree was created.

## Available

- Project proposal, course requirements and an initial research protocol.
- Private GitHub repository, contribution rules, data acquisition notes, and a prioritized checkpoint plan.

## Pending

- Installable CPU prototype, synthetic fixture, anti-leakage tests, and a clean-install smoke run.
- An initial local header and row audit covered two files supplied under `DoS-SYN_Flood/`. Both contain 39 fields per row and lack a label column. The folder name suggests a DoS category outside the binary benign/DDoS target. The pilot still needs verified benign data and at least two DDoS subtypes. Public-dataset performance is **not yet measured**. Split and run manifests are pending.
- Checkpoint deck and rehearsal. The October deck covers the proposal. Monday requires a 10-minute presentation with a minimal runnable system.

## Decisions

| Decision | Reason and impact |
| --- | --- |
| Choose the exact CSV release and withheld subtype after schema and label-count audit | Determines whether the pilot has sufficient benign and attack records and whether a credible capture-based split exists |
| Freeze coverage target and false-alert budget before opening test results | Controls comparisons and separates a validation target from realized test performance |
| Confirm roster, GitHub accounts and code licensing | The proposal cover and master brief list different team sizes. Confirm presentation credits and private-repository access before sharing. Choose a project license before any external reuse |
