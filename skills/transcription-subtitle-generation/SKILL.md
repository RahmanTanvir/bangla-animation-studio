---
name: transcription-subtitle-generation
description: Generate clean, accurately timed Bangla Unicode subtitles (SRT/VTT) and optional burned-in readability captions.
---

# Transcription Subtitle Generation

## Instructions
Derive exact line timings from assembled dialogue audio (plus `faster-whisper` verification for word-level alignment) and emit UTF-8 Bangla `.srt` rendered with `Noto Sans Bengali`.

## Examples
- SRT cue: `00:00:01,200 --> 00:00:04,050` / `আম্মা, চায়ের কাপটা টেবিলেই রাখলাম।` (max 2 lines, <=42 chars/line).

## Best Practices
- Preserve clean literary Bangla spelling from `text_bn` (not phonetic TTS overrides); add subtle dark pill backdrop for mobile legibility.

## Common Mistakes
- Auto-transcribing raw Whisper output directly without reconciling against the ground-truth Bangla script, introducing conjunct typos.

## Quality Benchmarks
- 100% Bangla Unicode accuracy against script; subtitle sync within +/-100ms; readable on 6-inch mobile screens.

## Test Cases
- 1. Verify SRT timestamps are strictly monotonic and non-overlapping. 2. Render frame and verify Bangla conjuncts render cleanly.

## Fallback Strategies
- If `faster-whisper` word alignment is unavailable, use exact line-level audio durations from `ffprobe` for SRT cues.
