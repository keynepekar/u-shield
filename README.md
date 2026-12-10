# U-SHIELD

Uncertainty-aware DDoS detection for IoT traffic from CICIoT2023. We test whether training-data support helps a binary detector abstain on attack subtypes excluded from training.

## Project deliverables

- [Final report](report/U-SHIELD-Final-Report.pdf) and [LaTeX build instructions](report/README.md)
- [Offline replay](demo/index.html). Download the HTML and open it in a browser.
- [Final presentation](presentations/final-presentation.pptx) and [milestone decks](presentations/README.md)
- [Experiments and reproduction](docs/README.md)

## What the experiments showed

On a 68-file pilot with UDP held out, the random forest issued **41,997 correct alerts out of 42,000 attacks**. Support-based abstention kept **13** alerts and withheld verdicts on **604 of 1,999** benign records. Coverage fell to **3.20%**. File separation was verified. Separate capture sessions remain unverified. [Benchmark results and provenance](docs/experiments/cpu-closeout-2026-11-20/CLOSEOUT.md)

## Decision pipeline

~~~mermaid
flowchart LR
    X["CICIoT2023 feature row"] --> F["Calibrated classifier"]
    X --> N["Distance to training neighbors"]
    F --> P["Attack score"]
    N --> S["Evidence support"]
    P --> O["Subjective Logic opinion"]
    S --> O
    P --> D["Benign or attack"]
    D --> G{"Enough support?"}
    S --> G
    G -->|Yes| V["Issue verdict"]
    G -->|No| A["Abstain"]
~~~

The public demo uses a calibrated random forest. The research code also supports logistic regression and optional histogram gradient boosting. [Research protocol](docs/RESEARCH_PROTOCOL.md)

## Run the prototype

Clone the Git repository, activate a Python 3.12 environment, and run these commands from the checkout root. The experiment runner records the Git revision in each run manifest. The standalone replay works independently of Git and Python.

~~~sh
python -m pip install -e ".[smoke]"
python examples/synthetic_pipeline.py --output artifacts/synthetic-smoke
python -m ushield.evaluation artifacts/synthetic-smoke
python -m ushield.replay artifacts/synthetic-smoke --evaluation ood --limit 5
python -m unittest discover -s tests -v
~~~

Use a fresh output path for each run. The smoke pipeline uses a labeled synthetic fixture. To reproduce the headline public result on 68 CSVs, use the [68-file guide](docs/EXPANDED_PILOT.md#reproduce-the-large-udp-result) with the file-disjoint split and compiled exact support. The [16-file ICMP pilot](docs/PUBLIC_PILOT.md) supplies the overview cases in the replay.

## Repository

| Path | Contents |
| --- | --- |
| [src/ushield](src/ushield) | Data, classifiers, support, Subjective Logic and evaluation |
| [examples](examples) | Reproducible experiments and verification commands |
| [demo](demo/README.md) | One standalone public replay and its generator |
| [docs](docs/README.md) | Protocol, data provenance and measured results |
| [presentations](presentations/README.md) | Proposal, midterm and final presentation |
| [report](report/README.md) | Final report and LaTeX build |
