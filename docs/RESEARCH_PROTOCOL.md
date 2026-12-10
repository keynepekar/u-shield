# Research protocol

## Question and scope

For tabular IoT traffic records, does a measure of training-data support improve selective benign/DDoS decisions when a whole DDoS subtype is held out? An attack subtype shift is the test scenario. The prototype evaluates recorded data offline.

## Evaluation flow

```mermaid
flowchart TD
    A[Audited input and provenance] --> B[Freeze groups and held-out subtype]
    B --> T[Train known classes]
    B --> C[Calibration known classes]
    B --> V[Validation known classes]
    B --> I[ID test]
    B --> O[Held-out subtype test]
    T --> M[Fit transforms, classifier and support reference]
    C --> P[Fit probability calibrator]
    V --> S[Fix support scale and decision thresholds]
    M --> F[Freeze model and policy]
    P --> F
    S --> F
    F --> I
    F --> O
    I --> R[Separate ID and OOD evaluation]
    O --> R
```

## Partition and leakage checks

1. Audit the source, CSV headers, observed labels, counts, invalid values, provenance, and exact feature-vector collisions before modeling. Define and hash a canonical feature schema. Retain only verified benign and DDoS labels for the binary target. Keep labels and provenance out of model inputs.
2. Choose a held-out subtype using label availability and scenario diversity before scoring. Assign its rows to OOD test only. Prefer documented capture or campaign groups. Remove cross-partition feature collisions under a written policy that never puts a held-out row or its feature twin in fit. Record exclusions and fail if the remaining partitions lack required classes.
3. Separate the remaining known rows into train, calibration, validation, and ID test with a fixed seed and disjoint groups. If capture metadata is unavailable, group exact feature hashes and report a weak record-level pilot with possible residual dependence. The reported pilot instead keeps whole files together and excludes known vectors shared across files. Capture boundaries require independent provenance.
4. Train transforms, models, and the support reference on train. Fit the probability calibrator on calibration. Fix thresholds and any support scaling on known validation. Freeze all settings before test. Use the same held-out benign reference for paired ID and OOD evaluations, and identify this reuse explicitly.
5. Store dataset hashes, split membership or stable IDs, class counts, exclusion reasons, seed, code SHA, environment, configuration and data mode with each run. Assert disjointness, held-out subtype isolation and feature/provenance separation in tests.

## Comparisons

Start with logistic regression and a small random forest under the same partitions. Compare the chosen calibrated model with its margin-based abstention policy, a fixed-evidence SL control, and support-dependent evidence. Keep the base classifier and the binary decisions fixed for the first comparison of rejection rankings. Measure decisions using the SL projection separately to isolate changes due to prior shrinkage.

For calibrated attack probability `p`, set `r=N*p`, `s=N*(1-p)`, and `D=r+s+W`. The opinion is `(r/D, s/D, W/D, a)` and its projection is `b+a*u`. Use a neutral laboratory base rate `a=0.5` and `W=2` for the pilot. Treat the evidence values as modeling weights. Compare fixed `N` with bounded `N(x)` that decreases with the distance to neighbors in a scaled, train-only reference. Fix the distance scale using known validation only. Test missing or invalid inputs, vacuity at zero evidence, numerical bounds, monotonicity, and finite outputs. Evaluate the single-source model first. For the current mapping, a fixed positive evidence cap and distance scale give a monotone relationship between distance and `u`, up to numerical ties. At equal accepted sets and fixed binary decisions, their risk and coverage are identical. Any difference from margin rejection tests the support signal. Evaluate projection separately before attributing an effect to the opinion representation.

## Outputs

Report counts, coverage, error among accepted decisions, benign FPR over all benign records, end-to-end attack recall over all attacks, and abstention by class. Show ID and OOD separately. Compare risk–coverage curves at matched descriptive coverage and report achieved test coverage for validation-frozen policies. Use an undefined value with an explicit reason when a denominator is zero. Treat OOD novelty ranking and attack detection as separate questions. Use actual run artifacts for slides and preserve adverse outcomes.
