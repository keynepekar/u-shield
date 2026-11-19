"""Recompute and print policy metrics for a completed run directory (offline)."""

import argparse
import csv
from pathlib import Path

from .evaluate import (check_metrics_file, curves_from_predictions, format_table, load_run,
                       recompute, truth_by_id, write_curves)
from .legacy import verify_legacy_smoke


def main():
    parser = argparse.ArgumentParser(prog="python -m ushield.evaluation", description=__doc__)
    parser.add_argument("run_directory", type=Path)
    parser.add_argument("--curves", type=Path,
                        help="write descriptive risk-coverage points to this new CSV file")
    parser.add_argument("--legacy-smoke", action="store_true",
                        help="verify aggregate metrics from a linked, single-policy smoke run")
    args = parser.parse_args()
    if args.legacy_smoke and args.curves is not None:
        parser.error("--curves requires policy-specific predictions")
    if args.curves is not None and args.curves.exists():
        parser.error("--curves file already exists; choose a new path")
    try:
        if args.legacy_smoke:
            manifest, results = verify_legacy_smoke(args.run_directory)
            stored = True
        else:
            manifest, results = recompute(args.run_directory)
            stored = (args.run_directory / "metrics.json").exists()
            if stored:
                check_metrics_file(args.run_directory, results)
        if args.curves is not None:
            _, split, rows = load_run(args.run_directory)
            write_curves(args.curves, curves_from_predictions(rows, truth_by_id(split)))
    except (OSError, ValueError, KeyError, csv.Error) as error:
        parser.error(str(error))

    print("OFFLINE EVALUATION")
    print(f"mode={manifest['data_mode']} commit={manifest['git_commit']} seed={manifest['seed']}")
    if "paired_arm" in manifest:
        print(f"paired_arm={manifest['paired_arm']} ood=shared_target_test")
    if manifest["data_mode"] == "synthetic_smoke_test":
        print("SYNTHETIC SMOKE TEST: values describe the artificial fixture only")
    print(format_table(results))
    print("metrics.json: matches recomputation" if stored else "metrics.json: absent")
    if args.curves is not None:
        print(f"risk-coverage points written to {args.curves}")


if __name__ == "__main__":
    main()
