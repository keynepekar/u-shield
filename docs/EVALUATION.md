# Baselines, rejection policies and metrics

The shared package is `ushield.evaluation`. `metrics`, `policies` and
`evaluate` use the standard library only; `ushield.evaluation.baselines` and
`ushield.evaluation.run` need the `smoke` extra (scikit-learn).
`run.run_policies` is the single run entry point used by both the synthetic
example and the [public pilot](PUBLIC_PILOT.md).

## Fitting order

1. `baselines.fit_calibrated` fits logistic regression (with a `StandardScaler`)
   or a 50-tree random forest on `train` only, then a sigmoid calibrator on
   `calibration` through a `FrozenEstimator`; the base model is never refitted.
2. `policies.select_attack_threshold` fixes the operating threshold on known
   `validation` rows: it maximizes balanced accuracy over 0.5 and midpoints of
   distinct validation probabilities, then prefers the candidate closest to
   0.5, then the lower one. Decision: `ATTACK` if `p >= threshold`.
3. `policies.fit_rejection_threshold` fixes each rejection cutoff on the same
   validation rows for a common coverage target (90% for the smoke run). Rows
   are accepted when `rejection_score <= threshold`; the whole boundary tie is
   accepted and the achieved coverage and tie size are recorded.
4. All thresholds are written to `manifest.json` under `frozen_policies`, with
   `frozen_policies_sha256`, before any test row is scored. The held-out
   subtype never enters steps 1–3.

## Policies

Every policy uses the same calibrated probability and the same binary
decision; a policy only withholds rows. Larger rejection scores are withheld
first.

| Policy | Rejection score | Exported opinion |
| --- | --- | --- |
| `no_rejection` | none | no |
| `margin` | `-abs(p - attack_threshold)` | no |
| `sl_fixed_evidence` | `log(u / (1-u)) = log W - log N`, fixed `N` | yes |
| `sl_support` | `log W - (log N_max - d / scale)` | yes |
| `support_distance` | kth-neighbor distance to train | no |

The SL policies rank on the log-odds of the uncertainty mass `u = W / (N + W)`,
a strictly increasing function of `u`, so they select the same rows as a
threshold on exact `u`. Two floating-point failures made ranking on `u` itself
unsafe:

- through `opinion_from_probability`, `u` differs by a few ulps between
  probabilities (`N·p + N·(1-p)` is not always `N`), splitting a fixed tie;
- with support evidence `N = N_max·exp(-d / scale)`, `u` rounds to exactly 1.0
  once `d / scale` reaches a few dozen. On the public pilot the first scale
  rule gave 0.02–0.07, so hundreds of validation rows shared `u = 1.0`, the
  whole-tie rule accepted all of them, and `sl_support` diverged from
  `support_distance`.

The log-odds is computed from the distance (`log N = log N_max - d / scale`) and
never saturates. The exported masses still come from `opinion_from_probability`.
With a fixed `N` the score is one constant tie, so the control accepts
everything; the tie size is recorded. `support_distance` is the equivalence
check for `sl_support`; each run records `equivalence_check` in its manifest.

The support scale is the validation kth-neighbor distance at the quantile of
the coverage target (`SUPPORT_SCALE_QUANTILE = 0.9`, recorded as
`support_scale_rule`). The scale never changes a rejection decision, because
the SL score is affine in distance; it only sets the opinion masses. The
validation median made most benign opinions vacuous on the public pilot, as
described in the [review](PILOT_REVIEW.md#distance-scale).

## Prediction rows and metrics

`predictions.csv` has one row per `(model, policy, evaluation, record_id)`
with `split` (the record's partition: `id_test` or `ood_attack`), `truth`,
`subtype`, `probability`, `attack_threshold`, `base_decision`,
`rejection_score`, `decision`, plus `support`/`distance` and opinion masses
when the policy uses them (empty otherwise).

`evaluate.evaluate_predictions` joins truth by `record_id` from the split
manifest. It rejects duplicate keys, unknown IDs, IDs outside the declared
evaluation, disagreeing truth or `split`, missing fields, non-finite or out-of-range
probabilities, and any policy whose record IDs or probabilities differ from
another policy of the same model and evaluation.

`metrics.selective_metrics` returns counts (`total`, `benign`, `attacks`,
`accepted`, `abstained`, `accepted_errors`, `false_alerts`, `missed_attacks`,
`detected_attacks`, `benign_abstentions`, `attack_abstentions`) and rates:

| Rate | Numerator / denominator |
| --- | --- |
| `coverage` | accepted / total |
| `selective_risk` | accepted errors / accepted |
| `benign_fpr` | false alerts / all benign |
| `attack_recall` | detected attacks / all attacks |
| `benign_abstention_rate`, `attack_abstention_rate` | abstentions / class total |

A zero denominator gives `null` and a reason in `undefined`. `metrics.json`
is `{"schema_version", "data_mode", "source", "results": {model: {policy:
{evaluation: metrics}}}}`. `metrics.risk_coverage_curve` gives descriptive
points from frozen decisions; it must not be used to pick test thresholds.

## Commands

```powershell
.\.venv\Scripts\python.exe examples/synthetic_pipeline.py --output artifacts/eval-smoke
.\.venv\Scripts\python.exe -m ushield.evaluation artifacts/eval-smoke --curves artifacts/eval-smoke-curves.csv
.\.venv\Scripts\python.exe -m ushield.replay artifacts/eval-smoke --evaluation ood --decision ABSTAIN --limit 2
```

## Not yet done

- Decisions from the SL projected probability as a separate comparison.
- A capture-level public split: capture groups are unverified, so the
  [public pilot](PUBLIC_PILOT.md) is record-level and exploratory.
- On the 8-row synthetic validation partition, the 90% target requires every
  row, so all validation coverages are 1.0; this says nothing about public data.

## Handoff to integration

Branch `eval/baselines-and-metrics`; the run manifest records the exact commit.
Synthetic mode: `synthetic_smoke_test`; the public pilot is documented in
[its own page](PUBLIC_PILOT.md). Commands actually run on 9 November (Windows,
Python 3.12.10, scikit-learn 1.9.1):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe examples/synthetic_pipeline.py --output artifacts/eval-smoke
.\.venv\Scripts\python.exe -m ushield.evaluation artifacts/eval-smoke --curves artifacts/eval-smoke-curves.csv
.\.venv\Scripts\python.exe -m ushield.replay artifacts/eval-smoke --evaluation ood --decision ABSTAIN --limit 2
```

Outputs: 380 prediction rows, `metrics.json` identical to the recomputation,
replay with `split_integrity=verified`. Artifact format: the run directory of
the [contract](ARTIFACT_CONTRACT.md) plus the prediction columns and
`metrics.json` layout above; thresholds are in `manifest.json` under
`frozen_policies`.

To review with the team:

- Field names: `split`, `truth`, `probability`, `decision`, `policy`, `evaluation`.
- Subtype names: `pilot_sources.json` uses folder names (`DDoS-ICMP_Flood`),
  `ushield.data.audit` and the pilot use `ICMP`/`SYN`/`UDP`.
- SL ranking uses the log-odds of `u`, and the support scale is the validation
  90th percentile (see Policies and the [review](PILOT_REVIEW.md)).
