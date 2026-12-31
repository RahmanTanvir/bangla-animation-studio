---
name: rendering-encoding
description: Render and encode YouTube-ready 1080p MP4 masters reliably on CPU cloud runners within memory and time budgets.
---

# Rendering Encoding

## Instructions
Render via `npx remotion render` (`--concurrency=2`, `--codec=h264`, `--crf=20`, `--pixel-format=yuv420p`, 24fps) and remux with `+faststart` for instant streaming.

## Examples
- Command: `npx remotion render src/index.ts EpisodeComp out/final.mp4 --concurrency=2 --crf=20 --pixel-format=yuv420p`.

## Best Practices
- Render per-scene chunks for episodes >5 minutes so GitHub Actions checkpoints survive transient runner hiccups.

## Common Mistakes
- Using `--concurrency=8` on a 2–4 vCPU runner, causing Chromium OOM crashes.

## Quality Benchmarks
- 1920x1080, 24fps, H.264 High Profile, AAC 192kbps 48kHz, `moov` atom at front (`faststart`).

## Test Cases
- 1. Inspect rendered MP4 with `ffprobe` to verify codec, resolution, fps, pixel format, and duration.

## Fallback Strategies
- If Chromium headless render stalls, retry with `--gl=angle --angle-renderer=swiftshader` and `--concurrency=1`.
