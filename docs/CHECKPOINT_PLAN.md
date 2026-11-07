# Checkpoint plan

## By Monday 9 November

Run one small end-to-end CPU experiment, then rehearse the 10-minute checkpoint. Start the data fixture, SL invariants, and metric tests in parallel. Agree on the contracts below before integrating models and replay. Responsibilities are proposed.

| Package | Proposed lead | Acceptance check |
| --- | --- | --- |
| A. Data and splits | Robin | Deterministic synthetic fixture and schema contract. Audit an official CSV batch if obtainable. Produce the manifest and tests for group/hash overlap and held-out subtype leakage |
| B. Subjective Logic | Keyne | Test binomial opinions and support-based evidence. Integrate SL and the baseline outputs into the first reproducible ID/OOD run |
| C. Fit and evaluate | Vignesh | Train logistic regression and a small random forest. Freeze calibration and thresholds, test abstention metrics, and produce prediction and evaluation artifacts for Keyne to integrate with SL |
| D. Packaging and replay | Arthur | Verify a clean install and test run. Replay real pipeline outputs in a CLI with provenance, scores, opinions, decisions and abstentions. Prepare and rehearse the checkpoint deck |

Use `record_id`, numeric features, and separate label/subtype/group metadata at the data boundary. Store `record_id`, split, score, opinion, and decision in prediction output. The evaluator joins truth by ID. The CLI reads the same outputs used for metrics and fails if required provenance is missing.

**Release gate.** A fresh clone can run the synthetic fixture from data through decisions and metrics with tests. If a suitable public pilot batch is unavailable, label the run `synthetic_smoke_test` and mark every public-dataset metric **not yet measured**. UI and fusion are follow-ups after the CLI works.

**Oral, 10 minutes.** Question and hypothesis (1 min), split and leakage controls (2 min), evidence and abstention (2 min), offline demo (3 min), actual results or smoke scope and limitations (2 min). Update the proposal material with the status as rehearsed.

## By 23 November

- 10–15 November: audit a public pilot, freeze a multi-subtype evaluation, and produce matched comparisons and support ablations.
- 16–20 November: analyze failures and build figures from recorded runs. Add a thin local interface if it shares the tested CLI pipeline.
- 21–22 November: freeze, reproduce in a clean environment, and rehearse offline. Final format is 7 minutes of presentation, 5 minutes of demo, and 5 minutes of Q&A.

For an agent handoff, provide one package, its target paths, input/output contract and acceptance check. Require exact commands and logs. Integrate changes after review on one branch per package.
