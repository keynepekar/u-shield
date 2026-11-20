"""Execute a pilot CLI with its normal argv and record process-wide Windows peak RAM."""
import ctypes
import json
from pathlib import Path
import runpy
import sys
from time import perf_counter
from ctypes import wintypes


class ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("page_fault_count", wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in (
            "peak_working_set", "working_set", "peak_paged_pool", "paged_pool",
            "peak_nonpaged_pool", "nonpaged_pool", "pagefile_usage", "peak_pagefile_usage",
        )
    ]


def peak_working_set_mib():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD,
    ]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    counters = ProcessMemoryCounters()
    counters.cb = ctypes.sizeof(counters)
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return counters.peak_working_set / (1024 * 1024)


timing = Path(sys.argv[1])
script = Path(sys.argv[2]).resolve()
sys.argv = [str(script), *sys.argv[3:]]
sys.path.insert(0, str(script.parent))
start = perf_counter()
try:
    runpy.run_path(str(script), run_name="__main__")
finally:
    elapsed = perf_counter() - start
    with timing.open("x", encoding="utf-8") as stream:
        json.dump({"wall_seconds": elapsed, "peak_working_set_mib": peak_working_set_mib()}, stream, indent=2)

