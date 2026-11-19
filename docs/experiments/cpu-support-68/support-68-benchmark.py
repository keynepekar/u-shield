"""Run the checked UDP experiment with four support backends in fresh processes."""
import ctypes
import json
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

import public_pilot
from ushield.compiled_support import CdistSupport
from ushield.evaluation.run import run_policies
from ushield.prototypes import PrototypeSupport

METHODS = ("exact", "cdist", "minibatch-kmeans", "e-means")


class ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("page_faults", wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in (
            "peak_working_set", "working_set", "quota_peak_paged_pool",
            "quota_paged_pool", "quota_peak_nonpaged_pool", "quota_nonpaged_pool",
            "pagefile_usage", "peak_pagefile_usage",
        )
    ]


def peak_mib():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD,
    ]
    result = ProcessMemoryCounters()
    result.cb = ctypes.sizeof(result)
    if not psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(result), result.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return result.peak_working_set / (1024**2)


def save_sample(splits, manifest, **kwargs):
    # The normal public-pilot entry point validates hashes and builds the split.
    extra = kwargs["extra_manifest"]
    with Path("sample.json").open("x", encoding="utf-8") as stream:
        json.dump({"splits": splits, "manifest": manifest, "extra": extra}, stream, allow_nan=False)
    return None, None, 0


def worker(method, output):
    sample = json.loads(Path("sample.json").read_text(encoding="utf-8"))
    support = None
    if method == "cdist":
        support = CdistSupport(neighbors=5)
    elif method in ("minibatch-kmeans", "e-means"):
        support = PrototypeSupport(method=method, prototypes=64, seed=42)
    start = time.perf_counter()
    run_policies(sample["splits"], sample["manifest"], seed=42, output=output,
                 data_mode="measured_public_dataset", description="68-file UDP support comparison",
                 extra_manifest=sample["extra"], hist_gradient_boosting=True, profile=True,
                 support=support, log=lambda s: print(s, flush=True))
    info = {"method": method, "wall_seconds": time.perf_counter() - start,
            "peak_working_set_mib": peak_mib()}
    (Path(output) / "timing.json").write_text(json.dumps(info, indent=2), encoding="utf-8")


def main(raw):
    public_pilot.run_policies = save_sample
    sys.argv = [sys.argv[0], "--raw-root", str(raw), "--sources",
                str(raw / "pilot_sources_observed.json"), "--split", "file-disjoint",
                "--held-out", "UDP", "--seed", "42", "--per-file", "1000",
                "--output", "sample-only"]
    public_pilot.main()
    for repeat in range(1, 4):
        # Rotate execution order. Each worker has its own Windows peak-memory counter.
        order = METHODS[repeat - 1:] + METHODS[:repeat - 1]
        for method in order:
            output = f"{repeat}-{method}"
            with Path(f"{output}.log").open("x", encoding="utf-8") as stream:
                subprocess.run([sys.executable, __file__, "--worker", method, output],
                               stdout=stream, stderr=subprocess.STDOUT, check=True)
            print(output, (Path(output) / "timing.json").read_text(encoding="utf-8"), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], Path(sys.argv[3]))
    else:
        main(Path(sys.argv[1]))
