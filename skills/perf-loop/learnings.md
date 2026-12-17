# perf-loop — learnings log

Append-only. Dated entries. Each entry gets one of three fates on consolidation: **apply**
(promote into `SKILL.md` body), **capture** (keep here), **dismiss**.

## Format

```
## YYYY-MM-DD — <one-line context>
- <observation>
- <natural-language critique: "When X, naive approach produces Y because Z — do W instead">
```

## 2026-12-17 — seeded
- Restored full 7-step loop (target isolation, multi-run baseline with variance, single-change discipline, identical rerun, correctness check, cache/resource footprint, honest keep/revert gate) plus anti-patterns for public release.
