# Integration plan

## Checkpoint on Monday 9 November

Demonstrate one offline CPU run from a clean installation. Show where data came from, how the held-out subtype was isolated, and what happens when the detector abstains. The synthetic run is the fallback if public-data provenance or splits are still under review.

| Order | Lead | Work package | Acceptance |
| --- | --- | --- | --- |
| 1 | Keyne | Establish the opinion/support component and synthetic smoke example on `main` | PRs #1 and #2 must pass their Python 3.12 and 3.15 checks. The example must run from a clean installation and export its manifest, predictions and metrics |
| 2 | Robin | Build the loader and split manifest in `src/ushield/data/` | Generate a fixture without external files. Reject group overlap, cross-partition feature twins and any held-out subtype in a fitting partition. Document the exact inputs and exclusions for the public pilot |
| 2 | Vignesh | Implement calibrated baselines and policy evaluation under `src/ushield/evaluation/` | Use the same records and model scores for all rejection policies. Assert the denominator and tie behavior with hand-computable examples. Return metrics that can be recomputed from exported predictions |
| 2 | Arthur | Build the offline replay and prepare the checkpoint slides | Read a supplied artifact directory, validate its provenance and present actual decisions and abstentions. Rehearse the deck with the synthetic run |
| 3 | Keyne with the team | Connect the synthetic example to the shared data, evaluator and replay modules | Keep one executable smoke entry point. Run the fixture from a clean checkout, verify the manifest, rerun with the same seed, and replay the generated outputs |
| 4 | Robin and Vignesh | Freeze and run the public pilot if provenance permits | Label independent-capture or exploratory evidence accurately. Record the split policy and thresholds before evaluating. Keep public performance `not yet measured` until a run passes those gates |

The work packages in step 2 can proceed in parallel using the [artifact contract](ARTIFACT_CONTRACT.md). The proposed paths define ownership for new code. Reuse equivalent modules if a teammate has already published them. The synthetic pipeline supplies an end-to-end example with its own fixture and evaluator. Adapt it as the integration entry point as those components land.

**Demo gate.** A clean clone installs and runs the fixture on CPU. One command creates the artifact directory, and the replay uses that directory directly. The manifest identifies the source, mode, seed, commit, partitions and frozen settings. A second run reproduces the split and predictions in the same environment. Display a missing or undefined metric explicitly. Show one accepted decision and one abstention with their scores and opinion masses.

**Oral, 10 minutes.** Research question (1 min), leakage controls (2 min), evidence and abstention (2 min), offline replay (3 min), measured results or synthetic scope and limitations (2 min).

## By 23 November

- 10–15 November: verify provenance, freeze one public pilot, and run paired ID/OOD comparisons for each feasible held-out subtype. Record support and margin controls. Treat a record-level split as exploratory.
- 16–20 November: analyze failures and produce figures from committed code and traceable run artifacts. Prioritize risk–coverage and a paired ID/OOD table with class counts. Add a local interface only if the replay benefits from it.
- 21–22 November: freeze, reproduce from a clean environment, and rehearse offline. Final format is 7 minutes of presentation, 5 minutes of demo and 5 minutes of Q&A.

## Handoff for a focused Codex task

Give each agent one work package and the contract. Ask it to inspect current branches first, change only its component, use synthetic inputs for tests, and return its branch, changed paths, exact commands and test results. Run unit tests locally before opening a PR. CI runs automatically on PR opening, reopening or readiness and when `main` changes. After later PR commits, verify the final head with a manual run once the workflow is present on `main`.

| Package | Copyable task |
| --- | --- |
| Data | Implement the loader and split checks. Use a small fixture with an exact duplicate, an invalid row, and a held-out subtype. Test that these cases are handled as specified in the contract. Return a split manifest and example command |
| Evaluation | Implement the fixed-decision policy comparison and metrics. Use identical test rows and scores. Test zero coverage, missing classes and score ties. Return a table by evaluation set and policy |
| Replay | Read an existing run directory. Show its mode, model, decision, probability and opinion masses. Test missing fields and ensure no retraining or network activity. Return one offline replay command |
| Integration | Replace duplicated fixture and metric logic in the example with shared modules as they land. Verify one clean run and a reproducibility rerun. Report any contract differences before changing producer or consumer interfaces |
