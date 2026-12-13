# Angelina — Data representation and candidate management

### M1.1 — Memory packing (8-bit variant)

#### Motivation

The recursion round numbers are bounded by the maximum recursion depth of an 81-cell Sudoku board. Therefore, unsigned 8-bit integers are sufficient for storing the round values under the current recursion scheme.

An additional experiment was performed to investigate whether more aggressive memory packing provides further performance improvements.

#### Optimization

Change `solutionRound` and `possibilities` from `std::uint16_t` to `std::uint8_t`.

No other solver logic or algorithmic changes were introduced.

#### Hypothesis

Reducing the integer width further may improve memory density and spatial locality. However, the smaller representation may also negatively affect instruction generation and execution efficiency.

#### Theoretical memory improvement

- Original board array storage: 4,248 bytes.
- 16-bit variant: 2,628 bytes.
- 8-bit variant: 1,818 bytes.
- Reduction compared to original: 57.20%.
- Additional reduction compared to 16-bit: 30.82%.

#### Benchmark configuration

- Machine: g0
- Compiler: GCC 14.2.0
- Compiler flags: `-g -O2`
- Workload: Generation of 1,000 Sudoku puzzles
- Random seed: 42
- Repetitions: 5
- 16-bit commit: `87c72c9`
- 8-bit commit: `7743c7d`
- Date: 2026-12-13

#### Results

| Metric | 16-bit | 8-bit | Change |
|---|---:|---:|---:|
| CPU cycles | 22,127,246,500 | 22,841,721,126 | +3.23% |
| Instructions | 42,706,603,339 | 43,124,424,590 | +0.98% |
| Branches | 10,649,155,473 | 10,664,861,930 | +0.15% |
| Branch misses | 359,183,863 | 403,003,437 | +12.20% |
| Runtime | 4.72586 s | 4.88925 s | +3.46% |
| IPC | 1.93 | 1.89 | −0.04 |

#### Correctness verification

All 28 application tests passed locally and on g0.

The generated output for 1,000 puzzles with seed 42 was byte-for-byte identical to the original baseline.

#### Discussion

Although the 8-bit representation further reduces memory consumption, it increases CPU cycles, execution time, executed instructions and branch misses.

Possible explanations include differences in generated machine instructions, integer promotion, instruction throughput and branch prediction. Furthermore, the original working set already fits in L1 cache, limiting the potential benefit of further packing.

These explanations have not yet been individually verified through assembly analysis.

#### Conclusion

The 8-bit variant was rejected for performance reasons on the measured generation workload.

The 16-bit representation is retained provisionally because it provides a better balance between memory consumption and execution performance.

This experiment demonstrates that a smaller memory footprint does not necessarily result in faster program execution.

## M1.1 — Memory packing (16-bit variant)

### Motivation

The original implementation stores solution rounds and candidate elimination rounds using 32-bit integers. However, the round numbers are bounded by the maximum recursion depth of an 81-cell Sudoku board.

Consequently, 16-bit integers are sufficient to represent these values.

### Optimization

Change the types of `solutionRound` and `possibilities` from `int` to `std::uint16_t`.

Update the corresponding allocations in the `SudokuBoard` constructor.

All other arrays, public interfaces, solving logic and rollback semantics remain unchanged.

### Relevant lecture concepts

- Packing (slide 70).
- Cache locality (slide 21).
- Memory representation.
- Trade-off between memory efficiency and instruction execution.

### Theoretical memory improvement

| Array | Original | Packed |
|---|---:|---:|
| `solutionRound` | 324 B | 162 B |
| `possibilities` | 2,916 B | 1,458 B |
| Remaining arrays | 1,008 B | 1,008 B |
| Total board array storage | 4,248 B | 2,628 B |

Memory saved per board: 1,620 bytes.

Board array storage reduction: 38.14%.

The separate peer lookup table remains unchanged.

### Hypothesis

Smaller arrays improve memory density and potentially spatial locality. Twice as many round entries fit into a cache line.

A small performance improvement is expected. However, the original board arrays already fit in L1 cache, and smaller integer types may introduce additional conversion instructions.

### Benchmark configuration

- Machine: g0
- CPU: Intel Xeon E-2388G
- Compiler: GCC 14.2.0
- Compiler flags: `-g -O2`
- Workload: Generation of 1,000 Sudoku puzzles
- Random seed: 42
- Repetitions: 5
- Reference commit: `cf1c076` (peer tables)
- Optimized commit: `87c72c9`
- Date: 2026-12-13

### Measured results

| Metric | Before packing | After packing | Reduction |
|---|---:|---:|---:|
| CPU cycles | 22,274,504,762 | 22,127,246,500 | 0.66% |
| Instructions | 44,567,958,932 | 42,706,603,339 | 4.18% |
| Branches | 10,649,171,010 | 10,649,155,473 | ~0.00% |
| Branch misses | 376,414,639 | 359,183,863 | 4.58% |
| Runtime | 4.75736 s | 4.72586 s | 0.66% |
| IPC | 2.00 | 1.93 | — |

### Correctness verification

- All 28 application tests passed on g0.
- The generated output for 1,000 puzzles with seed 42 is byte-for-byte identical to the original baseline.

### Discussion

The optimization reduced board array storage by 38.14% and improved overall performance.

Although the instruction count decreased by 4.18%, CPU cycles decreased by only 0.66%. IPC decreased from 2.00 to 1.93.

Possible explanations include different generated machine instructions, instruction dependencies, integer extension operations and the limited cache-capacity benefit for an already small working set. These explanations require further investigation.

### Conclusion

The 16-bit memory representation is provisionally beneficial.

In combination with precomputed peer offsets, it reduces CPU cycles by 1.26% and runtime by 1.22% relative to the original baseline.

An additional experiment with 8-bit storage will investigate whether more aggressive packing provides further benefits.

## M1.2 — Precomputed peer tables

### Motivation

The initial profiling identified `mark()` as a frequently executed function, accounting for 5.87% of sampled CPU cycles.

The original implementation traverses the row, column and section of a marked cell separately. These traversals contain overlapping cells and require repeated coordinate and candidate index calculations.

### Optimization

Precompute the candidate-array offsets of the 20 distinct peers of each Sudoku cell.

Store these offsets in a shared lookup table that is initialized once at program startup.

Replace the three overlapping traversals in `mark()` with a single traversal of the precomputed offsets.

- Candidate elimination checks per call: 36 → 29.
- Reduction in candidate elimination checks: 19.44%.
- Additional memory required: 3,240 bytes.
- The solving algorithm and rollback semantics remain unchanged.

### Relevant lecture concepts

- Precomputation (slide 57).
- Initialization outside frequently executed code.
- Elimination of redundant computations.
- Trade-off between computation and memory accesses.

### Expected results

An overall performance improvement of approximately 1–3% was expected due to fewer redundant checks, branches and arithmetic operations.

However, additional lookup-table accesses could offset some of these savings.

### Benchmark configuration

- Machine: g0
- CPU: Intel Xeon E-2388G
- Compiler: GCC 14.2.0
- Compiler flags: `-g -O2`
- Workload: Generation of 1,000 Sudoku puzzles
- Random seed: 42
- Repetitions: 5
- Baseline commit: `fd413cf`
- Optimized commit: `cf1c076`
- Date: 2026-12-13

### Measured results

| Metric | Baseline | Optimized | Reduction |
|---|---:|---:|---:|
| CPU cycles | 22,408,936,742 | 22,274,504,762 | 0.60% |
| Instructions | 44,655,419,681 | 44,567,958,932 | 0.20% |
| Branches | 10,723,627,948 | 10,649,171,010 | 0.69% |
| Branch misses | 380,068,972 | 376,414,639 | 0.96% |
| Runtime | 4.78446 s | 4.75736 s | 0.57% |
| IPC | 1.99 | 2.00 | — |

Overall cycle-based speedup: 1.006×.

### Profiling results

| Function | Initial profile | Optimized profile |
|---|---:|---:|
| `mark()` | 5.87% | 4.61% |

The relative share of sampled cycles attributed to `mark()` decreased by 21.47%.

This comparison is preliminary because the initial profile was collected without a fixed random seed. The percentages describe relative cycle shares, not absolute function execution times.

### Correctness verification

- All 28 application tests passed locally.
- All 28 application tests passed on g0.
- The 1,000 generated puzzles were byte-for-byte identical to the baseline when using seed 42.

### Discussion

The optimization produced a small positive performance improvement, although it was below the expected 1–3%.

Possible explanations:

- The original function represents a relatively small fraction of total execution time (Amdahl's law).
- GCC already optimizes arithmetic involving constant divisors and multipliers.
- Additional lookup-table accesses offset some of the computational savings.
- Reducing source-level operations does not necessarily produce a proportional reduction in CPU cycles.

### Conclusion

The optimization provisionally improves overall performance while preserving the tested program behavior. Retain it for further evaluation on fixed solving datasets and in combination with subsequent optimizations# Member 1 — Data representation and candidate management

## M1.2 — Precomputed peer tables

### Motivation

The initial profiling identified `mark()` as a frequently executed function, accounting for 5.87% of sampled CPU cycles.

The original implementation traverses the row, column and section of a marked cell separately. These traversals contain overlapping cells and require repeated coordinate and candidate index calculations.

### Optimization

Precompute the candidate-array offsets of the 20 distinct peers of each Sudoku cell.

Store these offsets in a shared lookup table that is initialized once at program startup.

Replace the three overlapping traversals in `mark()` with a single traversal of the precomputed offsets.

- Candidate elimination checks per call: 36 → 29.
- Reduction in candidate elimination checks: 19.44%.
- Additional memory required: 3,240 bytes.
- The solving algorithm and rollback semantics remain unchanged.

### Relevant lecture concepts

- Precomputation (slide 57).
- Initialization outside frequently executed code.
- Elimination of redundant computations.
- Trade-off between computation and memory accesses.

### Expected results

An overall performance improvement of approximately 1–3% was expected due to fewer redundant checks, branches and arithmetic operations.

However, additional lookup-table accesses could offset some of these savings.

### Benchmark configuration

- Machine: g0
- CPU: Intel Xeon E-2388G
- Compiler: GCC 14.2.0
- Compiler flags: `-g -O2`
- Workload: Generation of 1,000 Sudoku puzzles
- Random seed: 42
- Repetitions: 5
- Baseline commit: `fd413cf`
- Optimized commit: `cf1c076`
- Date: 2026-12-13

### Measured results

| Metric | Baseline | Optimized | Reduction |
|---|---:|---:|---:|
| CPU cycles | 22,408,936,742 | 22,274,504,762 | 0.60% |
| Instructions | 44,655,419,681 | 44,567,958,932 | 0.20% |
| Branches | 10,723,627,948 | 10,649,171,010 | 0.69% |
| Branch misses | 380,068,972 | 376,414,639 | 0.96% |
| Runtime | 4.78446 s | 4.75736 s | 0.57% |
| IPC | 1.99 | 2.00 | — |

Overall cycle-based speedup: 1.006×.

### Profiling results

| Function | Initial profile | Optimized profile |
|---|---:|---:|
| `mark()` | 5.87% | 4.61% |

The relative share of sampled cycles attributed to `mark()` decreased by 21.47%.

This comparison is preliminary because the initial profile was collected without a fixed random seed. The percentages describe relative cycle shares, not absolute function execution times.

### Correctness verification

- All 28 application tests passed locally.
- All 28 application tests passed on g0.
- The 1,000 generated puzzles were byte-for-byte identical to the baseline when using seed 42.

### Discussion

The optimization produced a small positive performance improvement, although it was below the expected 1–3%.

Possible explanations:

- The original function represents a relatively small fraction of total execution time (Amdahl's law).
- GCC already optimizes arithmetic involving constant divisors and multipliers.
- Additional lookup-table accesses offset some of the computational savings.
- Reducing source-level operations does not necessarily produce a proportional reduction in CPU cycles.

### Conclusion

The optimization provisionally improves overall performance while preserving the tested program behavior. Retain it for further evaluation on fixed solving datasets and in combination with subsequent optimizations# Member 1 — Data representation and candidate management

## M1.2 — Precomputed peer tables

### Motivation

The initial profiling identified `mark()` as a frequently executed function, accounting for 5.87% of sampled CPU cycles.

The original implementation traverses the row, column and section of a marked cell separately. These traversals contain overlapping cells and require repeated coordinate and candidate index calculations.

### Optimization

Precompute the candidate-array offsets of the 20 distinct peers of each Sudoku cell.

Store these offsets in a shared lookup table that is initialized once at program startup.

Replace the three overlapping traversals in `mark()` with a single traversal of the precomputed offsets.

- Candidate elimination checks per call: 36 → 29.
- Reduction in candidate elimination checks: 19.44%.
- Additional memory required: 3,240 bytes.
- The solving algorithm and rollback semantics remain unchanged.

### Relevant lecture concepts

- Precomputation (slide 57).
- Initialization outside frequently executed code.
- Elimination of redundant computations.
- Trade-off between computation and memory accesses.

### Expected results

An overall performance improvement of approximately 1–3% was expected due to fewer redundant checks, branches and arithmetic operations.

However, additional lookup-table accesses could offset some of these savings.

### Benchmark configuration

- Machine: g0
- CPU: Intel Xeon E-2388G
- Compiler: GCC 14.2.0
- Compiler flags: `-g -O2`
- Workload: Generation of 1,000 Sudoku puzzles
- Random seed: 42
- Repetitions: 5
- Baseline commit: `fd413cf`
- Optimized commit: `cf1c076`
- Date: 2026-12-13

### Measured results

| Metric | Baseline | Optimized | Reduction |
|---|---:|---:|---:|
| CPU cycles | 22,408,936,742 | 22,274,504,762 | 0.60% |
| Instructions | 44,655,419,681 | 44,567,958,932 | 0.20% |
| Branches | 10,723,627,948 | 10,649,171,010 | 0.69% |
| Branch misses | 380,068,972 | 376,414,639 | 0.96% |
| Runtime | 4.78446 s | 4.75736 s | 0.57% |
| IPC | 1.99 | 2.00 | — |

Overall cycle-based speedup: 1.006×.

### Profiling results

| Function | Initial profile | Optimized profile |
|---|---:|---:|
| `mark()` | 5.87% | 4.61% |

The relative share of sampled cycles attributed to `mark()` decreased by 21.47%.

This comparison is preliminary because the initial profile was collected without a fixed random seed. The percentages describe relative cycle shares, not absolute function execution times.

### Correctness verification

- All 28 application tests passed locally.
- All 28 application tests passed on g0.
- The 1,000 generated puzzles were byte-for-byte identical to the baseline when using seed 42.

### Discussion

The optimization produced a small positive performance improvement, although it was below the expected 1–3%.

Possible explanations:

- The original function represents a relatively small fraction of total execution time (Amdahl's law).
- GCC already optimizes arithmetic involving constant divisors and multipliers.
- Additional lookup-table accesses offset some of the computational savings.
- Reducing source-level operations does not necessarily produce a proportional reduction in CPU cycles.

### Conclusion

The optimization provisionally improves overall performance while preserving the tested program behavior. Retain it for further evaluation on fixed solving datasets and in combination with subsequent optimizations# Member 1 — Data representation and candidate management

## M1.2 — Precomputed peer tables

### Motivation

The initial profiling identified `mark()` as a frequently executed function, accounting for 5.87% of sampled CPU cycles.

The original implementation traverses the row, column and section of a marked cell separately. These traversals contain overlapping cells and require repeated coordinate and candidate index calculations.

### Optimization

Precompute the candidate-array offsets of the 20 distinct peers of each Sudoku cell.

Store these offsets in a shared lookup table that is initialized once at program startup.

Replace the three overlapping traversals in `mark()` with a single traversal of the precomputed offsets.

- Candidate elimination checks per call: 36 → 29.
- Reduction in candidate elimination checks: 19.44%.
- Additional memory required: 3,240 bytes.
- The solving algorithm and rollback semantics remain unchanged.

### Relevant lecture concepts

- Precomputation (slide 57).
- Initialization outside frequently executed code.
- Elimination of redundant computations.
- Trade-off between computation and memory accesses.

### Expected results

An overall performance improvement of approximately 1–3% was expected due to fewer redundant checks, branches and arithmetic operations.

However, additional lookup-table accesses could offset some of these savings.

### Benchmark configuration

- Machine: g0
- CPU: Intel Xeon E-2388G
- Compiler: GCC 14.2.0
- Compiler flags: `-g -O2`
- Workload: Generation of 1,000 Sudoku puzzles
- Random seed: 42
- Repetitions: 5
- Baseline commit: `fd413cf`
- Optimized commit: `cf1c076`
- Date: 2026-12-13

### Measured results

| Metric | Baseline | Optimized | Reduction |
|---|---:|---:|---:|
| CPU cycles | 22,408,936,742 | 22,274,504,762 | 0.60% |
| Instructions | 44,655,419,681 | 44,567,958,932 | 0.20% |
| Branches | 10,723,627,948 | 10,649,171,010 | 0.69% |
| Branch misses | 380,068,972 | 376,414,639 | 0.96% |
| Runtime | 4.78446 s | 4.75736 s | 0.57% |
| IPC | 1.99 | 2.00 | — |

Overall cycle-based speedup: 1.006×.

### Profiling results

| Function | Initial profile | Optimized profile |
|---|---:|---:|
| `mark()` | 5.87% | 4.61% |

The relative share of sampled cycles attributed to `mark()` decreased by 21.47%.

This comparison is preliminary because the initial profile was collected without a fixed random seed. The percentages describe relative cycle shares, not absolute function execution times.

### Correctness verification

- All 28 application tests passed locally.
- All 28 application tests passed on g0.
- The 1,000 generated puzzles were byte-for-byte identical to the baseline when using seed 42.

### Discussion

The optimization produced a small positive performance improvement, although it was below the expected 1–3%.

Possible explanations:

- The original function represents a relatively small fraction of total execution time (Amdahl's law).
- GCC already optimizes arithmetic involving constant divisors and multipliers.
- Additional lookup-table accesses offset some of the computational savings.
- Reducing source-level operations does not necessarily produce a proportional reduction in CPU cycles.

### Conclusion

The optimization provisionally improves overall performance while preserving the tested program behavior. Retain it for further evaluation on fixed solving datasets and in combination with subsequent optimizations.
