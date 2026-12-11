# Project status

The 23 November defense is complete. The [presentation archive](../presentations/README.md), [offline replay](../demo/README.md) and [final report and LaTeX source](../report/README.md) are the current project artifacts.

- **Public results.** The ICMP reference was reproduced on 16 CSV files. The 68-file matrix and the paired ICMP, SYN and UDP exposure study cover three seeds. The evaluation records attack recall, coverage, false alerts and abstentions by class. [Closeout](experiments/cpu-closeout-2026-11-20/CLOSEOUT.md) · [Paired study](PAIRED_SUBTYPE_RESULTS.md)
- **Support and CPU.** Exact and compiled neighbor support agree on nine paired cells. The prototype-based support benchmarks measure speed and changes to verdicts, including benign abstentions. [CPU support](experiments/cpu-support-68/CPU_SUPPORT_68.md)
- **Follow-up.** The support ablation freezes the calibrated forest and standardization. The transfer pilot tests a 13-feature model on an independent corpus, CICIoMT2024. The eight-hour review replay measures how many alerts enter the queue at fixed capacity. Reviewer accuracy and latency remain unmeasured. [Follow-up studies](experiments/final-followup/README.md)
- **Scope.** The CICIoT2023 splits are file-disjoint and parent capture sessions remain unverified. Both corpora use offline testbed traffic with source-derived labels. [Provenance](experiments/capture-provenance/PROVENANCE.md)

Earlier checkpoints and historical status entries remain in Git history.
