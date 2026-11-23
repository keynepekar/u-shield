# U-SHIELD

Uncertainty-aware DDoS detection for IoT traffic from CICIoT2023. We test whether training-data support helps a binary detector abstain on attack subtypes excluded from training.

[Download the offline demo](https://github.com/keynepekar/u-shield/raw/refs/heads/main/demo/index.html) and open the HTML in a browser. [Presentations](presentations/README.md) · [Research documentation](docs/README.md) · [Final report](report/README.md)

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

In an activated Python 3.12 environment, execute these commands from the repository root.

~~~sh
python -m pip install -e ".[smoke]"
python examples/synthetic_pipeline.py --output artifacts/synthetic-smoke
python -m ushield.evaluation artifacts/synthetic-smoke
python -m ushield.replay artifacts/synthetic-smoke --evaluation ood --limit 5
python -m unittest discover -s tests -v
~~~

Use a fresh output path for each run. The smoke pipeline uses a labeled synthetic fixture. The public metrics above come from CICIoT2023. [Data setup](data/README.md) · [Reproduce the public pilot](docs/PUBLIC_PILOT.md)

## Repository

| Path | Contents |
| --- | --- |
| [src/ushield](src/ushield) | Data, classifiers, support, Subjective Logic and evaluation |
| [examples](examples) | Reproducible experiments and verification commands |
| [demo](demo/README.md) | One standalone public replay and its generator |
| [docs](docs/README.md) | Protocol, data provenance and measured results |
| [presentations](presentations/README.md) | Proposal, midterm and final presentation |
| [report](report/README.md) | Final report draft and LaTeX build |
