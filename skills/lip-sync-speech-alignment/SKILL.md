---
name: lip-sync-speech-alignment
description: Extract frame-accurate mouth visemes from Bangla speech audio using Rhubarb Lip Sync phonetic recognition.
---

# Lip Sync Speech Alignment

## Instructions
Run `pipelines/audio_master.py:extract_visemes()` (`ffmpeg` -> 16kHz mono WAV -> `rhubarb -r phonetic -f json`) to map every spoken syllable to 9 standard Preston Blair visemes (`A`–`H`, `X`).

## Examples
- Input: `line_01.wav` (2.79s) -> Output: `line_01.visemes.json` with 17 timed `mouthCues` (`0.00–0.15: B`, `0.15–0.28: A`, ...).

## Best Practices
- Always use `-r phonetic` (not default English PocketSphinx) for Bangla; clamp viseme transitions to 24fps frame boundaries.

## Common Mistakes
- Using Rhubarb's default English recognizer on Bangla audio, which degrades mouth accuracy.

## Quality Benchmarks
- Lip-sync offset <=45ms; mouth returns cleanly to closed `X` during silences >120ms.

## Test Cases
- 1. Run `extract_visemes()` on Bangla test clip and assert `len(mouthCues) >= 6` and end state is `X`.

## Fallback Strategies
- If Rhubarb fails on a noisy clip, fall back to RMS amplitude-driven 4-shape mouth opening (`X/A/C/D`).
