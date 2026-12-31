---
name: automated-quality-assurance
description: Execute automated technical, linguistic, visual, and policy QA gates before any video reaches human approval.
---

# Automated Quality Assurance

## Instructions
Run `pipelines/qa_validator.py`: verify manifest schema, `ffprobe` streams, loudness (`-14 +/- 1.5 LUFS`), true peak (`<= -1.0 dBTP`), viseme coverage, subtitle sync, black-frame detection (`blackdetect`), and log to `qa_runs`.

## Examples
- QA detects `-19.2 LUFS` on `ep_0001` -> marks `QA_FAILED` -> triggers `audio_master.py` re-master -> re-runs QA -> `PASSED`.

## Best Practices
- Auto-remediate deterministic failures (loudness, missing faststart) once before escalating to human review.

## Common Mistakes
- Shipping a video with silent audio channels, desynced subtitles, or broken Bangla glyphs.

## Quality Benchmarks
- Zero QA-failed videos reaching `AWAITING_APPROVAL`; every QA run logged with exact `video_sha256`.

## Test Cases
- 1. Inject a clipped audio fixture and verify QA blocks it. 2. Verify valid mastered fixture passes.

## Fallback Strategies
- If automated visual inspection detects rendering artifacts, render diagnostic contact sheet frames and pause for inspection.
