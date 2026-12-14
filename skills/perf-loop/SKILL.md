---
name: perf-loop
description: >
  Encodes the measure -> ONE change -> remeasure -> keep/revert discipline for
  performance optimization work, seeded from the Dean/Ghemawat "measure before you
  optimize" culture and Google's public Abseil "Performance Tips"
  (https://abseil.io/fast/hints.html). Use when asked to "optimize", "make X faster",
  "speed up", "reduce latency/memory/cache footprint", or before claiming any
  performance win. Do NOT use for correctness bugs unrelated to speed/resource use.
effort: medium
allowed-tools: Read, Glob, Grep, Bash, Edit, Write, TodoWrite
metadata:
  version: "1.0.0"
  author: eprouveze
---

# /perf-loop — Measure, ONE Change, Remeasure, Keep or Revert

Seeded from Google's public Abseil **Performance Tips** (`https://abseil.io/fast/hints.html`) and Jeff Dean / Sanjay Ghemawat's optimization discipline:
- **Measure before you optimize:** Use a profiler or microbenchmark to find where time or memory actually goes before editing code.
- **Microbenchmarks are the unit of the loop:** Cover the exact hot path being changed so every claim has a baseline and a regression guard.
- **Cache/memory footprint matters as much as CPU:** Compact data structures, fewer allocations, and reduced data movement often beat micro-tweaks.
- **Production-realistic conditions:** Benchmark against representative data sizes, not toy inputs.

## When NOT to Use
- Correctness fixes with no performance angle (use normal debugging / `/second-opinion`).
- Speculative rewrites of code that has never been profiled as a bottleneck.

---

## The Loop (Non-Negotiable Order)

### Step 1 — Pick ONE Concrete, Isolatable Target
- Must be **isolatable** (no live network calls or concurrent shared state), **deterministic-enough** (control warm caches and report variance), and **representative** of real hot-path cost.
- Do not start with noisy end-to-end network benchmarks; decompose to the smallest deterministic unit first.

### Step 2 — Record Baseline
Write or run the microbenchmark and record the exact baseline numbers (`p50`/`p95` latency, allocations, or memory footprint) before changing any code.

### Step 3 — Make ONE Change
Apply a single isolated optimization hypothesis. Never bundle three unrelated changes into one benchmark pass.

### Step 4 — Remeasure & Compare
Run the identical benchmark under identical conditions and compare against Step 2.

### Step 5 — Keep or Revert
- **Keep** only if the improvement is measurable above noise and all correctness tests still pass.
- **Revert immediately** if neutral, slower, or inconclusive. Never keep speculative complexity.
