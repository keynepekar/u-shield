# Final report

The English working draft uses the BIT logo, a dedicated title page, three TikZ figures and a BibTeX bibliography. The figures show the decision pipeline, the measured ICMP split and one recorded held-out UDP opinion. The draft is approximately 2,300 words including captions and tables, excluding the cover and bibliography.

## Build with MiKTeX

Run from this directory.

~~~powershell
New-Item -ItemType Directory -Path _build -Force | Out-Null
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=_build main.tex
bibtex _build/main
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=_build main.tex
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=_build main.tex
~~~

The PDF is written to _build/main.pdf. For the private submission, the title page reads the optional file local/student-details.tex. Use a two-column LaTeX tabular with the names and student IDs from the official roster. This folder is ignored by Git.

## Course requirements checked

| Item | Status |
| --- | --- |
| Project title, team and student IDs | Title and team on both versions. The private cover uses the five IDs recorded on the delivered final deck. Check against the official roster before submission. |
| Team roles and responsibilities | Evidence-based contribution table in the report. The team should review the wording and confirm activities outside Git. |
| Method and evaluation | Threat model scope, split, classifiers, support, operating points, matched decisions and measured results are described. |
| Runnable artifact, complete source and pitch | [Standalone demo](../demo/README.md), [reproduction guide](../README.md) and [three delivered PowerPoints](../presentations/README.md). |
| Final word count, format and deadline | The supplied course instructions give word targets and content requirements for the October proposal on page 3. Pages 5–6 list the project outcomes and final defense format. Confirm any separate written-report requirements with the course staff. |

## Evidence for review

- [Research protocol](../docs/RESEARCH_PROTOCOL.md) and [public pilot](../docs/PUBLIC_PILOT.md)
- [Large UDP run and reference matrix](../docs/experiments/cpu-closeout-2026-11-20/CLOSEOUT.md)
- [Paired exposure](../docs/PAIRED_SUBTYPE_RESULTS.md) and [compiled and prototype support](../docs/experiments/cpu-support-68/CPU_SUPPORT_68.md)
- [Capture provenance](../docs/experiments/capture-provenance/PROVENANCE.md) and [retrospective review queues](../docs/ADVISORY_REVIEW.md)
- Contribution checks drew on the commits 54997f5 and 947f4ff for the split and replay, 9cfe47b and e96b22d for evaluation, and 53b6f35 for slides and animation. The group should confirm the final attribution.

The logo was supplied by the team for the course report. The report and its diagrams are developed from U-SHIELD results and the cited public sources.
