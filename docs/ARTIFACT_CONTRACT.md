# Run artifact contract

The synthetic example uses
the shared data fixture and emits `split_manifest.json` with a digest linked
from the run manifest. It retains `split_ids` for compatibility and includes
per-record label/subtype/group/source metadata in the split manifest. Replay
validates that linkage and the declared evaluation IDs before display.
It exports one row per `(model, policy, evaluation, record_id)` for the five
policies below, and `metrics.json` is produced by the shared evaluator
`ushield.evaluation` from those rows. `python -m ushield.evaluation <run>`
recomputes it. Linked single-policy smoke runs use
`python -m ushield.evaluation <run> --legacy-smoke` to verify their original
aggregate metrics. Unlinked smoke runs can still be opened by the replay.

## Inputs and partitions

Generate new runs from a Git checkout. The run manifest records its revision and working tree status. Replay and evaluation read existing artifacts from any directory.

Each row has a stable `record_id`, a finite numeric vector in a declared feature order, a binary label (`0` benign, `1` DDoS), and subtype and provenance metadata. For public inputs, derive identifiers from the source file digest and physical record position so they are independent of checkout paths. Record the original relative file path, SHA-256, verified label mapping and evidence for any capture grouping. IDs, labels, subtypes, source names and groups stay outside the feature matrix.

Partition names are `train`, `calibration`, `validation`, `id_test` and `ood_attack`. Known-class fitting stages require both classes. Every record of the held-out subtype is either in `ood_attack` or explicitly excluded. Resolve identical feature vectors before fitting. Keep a duplicate group in one partition, exclude known rows matching held-out features, and report conflicts and exclusions. Preserve known capture groups where verified. A file name alone cannot establish independence. A deliberately chosen record-level pilot must group exact feature vectors and state that rows may still be dependent.

Define `id` evaluation as `id_test` and `ood` evaluation as `ood_attack` plus the benign rows from `id_test`. The reused benign rows are intentional. Each comparison within one evaluation uses identical record IDs.

Paired training runs record `paired_arm` and `paired_plan_sha256` in each arm’s manifest. Keep `plan.json` in the directory that contains the two arm directories. Replay and evaluation verify its digest and shared calibration, validation and test membership. The exposed arm allows exactly the target training IDs added by the plan, with the same training size and class budget. The paired `ood` label denotes the common target test for both arms.

## Files and validation

| File | Required information |
| --- | --- |
| `split_manifest.json` | Schema version, mode, source files and checksums or synthetic generator settings, ordered feature schema, seed, group strategy, held-out subtype, membership, counts by class/subtype and exclusions with reasons |
| `manifest.json` | Schema version, data mode (`synthetic_smoke_test` or `measured_public_dataset`), split manifest digest, code SHA, environment, classifier and calibrator settings, evidence settings, thresholds, validation targets, actual validation coverage, tie rule and paired benign reference |
| `predictions.csv` | One row per `(model, policy, evaluation, record_id)`. Binary truth, subtype, calibrated attack probability, decision (`BENIGN`, `ATTACK` or `ABSTAIN`), and support and opinion fields when the policy uses them. Include projected probability separately from classifier probability |
| `metrics.json` | Per model, policy and evaluation, include counts for total, accepted, accepted errors, benign, attacks, false alerts, detected attacks and abstentions by class. Include rates, with `null` and a reason for zero denominators |

Use `artifacts/<run_id>/` for local outputs. Exporters must reject duplicate keys, unknown IDs, non-finite scores, probability values outside `[0,1]` and invalid opinion masses. Evaluators recompute metrics from predictions. Replay requires a manifest and reads the same predictions. Synthetic replay must display its mode. All replay is offline. If genuine chronology cannot be verified, any record order shown is replay order.

For a linked policy run, `python -m ushield.evaluation` verifies that every declared model and policy covers the full ID and OOD selections in the split manifest. It rejects duplicated columns, malformed rows and conflicting subtype metadata. These checks apply even if `metrics.json` is absent.

## Policy comparisons

Fit preprocessing, classifier and support reference on train. Fit the probability calibrator on calibration. Choose the operating threshold, support scale and rejection cutoffs using known validation or predeclare them. Record every choice before evaluating test. For rejection, use a common validation coverage target (90% for the smoke run). Accept the entire boundary tie and record achieved coverage. If the fixed-evidence control has one constant uncertainty, report the tie explicitly.

Compare no rejection, classifier margin rejection, fixed-evidence SL, and support-based SL with the same calibrated score and binary decision. The exported policy names are `no_rejection`, `margin`, `sl_fixed_evidence`, `sl_support` and `support_distance`. A direct distance rejection policy is an equivalence check for support-based uncertainty under the current mapping. Changing the decision to use the projected probability is a separate comparison. Report test coverage and selective risk, false-positive rate over all benign rows, recall over all attacks, and class-wise abstention. Use curves from the frozen scores to compare at shared descriptive coverage, without tuning test thresholds for deployment.
