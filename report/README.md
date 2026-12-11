# U-SHIELD final report

The [final PDF](U-SHIELD-Final-Report.pdf) is the repository edition of the course report. The same LaTeX source can produce a course copy with student IDs through a local cover file.

## Build with XeLaTeX

Run from this directory with XeLaTeX, for example from MiKTeX. The cover and headings use the bundled Poppins fonts under the [SIL Open Font License](assets/fonts/OFL-Poppins.txt). Body text uses Arial when available and falls back to Latin Modern Sans.

~~~powershell
New-Item -ItemType Directory -Path _build -Force | Out-Null
xelatex -interaction=nonstopmode -halt-on-error -output-directory=_build main.tex
bibtex _build/main
xelatex -interaction=nonstopmode -halt-on-error -output-directory=_build main.tex
xelatex -interaction=nonstopmode -halt-on-error -output-directory=_build main.tex
~~~

The output is `_build/main.pdf`. The report reads `local/student-details.tex` when present. Keep the generated course copy with student IDs in the course submission folder. The report figures are in [figures.tex](figures.tex), and the bibliography is in [references.bib](references.bib).

## Reproduce the evidence

- [68-file guide and headline UDP command](../docs/EXPANDED_PILOT.md#reproduce-the-large-udp-result)
- [Reference matrix, metrics and run register](../docs/experiments/cpu-closeout-2026-11-20/CLOSEOUT.md)
- [Paired subtype exposure](../docs/PAIRED_SUBTYPE_RESULTS.md) and [CPU support benchmark](../docs/experiments/cpu-support-68/CPU_SUPPORT_68.md)
- [Capture provenance](../docs/experiments/capture-provenance/PROVENANCE.md) and [retrospective review queues](../docs/ADVISORY_REVIEW.md)
- [Frozen-forest ablation, CICIoMT2024 transfer and fixed-capacity review](../docs/experiments/final-followup/README.md)
