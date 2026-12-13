# Project tasks

## Shared setup

- [x] Select QQWing and create shared GitHub repository (Member 1)
- [x] Build locally and on g0; fix shell compatibility of tests (Member 1)
- [x] Pass all 27 application tests locally and on g0 (Member 1)
- [x] Verify `perf stat` and `perf record` on g0; perform initial profiling (Member 1)
- [x] Add configurable random seed and push changes (Member 1)
- [x] Verify seed reproducibility and save preliminary measurements (Member 1)
- [ ] Verify `original-upstream` tag is available remotely (Member 1)
- [ ] Confirm collaborator access and working builds for all members
- [ ] Add project documentation and task list (Member 1)
- [x] Prepare fixed easy and hard Sudoku datasets, document sources (Member 2)
- [x] Add correctness tests for valid, impossible and multiple-solution puzzles; verify generated puzzles have unique solutions (Member 2)
- [ ] Prepare repeatable benchmark scripts and results format (Member 3)
- [ ] Agree on workloads, seeds, compiler flags and measurement procedure (All)
- [ ] Measure and profile shared baseline for solving and generation (All)
- [ ] Agree on candidate-management and rollback interfaces (Members 1–3)
- [ ] Tag `baseline-v0` and create individual optimization branches (Member 1)

## Member 1 – Memory and candidate representation

- [ ] Memory packing: investigate narrower internal array types while preserving round ranges and public interfaces
- [ ] Precompute the 20 distinct peers of each cell and optimize `mark()`
- [ ] Investigate candidate bitmasks while preserving elimination-round information and rollback behavior
- [ ] Test, benchmark and document each experiment

## Member 2 – Logical solving

- [ ] Short-circuit candidate scans where applicable
- [ ] Investigate test reordering and repeated computations in naked-pair detection
- [ ] Investigate hidden-pair and hidden-single loop optimizations
- [ ] Test, benchmark and document each experiment

## Member 3 – Recursive solving and rollback

- [ ] Investigate tracking modified entries for faster rollback
- [ ] Avoid redundant candidate selection during guessing
- [ ] Optimize impossibility checks
- [ ] Test, benchmark and document each experiment

## Final evaluation (all members)

- [ ] Review and integrate compatible optimizations
- [ ] Run correctness tests on combined implementation
- [ ] Compare individual and combined performance against `baseline-v0` on g0
- [ ] Analyze expected vs. measured improvements, including regressions and unsuccessful experiments
- [ ] Prepare graphs and 18-minute presentation (approximately 6 minutes per member)
- [ ] Tag final tested version

## Experiment record (for each optimization)

| Field | Record |
| --- | --- |
| Change / commit | |
| Lecture technique | |
| Expected effect | |
| Workload / seed / flags | |
| Baseline and optimized cycles / time | |
| Correctness result | |
| Explanation of results | |
