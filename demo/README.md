# CICIoT2023 offline replay

Open [index.html](index.html) in a browser. The page runs locally without installation and loads recorded predictions.

| View | Data |
| --- | --- |
| Overview | One benign, one SYN and one held-out ICMP example from the 16-file ICMP pilot. |
| Explore | Verdicts and uncertainty for samples drawn from 1,000 benign, 961 SYN and 4,000 ICMP test records. |
| Mixed test | Two policies on identical benign, SYN and held-out ICMP batches. Each record counts once. |
| UDP result | A separate 68-file test with UDP held out. The table covers 43,999 records. The triangle shows one UDP opinion from that run. |

The inputs store derived scores and aggregates. The replay uses no raw traffic, row identifiers or model weights. The UDP example is selected by deterministic hash rank independently of its verdict.

## Regenerate the page

~~~sh
python demo/render.py
~~~

To reproduce the derived data, use the linked run directories documented in the [ICMP pilot](../docs/PUBLIC_PILOT.md) and [UDP closeout](../docs/experiments/cpu-closeout-2026-11-20/CLOSEOUT.md). Use the 16-file ICMP seed-42 run and the 68-file UDP seed-42 run with 2,000 sampled rows per source file.

~~~sh
python demo/export_replay_data.py --icmp-run ICMP_RUN --udp-run UDP_RUN --output demo/replay-data.json
python demo/render.py
~~~

The export checks the linked splits and recomputes their stored metrics. SHA-256 fingerprints in [replay-data.json](replay-data.json) identify the source manifests and metrics.
