#!/usr/bin/env python3
"""Summarize and compare QQWing benchmark results.

Usage:
    bench/compare.py RESULTS.csv                  # summary of one experiment
    bench/compare.py BASELINE.csv CANDIDATE.csv   # speedup of candidate vs baseline

For each workload, prints the median of each metric over the repetitions,
the relative standard deviation of the main time metric, and (when comparing)
the speedup. It also flags workloads whose output or search work differs from
the baseline, which usually means the change altered program behavior.
"""

import csv
import statistics
import sys
from collections import OrderedDict

METRICS = ["cycles", "instructions", "branch_misses", "task_clock_ms", "elapsed_s"]


def load(path):
    groups = OrderedDict()
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            # If an experiment was run several times, keep only the latest commit's rows.
            groups.setdefault(row["workload"], []).append(row)
    out = OrderedDict()
    for name, rows in groups.items():
        latest = rows[-1]["commit"]
        rows = [r for r in rows if r["commit"] == latest]
        summary = {"rows": rows, "n": len(rows)}
        for m in METRICS:
            vals = [float(r[m]) for r in rows if r.get(m) not in ("", None)]
            summary[m] = statistics.median(vals) if vals else None
            summary[m + "_rsd"] = (statistics.stdev(vals) / statistics.mean(vals) * 100
                                   if len(vals) > 1 and statistics.mean(vals) else None)
        summary["outputs"] = {r["output_sha256"] for r in rows}
        summary["search"] = (rows[-1]["guesses"], rows[-1]["backtracks"])
        out[name] = summary
    return out


def main_metric(s):
    return "cycles" if s.get("cycles") else "elapsed_s"


def fmt(v):
    if v is None:
        return "-"
    if v >= 1e6:
        return f"{v / 1e9:.3f}G"
    return f"{v:.4f}"


def summary(path):
    data = load(path)
    first = next(iter(data.values()))["rows"][0]
    print(f"{path}: label={first['label']} commit={first['commit']} "
          f"cflags='{first['cflags']}' host={first['host']}")
    print(f"{'workload':<20}{'n':>3}{'cycles':>12}{'instr':>12}{'br-miss':>12}"
          f"{'elapsed_s':>12}{'rsd%':>7}{'guesses':>9}")
    for name, s in data.items():
        rsd = s[main_metric(s) + "_rsd"]
        print(f"{name:<20}{s['n']:>3}{fmt(s['cycles']):>12}{fmt(s['instructions']):>12}"
              f"{fmt(s['branch_misses']):>12}{fmt(s['elapsed_s']):>12}"
              f"{(f'{rsd:.1f}' if rsd is not None else '-'):>7}{s['search'][0]:>9}")


def compare(base_path, cand_path):
    base, cand = load(base_path), load(cand_path)
    b0 = next(iter(base.values()))["rows"][0]
    c0 = next(iter(cand.values()))["rows"][0]
    print(f"baseline : {b0['label']} @ {b0['commit']}  ({b0['cflags']})")
    print(f"candidate: {c0['label']} @ {c0['commit']}  ({c0['cflags']})")
    print(f"{'workload':<20}{'metric':>10}{'baseline':>12}{'candidate':>12}"
          f"{'speedup':>9}{'instr':>8}  notes")
    for name, b in base.items():
        c = cand.get(name)
        if c is None:
            print(f"{name:<20} (missing in candidate)")
            continue
        m = main_metric(b) if c.get(main_metric(b)) else "elapsed_s"
        speedup = b[m] / c[m] if c[m] else float("nan")
        instr = (f"{b['instructions'] / c['instructions']:.2f}x"
                 if b["instructions"] and c["instructions"] else "-")
        notes = []
        if b["outputs"] != c["outputs"]:
            notes.append("OUTPUT DIFFERS")
        if b["search"] != c["search"]:
            notes.append(f"search work {b['search']} -> {c['search']}")
        if b["rows"][0]["host"] != c["rows"][0]["host"]:
            notes.append("different host")
        print(f"{name:<20}{m:>10}{fmt(b[m]):>12}{fmt(c[m]):>12}"
              f"{speedup:>8.3f}x{instr:>8}  {'; '.join(notes)}")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        summary(sys.argv[1])
    elif len(sys.argv) == 3:
        compare(sys.argv[1], sys.argv[2])
    else:
        sys.exit(__doc__)
