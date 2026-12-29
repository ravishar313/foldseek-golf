# How fast is the golfed program?

Measured on 29 December 2026, IST, on an Apple M5 Pro with 15 CPU cores and 48 GiB of memory. The machine ran macOS 27.2.1, arm64 CPython 3.9.6 and NumPy 2.0.2 with Accelerate. No GPU was used. Times below are elapsed milliseconds, shown as **median (minimum–maximum)**. Lower is better.

## What to take away

For one query from files, the small program was quicker than default Foldseek at 30 and 60 targets, similar at 90 and slower at 120 and 284. The crossover depends on query length, files, machine, settings and operating system. On 30 prepared queries against 284 domains, the original program using one thread produced the same 8,520 scores **54.4 times as fast**. The comparison uses ratios of median durations. With 15 threads and the same scoring Foldseek was **185.8 times as fast**. Default Foldseek took 573 ms for that batch and returned 1,000 hits after filtering and reranking.

## One query from PDB files

Both commands start as fresh processes with new output folders. Each time includes loading the query and targets, scoring and producing results. Python emits text to a pipe. Foldseek writes a TSV file and finishes its normal cleanup. Every point uses the same 147-residue query, d1asha_, and five timed runs. These are nested sets of distinct domains, sorted by a hash of each identifier. All 284 files from the SCOP regression archive were used. Their lengths range from 30 to 717 residues, with a median of 154.5. No query file is in this target set.

| Targets | Golfed Python | Default Foldseek | Foldseek, same scoring, 1 thread | Default hits |
|---:|---:|---:|---:|---:|
| 30 | 327.7 (325.3–345.8) | 688.9 (658.3–779.0) | 374.2 (334.3–386.1) | 7 |
| 60 | 521.8 (508.4–554.8) | 710.6 (668.9–1150.0) | 349.5 (338.3–430.2) | 8 |
| 90 | 700.5 (689.5–759.0) | 696.4 (671.7–738.3) | 366.1 (355.7–408.9) | 7 |
| 120 | 906.2 (888.1–930.3) | 733.4 (674.1–820.1) | 387.1 (375.2–420.1) | 8 |
| 284 | 1929.8 (1897.3–2005.9) | 726.2 (694.6–736.5) | 491.8 (454.9–515.6) | 24 |

Stock Foldseek used its default thread count of 15, candidate prefilter, significance filter and geometric reranking. It returned fewer hits. The matched run used --exhaustive-search 1 --sort-by-structure-bits 0 -e 1000000 --threads 1. It scored every target and matched every Python score. Native Foldseek still performs extra work, including statistical calculations and writing the result database. The timer covers the application workflow.

At 90 targets, the two default-command medians differed by 4.1 ms, less than the variation across runs. The native command with matching scoring was quicker at 60 targets. A default run spends time building the candidate index even on small folders. The Python entry scans every target with a Python loop over query positions and vectorized operations across each target. Work therefore builds up rapidly with more targets.

## Reusing encoded structures

The timer starts after the query and target structures have been encoded. The Python process is already loaded. A short harness calls the unchanged golf.score function on each pair and sorts the results. The shipped Python command handles one query at a time and has no persistent database. Foldseek starts a fresh search process on its native databases, builds any needed prefilter structures, and writes its native result database. Conversion to text is outside the timer and is used to check results. No separate persistent search index was created. This favors Python relative to starting its command for every query.

| Workload | Timed runs | Golfed Python | Default Foldseek | Same scoring, 1 thread | Same scoring, 15 threads | Default hits |
|---|---:|---:|---:|---:|---:|---:|
| 30 × 30 examples | 7 | 3553.4 (3507.0–3637.9) | 516.0 (453.6–730.9) | 197.7 (195.5–247.4) | 153.0 (138.9–221.7) | 834 |
| 30 × 300 copied targets | 3 | 36493.6 (35563.3–36657.9) | 748.7 (575.5–894.5) | 907.3 (879.4–926.3) | 234.3 (205.9–506.9) | 7610 |
| 30 × 284 separate SCOP domains | 3 | 34510.6 (34371.1–34718.7) | 573.1 (499.0–602.6) | 634.9 (632.0–635.8) | 185.7 (180.7–210.2) | 1000 |

The 300-target control uses ten renamed copies of every example. It changes the number of files while preserving the distribution of chain lengths. Use the 284 distinct domains for the main comparison. The 30 queries include 26 example domains and the two chains in each of 1TIM and 8TIM. The 30 × 30 run includes self matches.

## Startup and encoding checks

In seven runs, starting Python and importing the program took 132.5 ms at the median. Launching foldseek version took 11.0 ms. These are startup probes only. The default native workflow launches multiple subprocesses. The total setup cost also includes preparing the data and, by default, building a candidate index.

Encoding the 30 examples in an already loaded Python process took 61.4 ms. Foldseek createdb took 26.7 ms on one thread, including process startup and writing the database. For the original 30 example targets the median fresh command times for the shorter query were 301.6 ms in Python and 713.2 ms in default Foldseek. For 1timA, a longer query, the corresponding times were 397.6 ms and 687.1 ms.

## Checks and limitations

Sequential, randomized blocks avoided running the programs against each other at the same time. Trial zero was a warmup for each configuration. The filesystem cache was warm and no filesystem caches were flushed. The raw logs retain all repeats, including slow ones. There are only three timed runs for each large prepared batch. The comparisons are specific to these input sets and this Mac. Full database throughput and biological recall remain unmeasured.

All 51,162 amino acid letters and 51,162 structural letters in the independent set agreed with the Foldseek database. NumPy issued divide-by-zero, overflow and invalid-value warnings during matrix multiplication on some inputs. A separate diagnostic confirmed all matrix product entries were finite and the encoder output was identical with an independent einsum evaluation. The diagnostic is separate from the timing runs and leaves the application unchanged. The first SCOP warmup mixed warnings into the output parser and stopped before recording a timing. The completed run separates standard error from scores.

## Reproduce

The reference is [Foldseek 11](https://github.com/steineggerlab/foldseek/releases/tag/11-b853a93), commit b853a934220a12e4a1815dbc7640b88dc9f17c75. Use its source checkout and an executable reporting the same revision. The [public regression archive](https://github.com/steineggerlab/foldseek-regression/blob/ac2cd1fde9eac1d77cd46c1b6a778e49fe8f325a/data/scop.tar.gz) is pinned by the submodule in that release. Its SHA-256 is 8ffa8774e89af61072b4d19ddaf4614dc714007dfcffc79f5307c0af8afa7031.

Run the following in the repository with Python and NumPy. The scripts need no network access. The first line assumes the source checkout and local release binary are already available. Save new output under different filenames to preserve the measurements.

~~~sh
python3 bench.py /path/to/foldseek-src /path/to/foldseek > repeat-examples.jsonl
python3 bench_scop.py /path/to/foldseek-src /path/to/foldseek /path/to/scop.tar.gz > repeat-scop.jsonl
python3 check_multiply.py /path/to/scop.tar.gz
~~~

The raw logs are timings.jsonl for the examples and copies, and scop-results.jsonl for the distinct domains. The first row of each gives the tested hashes, flags and environment. The last row confirms completion. Exclude trial 0 and group by case, targets, query and mode. In the logs, stock uses Foldseek defaults, matched1 is the one-thread exhaustive control, matched uses the same control with 15 threads, and golf is the tiny program.
