# Validation budgets for support rejection

`--support-budget ALERT_PCT BENIGN_PCT` adds `sl_support_budget` to the existing policy suite. It shares the forest score, binary verdict, support ranking and opinion mapping with `sl_support`. It changes the rejection cutoff.

The validation constraints apply to two populations. The first is attacks correctly flagged by the binary model. The second is all benign validation rows. For each population, multiply its count by the given percentage and round down to obtain the maximum withheld count. The cutoff is the smallest observed score that satisfies both constraints. It accepts the entire boundary tie. A missing validation denominator prevents fitting that policy.

```text
python examples/synthetic_pipeline.py --support-budget 2 10 --output artifacts/support-budget-smoke
python -m ushield.evaluation artifacts/support-budget-smoke
```

The optional policy writes the requested caps, eligible validation counts and withheld counts to the frozen manifest. The public pilot accepts the same option. Start with a predeclared combination of caps and compare policies on the same frozen partitions. In the test report, list the realized withheld counts, recall, false alerts, benign abstentions and coverage. The validation constraints describe the fitted operating point. Observed performance on each reserved subtype determines whether those constraints carry over.

The synthetic smoke test verified the extra policy and metric recomputation. The original policy suite produced identical default predictions, split manifest and metrics. A public-data measurement remains to run with the checksummed CSVs.
