---
name: bangla-voice-direction
description: Generate expressive, natural Bangladeshi Bangla (`bn-BD`) character voiceovers with distinct voices and pacing.
---

# Bangla Voice Direction

## Instructions
Primary: Gemini TTS (`gemini-3.8-flash-tts`, `bn-BD` GA Free Tier) with emotion/persona style prompts. Fallback: Edge TTS (`bn-BD-PradeepNeural`, `bn-BD-NabanitaNeural`) with per-character rate/pitch offsets.

## Examples
- Narrator: warm reflective pace (`-5%` rate); Elderly mother: gentle softer pitch; Young protagonist: natural conversational cadence.

## Best Practices
- Apply `config/bn_pronunciation_dict.json` before synthesis; generate line-by-line WAVs so pacing pauses are exact.

## Common Mistakes
- Synthesizing an entire 5-minute script in one monolithic call, causing monotone drift and impossible per-line retakes.

## Quality Benchmarks
- Natural `bn-BD` pronunciation; zero clipping; distinct recognizable voice profile per speaking character.

## Test Cases
- 1. Verify every dialogue line produces a non-empty WAV >0.4s. 2. Verify no paid-tier API call is triggered.

## Fallback Strategies
- If Gemini TTS Free Tier rate-limits, automatically fall back to Edge TTS on GitHub Actions or queue retry after backoff.
