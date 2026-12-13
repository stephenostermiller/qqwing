#!/usr/bin/env python3
"""Repeatable QQWing benchmark driver.

Runs every workload in a workload file against one qqwing binary and appends
one CSV row per repetition to a results file. Uses `perf stat` for hardware
counters when available (g0); otherwise records wall-clock time only.

Usage:
    bench/bench.py --label baseline-v0 [--binary target/qqwing] [--reps 5]
                   [--workloads bench/workloads.txt] [--out bench/results/<label>.csv]
                   [--only NAME[,NAME...]] [--cflags "-g -O2"]

Summarize / compare results with bench/compare.py.
"""

import argparse
import csv
import datetime
import hashlib
import os
import platform
import re
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERF_EVENTS = ["cycles:u", "instructions:u", "branches:u", "branch-misses:u", "task-clock"]
STAT_RE = re.compile(r"^Number of (Guesses|Backtracks): (\d+)$", re.M)

FIELDS = [
    "timestamp", "label", "commit", "dirty", "host", "cpu", "compiler", "cflags",
    "binary_sha256", "workload", "args", "input", "input_sha256", "seed", "rep",
    "elapsed_s", "task_clock_ms", "cycles", "instructions", "branches", "branch_misses",
    "output_sha256", "guesses", "backtracks", "perf",
]


def sh(cmd, default=""):
    try:
        return subprocess.run(cmd, shell=True, cwd=REPO, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, OSError):
        return default


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cpu_model():
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return sh("sysctl -n machdep.cpu.brand_string", platform.processor())


def detect_cflags(binary):
    """Read CXXFLAGS from the automake build next to the binary (target/automake)."""
    mk = os.path.join(os.path.dirname(binary), "automake", "Makefile")
    try:
        with open(mk) as f:
            for line in f:
                if line.startswith("CXXFLAGS ="):
                    return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return "unknown"


def load_workloads(path):
    """Format: name | seed | qqwing arguments | input file (optional, '-' for none)."""
    workloads = []
    with open(path) as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = [p.strip() for p in line.split("|")]
            if len(parts) != 4:
                sys.exit(f"{path}:{lineno}: expected 4 '|'-separated fields")
            name, seed, args, inp = parts
            workloads.append({"name": name, "seed": seed, "args": args,
                              "input": None if inp in ("", "-") else inp})
    return workloads


def parse_perf(path):
    """Parse `perf stat -x,` output into {event: value}."""
    out = {}
    with open(path) as f:
        for line in f:
            parts = line.strip().split(",")
            if len(parts) < 3 or line.startswith("#"):
                continue
            value, event = parts[0], parts[2]
            try:
                out[event.split(":")[0]] = float(value)
            except ValueError:  # "<not counted>" / "<not supported>"
                out[event.split(":")[0]] = ""
    return out


def run_once(cmd, input_path, env, use_perf, tmp):
    out_path = os.path.join(tmp, "stdout")
    perf_path = os.path.join(tmp, "perf.csv")
    full = cmd
    if use_perf:
        full = ["perf", "stat", "-x,", "-o", perf_path,
                "-e", ",".join(PERF_EVENTS), "--"] + cmd
    stdin = open(input_path, "rb") if input_path else subprocess.DEVNULL
    try:
        with open(out_path, "wb") as out:
            t0 = time.perf_counter()
            proc = subprocess.run(full, stdin=stdin, stdout=out, env=env, cwd=REPO)
            elapsed = time.perf_counter() - t0
    finally:
        if input_path:
            stdin.close()
    if proc.returncode != 0:
        sys.exit(f"command failed ({proc.returncode}): {shlex.join(full)}")
    counters = parse_perf(perf_path) if use_perf else {}
    return elapsed, counters, sha256_file(out_path)


def search_stats(cmd, input_path, env):
    """Untimed extra run with --stats to sum guesses/backtracks (search work)."""
    stdin = open(input_path, "rb") if input_path else subprocess.DEVNULL
    try:
        text = subprocess.run(cmd + ["--stats"], stdin=stdin, capture_output=True,
                              env=env, cwd=REPO, text=True).stdout
    finally:
        if input_path:
            stdin.close()
    totals = {"Guesses": 0, "Backtracks": 0}
    for kind, n in STAT_RE.findall(text):
        totals[kind] += int(n)
    return totals["Guesses"], totals["Backtracks"]


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label", required=True, help="experiment name, e.g. baseline-v0")
    ap.add_argument("--binary", default="target/qqwing")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--warmup", type=int, default=1, help="untimed runs per workload")
    ap.add_argument("--workloads", default="bench/workloads.txt")
    ap.add_argument("--only", help="comma-separated workload names to run")
    ap.add_argument("--out", help="results CSV (default bench/results/<label>.csv)")
    ap.add_argument("--cflags", help="compiler flags to record (default: read from build)")
    ap.add_argument("--no-perf", action="store_true", help="do not use perf even if present")
    ap.add_argument("--commit", help="record this commit instead of the checked-out one "
                    "(for a binary built from another commit, e.g. the baseline)")
    a = ap.parse_args()

    os.chdir(REPO)
    binary = os.path.abspath(a.binary)
    if not os.access(binary, os.X_OK):
        sys.exit(f"binary not found or not executable: {binary}")
    use_perf = not a.no_perf and shutil.which("perf") is not None
    if not use_perf:
        print("note: perf not used; recording wall-clock time only", file=sys.stderr)

    workloads = load_workloads(a.workloads)
    if a.only:
        wanted = set(a.only.split(","))
        workloads = [w for w in workloads if w["name"] in wanted]

    out_path = a.out or os.path.join("bench", "results", f"{a.label}.csv")
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    new_file = not os.path.exists(out_path)

    meta = {
        "label": a.label,
        "commit": a.commit or sh("git rev-parse --short HEAD", "unknown"),
        "dirty": "no" if a.commit else
                 ("yes" if sh("git status --porcelain --untracked-files=no") else "no"),
        "host": platform.node().split(".")[0],
        "cpu": cpu_model(),
        "compiler": sh("g++ --version | head -n1", "unknown"),
        "cflags": a.cflags or detect_cflags(binary),
        "binary_sha256": sha256_file(binary)[:16],
    }
    if meta["dirty"] == "yes":
        print("warning: working tree has uncommitted changes", file=sys.stderr)

    with open(out_path, "a", newline="") as f, tempfile.TemporaryDirectory() as tmp:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        for w in workloads:
            inp = w["input"]
            if inp and not os.path.exists(inp):
                print(f"skip {w['name']}: input {inp} missing", file=sys.stderr)
                continue
            cmd = [binary] + shlex.split(w["args"])
            env = dict(os.environ, QQWING_SEED=w["seed"])
            for _ in range(a.warmup):
                run_once(cmd, inp, env, False, tmp)
            guesses, backtracks = search_stats(cmd, inp, env)
            times = []
            for rep in range(1, a.reps + 1):
                elapsed, c, out_sha = run_once(cmd, inp, env, use_perf, tmp)
                times.append(elapsed)
                writer.writerow({
                    **meta,
                    "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
                    "workload": w["name"], "args": w["args"], "input": inp or "",
                    "input_sha256": sha256_file(inp)[:16] if inp else "",
                    "seed": w["seed"], "rep": rep, "elapsed_s": f"{elapsed:.6f}",
                    "task_clock_ms": c.get("task-clock", ""), "cycles": c.get("cycles", ""),
                    "instructions": c.get("instructions", ""), "branches": c.get("branches", ""),
                    "branch_misses": c.get("branch-misses", ""),
                    "output_sha256": out_sha[:16], "guesses": guesses,
                    "backtracks": backtracks, "perf": "yes" if use_perf else "no",
                })
                f.flush()
            med = statistics.median(times)
            print(f"{w['name']:<20} median {med:8.4f}s over {a.reps} reps"
                  f"  (guesses {guesses}, backtracks {backtracks})")
    print(f"results appended to {out_path}")


if __name__ == "__main__":
    main()
