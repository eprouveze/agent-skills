---
name: video-review
description: "Post-render visual quality audit (Hook, Readability, Motion continuity, Variety, Duration Fidelity; target 8+/10). Use on '/video-review', 'review video', 'audit render', 'score this video'."
allowed-tools: Bash, Read
user-invocable: true
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
---

# /video-review — Post-Render Video Quality Gate

Automated post-render visual review for any generated MP4 (Remotion, HyperFrames, ffmpeg, or AI video pipelines). Prevents silent visual defects — blank hooks, text mud across crossfades, static screen freezes >2.5s, low resolution, or A/V duration drift — from shipping unnoticed.

## Prerequisites

- Node.js 18+
- `ffmpeg` and `ffprobe` on `PATH`

## When to Use

- After rendering a video (`remotion render`, `hyperframes render`, or `ffmpeg`).
- Before publishing an MP4 or dispatching human evaluation.
- In CI or batch pipelines with `--strict` to enforce an `8.0/10` quality floor.

## Command

```bash
node scripts/review-video.mjs <video-path> [--manifest <manifest-path>] [--json] [--strict]
```

## Review Criteria & Scoring (0–10)

1. **Hook (0–3s):**
   - Opening frames must communicate immediately even muted.
   - Flags blank, flat, or low-complexity opening frames (`<15KB` JPEG).
2. **Readability:**
   - Checks resolution floor (`>= 1280x720`, recommends `1920x1080`).
   - Checks manifest caption `word_timings` against scene `duration_ms` so subtitles do not overflow scene boundaries.
3. **Motion Continuity:**
   - Runs `ffmpeg freezedetect=n=-50dB:d=2.5` across the render.
   - Flags static holds longer than `2.5s` without visual motion or camera drift.
4. **Variety & Narrative Arc:**
   - Estimates scene cuts via `select='gt(scene,0.08)'` and flags stagnant visual pacing.
5. **Duration Fidelity:**
   - When `--manifest` is passed, asserts:
     `abs(video_duration_s - sum(scene_durations_s)) <= 0.5s`
   - Flags missing audio streams when narrated scenes exist in the manifest.

## Outputs & Quality Gate Rule

Creates `<video>-review/` alongside the input video containing 18 extracted stills (`still-01.jpg`..`still-18.jpg`) and `contact-sheet-18.jpg`. Inspect the contact sheet visually alongside the numeric scores.

A video is **Ship-Ready** only when:
- Overall score is `>= 8.0 / 10.0`
- Zero `error`-severity duration, audio, or resolution violations exist
- Top identified timestamped issues are reviewed or resolved

## Cross-Harness Notes

- **Claude Code / Codex:** Run `node scripts/review-video.mjs <video> --strict` via Bash and inspect `contact-sheet-18.jpg` before declaring a render complete.
- **Antigravity (`agy`):** Invoke `review-video.mjs` via shell or `read_file` on the generated `contact-sheet-18.jpg`; pass `</dev/null` to any non-piped `agy -p` sub-calls.

## Gotchas

- **Temporary review directory:** `review-video.mjs` creates `<video>-review/` next to the video file; clean it up before committing to git.
- **Exit status without `--strict`:** By default the script exits `0` even when `passed: false` so JSON reports can be parsed; pass `--strict` in CI or automated gates to exit `1` on failure.
- **Manifest schema expectations:** `--manifest` expects `{ "scenes": [{ "duration_ms": ..., "word_timings": [...] }] }` (or `duration_estimate_s`).
