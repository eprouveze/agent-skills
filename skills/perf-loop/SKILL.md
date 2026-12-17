---
name: perf-loop
description: "Measure -> ONE change -> remeasure -> keep/revert optimization loop. Use when asked to 'optimize', 'make X faster', 'speed up', 'reduce latency/memory', or before claiming a perf win. Skip pure correctness bugs."
allowed-tools: Read, Glob, Grep, Bash, Edit, Write, TodoWrite
user-invocable: true
effort: medium
metadata:
  author: Emmanuel Prouveze
  version: "1.1.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-12-17"
---

# /perf-loop — Measure, ONE Change, Remeasure, Keep or Revert

Seeded from Google's public Abseil **Performance Tips** (`https://abseil.io/fast/hints.html`) and Jeff Dean / Sanjay Ghemawat's optimization discipline:
- **Measure before you optimize:** Use a profiler (`pprof`, `perf`, language profiler) or microbenchmark to see where time and memory actually go before touching code.
- **Microbenchmarks are the unit of this loop:** Cover the exact hot path being changed to verify impact and guard against regressions.
- **Cache/memory footprint matters as much as CPU:** Compact data structures, fewer per-element allocations, hot/cold field splitting, and lower data movement often beat instruction tweaks.
- **Production-realistic conditions:** Benchmark representative data sizes with production flags, never toy inputs.

## When to Activate

Activate when:
- Asked to "optimize this", "make X faster", "reduce memory/cache footprint", or "why is this slow".
- Before claiming any performance improvement in a PR, benchmark, or report.
- Before deciding whether to keep or revert a performance-motivated change.

Do **NOT** activate for:
- Correctness fixes with no performance angle (use normal debugging or `/second-opinion`).
- "This looks slow" speculation without a measurable target or benchmark.
- Speculative rewrites of code never profiled as a bottleneck.

## The Loop (Non-Negotiable Order)

### Step 1 — Pick ONE Concrete, Isolatable Target
Requirements (all mandatory):
- **Isolatable:** Benchmarkable without live network calls, external service dependencies, or shared mutable state touched concurrently.
- **Deterministic-enough:** Control noisy factors (warm caches identically each run, report variance) or choose a cleaner unit.
- **Representative of real cost:** Prefer a function proven hot by profiling or call-site frequency over contrived microbenchmarks.

Do **not** pick a noisy end-to-end pipeline as your first target (e.g. a full request spanning network + git + subprocesses). Decompose to the smallest deterministic unit first; measure end-to-end only as an explicit follow-up task.

### Step 2 — Establish the Baseline, BEFORE Any Change
Write or reuse a microbenchmark harness exercising the target in isolation. Run it **multiple times** (3+ runs minimum) before editing code and record:
- Exact numbers (wall-clock p50/p95, bytes read/written, allocations, or cache misses) — never vibes.
- Variance across runs (stdev or min/max) — a single run proves nothing.
- Exact inputs and environment used so the run is reproducible.

Persist or commit the harness before editing the target so the baseline stays reproducible.

### Step 3 — Make Exactly ONE Change
One hypothesis per iteration — never bundle refactoring, data-structure changes, and caching into one pass. Multiple changes belong in sequential iterations, each with its own baseline, change, remeasure, and decision; otherwise gains and regressions mask each other.

### Step 4 — Rerun the SAME Benchmark
Use the identical harness, inputs, iteration count, and repeat runs as Step 2. If you discover a flaw in the benchmark, fix the benchmark first, then rerun **both** before and after cleanly.

### Step 5 — Run a Correctness / Regression Check
The optimization must preserve behavior (unless an edge-case tradeoff is explicitly disclosed):
- Run existing tests covering the target.
- If none exist, write a minimal correctness check covering normal cases and boundary/empty/malformed inputs.
- Disclose **any** behavior delta explicitly — never paper over subtle edge-case changes.

### Step 6 — Check Cache & Resource Footprint (Where Meaningful)
When the target touches disk, network, or heap allocation, also measure before/after bytes read/written, allocation counts, or peak RSS alongside wall-clock latency.

### Step 7 — Decide: Keep or Revert on Real Numbers
- **Keep** only if the improvement sits clearly outside baseline variance (e.g. `1.0ms ± 0.1` -> `0.95ms ± 0.15` is noise, not a win), correctness checks pass, and any disclosed behavior delta is acceptable.
- **Revert** if gains are noise-level, neutral, slower, or fail correctness. **Reverting is a valid, expected outcome** — keep the benchmark harness and honest before/after record rather than manufacturing a fake win.

## What "Done" Looks Like

At the end of an iteration, persist:
1. The reusable benchmark harness.
2. The correctness/regression check or test output.
3. A brief results record: target chosen and why, before numbers (run count + variance), the single change made, after numbers, correctness result, any behavior delta, resource/cache metrics, and keep/revert decision.
4. The code change itself, **only if kept** (e.g. replacing an unbounded whole-file read with a bounded tail read after proving ~10x speedup, lower byte I/O, and passing edge-case tests).

## Anti-Patterns

- **Skipping the baseline** — "I optimized it, it's faster" without before-numbers is a guess in a lab coat.
- **Bundling changes before measuring** — makes attribution and partial reverts impossible.
- **Editing the benchmark mid-flight** — invalidates the comparison.
- **Reporting noise as a win** — overlapping before/after variance ranges are inconclusive.
- **Skipping correctness checks** — caching stale data, tail-reads missing edge cases, and batching bugs break production silently.
- **Optimizing unmeasured code** — intuition about hot paths is wrong often enough that profiling comes first.
