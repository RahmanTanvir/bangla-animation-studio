---
name: screenplay-dialogue-writing
description: Write natural colloquial Bangladeshi Bangla (bn-BD) dialogue structured for expressive TTS and crisp lip-sync.
---

# Screenplay Dialogue Writing

## Instructions
Convert story beats into `manifests/<ep_id>/script.json` with speaker IDs, `text_bn`, optional `pronunciation_override`, `emotion`, and `pause_after_ms`.

## Examples
- Line: `{"speaker_id": "amma", "text_bn": "বাবা, একটু বস না, চা-টা ঠান্ডা হয়ে গেল।", "emotion": "warm", "pause_after_ms": 450}`.

## Best Practices
- Keep lines 6–14 words; use `।` and `,` for breathing rhythm; match dialect to character age and rural/urban background.

## Common Mistakes
- Long 40-word monologues without punctuation that cause flat TTS delivery and desynced subtitles.

## Quality Benchmarks
- Average line duration 2.0–4.5s; 100% valid `episode_manifest.schema.json` dialogue objects.

## Test Cases
- 1. Validate script JSON against `schemas/episode_manifest.schema.json`. 2. Check max word count per line <=18.

## Fallback Strategies
- If TTS mispronounces a regional contraction, populate `pronunciation_override` while preserving clean subtitle text.
