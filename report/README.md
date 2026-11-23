# Final report

[main.tex](main.tex) is the English working draft. The bibliography is in [references.bib](references.bib). Confirm the course's final report requirements before freezing the layout and author block.

## Build with MiKTeX

Run these commands from this directory.

~~~powershell
New-Item -ItemType Directory -Path _build -Force | Out-Null
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=_build main.tex
bibtex _build/main
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=_build main.tex
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=_build main.tex
~~~

The PDF is written to _build/main.pdf.

## Evidence for review

- [Protocol and data split](../docs/RESEARCH_PROTOCOL.md)
- [Large UDP result and reference matrix](../docs/experiments/cpu-closeout-2026-11-20/CLOSEOUT.md)
- [Paired exposure experiment](../docs/PAIRED_SUBTYPE_RESULTS.md)
- [Exact and prototype support benchmark](../docs/experiments/cpu-support-68/CPU_SUPPORT_68.md)
- [Capture provenance](../docs/experiments/capture-provenance/PROVENANCE.md) and [retrospective review queues](../docs/ADVISORY_REVIEW.md)
