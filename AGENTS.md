# Working on U-SHIELD

- Read [project status](docs/STATUS.md), the [protocol](docs/RESEARCH_PROTOCOL.md), and the [current work packages](docs/ROADMAP.md) before changing code.
- Implement original code from public academic references. Keep private material, source code from external projects, raw data, model weights, secrets, and personal metadata outside Git.
- Keep inference and evaluation offline on CPU with zero paid API calls. Use public research data under its terms or explicitly synthetic fixtures. Never generate attack traffic or scan third-party systems.
- Exclude the entire held-out subtype from model fit, calibration, transforms, support references, threshold tuning, and method selection. Use metadata only for grouping and evaluation. Fail loudly on leakage or missing artifacts.
- Validate finite inputs, opinion bounds, mass conservation, the zero-evidence case, and metric edge cases. Treat `u` as uncommitted mass under the chosen mapping. Its value for error or OOD ranking is empirical.
- Label generated outputs `synthetic_smoke_test` or `measured_public_dataset` as applicable. Keep illustrative examples out of measurement tables. Label demonstrations as offline replay.
- Use one focused branch per task. Record actual test commands and outcomes. Update status as each capability becomes executable. Review the staged file list before committing.
