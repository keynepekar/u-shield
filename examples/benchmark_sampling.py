"""Time the real CSV sampler on a deterministic 39-column synthetic file."""

import argparse
import hashlib
import json
import platform
import statistics
import tempfile
from pathlib import Path
from time import perf_counter, process_time

from ushield.data import sample_csv


def benchmark(rows, repeats):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "fixture.csv"
        with path.open("w", encoding="utf-8", newline="") as stream:
            stream.write(",".join(f"x{i}" for i in range(39)) + "\n")
            patterns = [",".join(f"{(7 * value + i * i) % 997 / 100:.2f}"
                                 for i in range(39)) + "\n" for value in range(997)]
            for row in range(rows):
                stream.write(patterns[row % len(patterns)])

        results, cpu_times, elapsed_times = [], [], []
        for _ in range(repeats):
            cpu_start, elapsed_start = process_time(), perf_counter()
            records, metadata = sample_csv(path, source="fixture.csv", label=0, subtype="benign",
                                           size=1000, seed=42)
            cpu_times.append(process_time() - cpu_start)
            elapsed_times.append(perf_counter() - elapsed_start)
            selected = json.dumps([(r.record_id, r.features) for r in records],
                                  separators=(",", ":"), allow_nan=False).encode()
            results.append(hashlib.sha256(selected).hexdigest())
        if len(set(results)) != 1:
            raise ValueError("sample changed between identical runs")
        return {
            "data_mode": "synthetic_smoke_test",
            "python": platform.python_version(),
            "source_sha256": metadata["sha256"],
            "sample_sha256": results[0],
            "rows": rows,
            "source_bytes": metadata["size_bytes"],
            "sampled": metadata["rows_sampled"],
            "cpu_seconds": cpu_times,
            "median_cpu_seconds": statistics.median(cpu_times),
            "elapsed_seconds": elapsed_times,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=500_000)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if min(args.rows, args.repeats) <= 0:
        parser.error("--rows and --repeats must be positive")
    if args.output.exists():
        parser.error("output already exists; choose a new path")
    report = benchmark(args.rows, args.repeats)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
