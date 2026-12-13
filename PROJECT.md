# Efficient Programs PR 2026W – QQWing

TU Wien · 194.189 · Group of three

## Goal

Optimize the C++ implementation of QQWing (Sudoku solver and generator), focusing on non-algorithmic optimizations. Evaluate individual and combined changes using reproducible performance measurements on g0 and verify correctness after each change.

- Upstream: https://github.com/stephenostermiller/qqwing
- Original commit: `6048c90d84dded879e8e388c4da3da7acf0b5780` (QQWing 1.3.4)
- License: GPL-2.0-or-later
- Relevant source: `src/cpp/`
- Original source reference: `original-upstream`; shared benchmark baseline: `baseline-v0` (planned)

## Setup

Install dependencies locally on Debian/Ubuntu if needed:

```bash
sudo apt install build-essential autoconf automake libtool pkg-config bash git
```

Clone locally (GitHub SSH authentication required):

```bash
git clone git@github.com:naneunangelus/efficient-programs-2026-qqwing.git
cd efficient-programs-2026-qqwing
```

Connect to g0 with your own university account and clone there as well:

```bash
ssh YOUR_G0_USERNAME@g0.complang.tuwien.ac.at
# On g0, enter your preferred working directory, then:
git clone https://github.com/naneunangelus/efficient-programs-2026-qqwing.git
cd efficient-programs-2026-qqwing
```

Build and test (both locally and on g0):

```bash
make cppcompile
./target/qqwing --version
make cpptest
```

All 27 upstream application tests passed locally and on g0 after the shell compatibility fix. The required build tools and perf are available on g0. Do not install system packages there.

## Workflow

Develop and commit locally; push changes to your own branch, then pull and rebuild the corresponding version on g0 before measuring. Use the same prepared baseline for independent experiments. Keep changes separate and merge tested improvements via pull requests. Planned branches: `opt/memory`, `opt/logic`, `opt/rollback`.

## Benchmarking

Run performance measurements on g0 only. Hardware: Intel Xeon E-2388G, 8 active cores, 48 KiB L1d and 512 KiB L2 per core, 16 MiB shared L3. Software: Debian 13, GCC 14.2.0, perf 6.12.121.

The `QQWING_SEED` environment variable enables reproducible random sequences; unset it for the original time-based behavior.

Example generation benchmark (five repetitions):

```bash
QQWING_SEED=42 perf stat -r 5 \
    -e cycles:u,instructions:u,branches:u,branch-misses:u \
    ./target/qqwing --generate 1000 --one-line > /dev/null
```

Example solving benchmark (replace the dataset path with the agreed file; reopen input for each repetition):

```bash
QQWING_SEED=42 perf stat -r 5 \
    -e cycles:u,instructions:u,branches:u,branch-misses:u \
    sh -c './target/qqwing --solve --one-line < puzzles.txt > /dev/null'
```

Use the same input datasets, seeds, compiler flags and measurement procedure for baseline and optimized builds. The original build uses `-g -O2` locally; confirm flags on g0 and agree on the final configuration before tagging the baseline. Record the commit hash, workload, seed, compiler flags, CPU cycles, elapsed time and other counters for each experiment. Compare correctness and, where applicable, search work (guesses/backtracks). Report unsuccessful experiments too.

Preliminary generation measurement on g0 (1,000 puzzles, seed requested: 42, five runs): 22.413 billion cycles, 4.790 s elapsed on average. This is not the final benchmark reference.

## Responsibilities

| Member | Optimization area | Additional tasks |
| --- | --- | --- |
| 1 | Memory packing, precomputed peer tables, candidate bitmasks | Repository, setup, shared data representation |
| 2 | Logical solving rules, short-circuiting, test reordering, redundant computations | Fixed datasets, correctness tests |
| 3 | Rollback, guessing, candidate selection, impossibility checks | Benchmark scripts and results |

Agree on candidate-state updates and rollback interfaces before implementing bitmasks or rollback changes. Final integration, evaluation and presentation are shared tasks.

See [TASKS.md](TASKS.md) for the project checklist.