#!/usr/bin/env python3
"""Time the Blood binary vs the Python baseline over the synthetic corpus."""
import statistics
import subprocess
import sys
import time

CORPUS = "benchmark/corpus"
RUNS = 5


def time_cmd(cmd):
    times = []
    for _ in range(RUNS):
        t0 = time.perf_counter()
        r = subprocess.run(cmd, stdout=subprocess.PIPE)
        times.append(time.perf_counter() - t0)
        assert r.returncode == 0, (cmd, r.returncode)
    return times, len(r.stdout.decode().splitlines())


def main():
    blood_times, blood_n = time_cmd(["./scanner", CORPUS])
    py_times, py_n = time_cmd([sys.executable, "benchmark/scan.py", CORPUS])
    print(f"blood_runs_s={[round(t, 3) for t in blood_times]}")
    print(f"blood_median_s={statistics.median(blood_times):.3f} findings={blood_n}")
    print(f"python_runs_s={[round(t, 3) for t in py_times]}")
    print(f"python_median_s={statistics.median(py_times):.3f} findings={py_n}")
    print(f"speedup_median={statistics.median(py_times) / statistics.median(blood_times):.1f}x")


if __name__ == "__main__":
    main()
