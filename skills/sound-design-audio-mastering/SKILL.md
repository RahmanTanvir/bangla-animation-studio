---
name: sound-design-audio-mastering
description: Layer ambient environments, subtle foley SFX, ducked emotional BGM, and master final mix to -14 LUFS.
---

# Sound Design Audio Mastering

## Instructions
Combine dialogue stem, scene-timed CC0 SFX (rain, teacup clink, crickets, footsteps), and gentle royalty-free BGM ducked -18 dB under speech, then master with `pipelines/audio_master.py:master_audio_lufs()`.

## Examples
- FFmpeg filtergraph ducks BGM whenever voice stem is active, followed by `loudnorm=I=-14:TP=-1.0:LRA=11` at 48kHz stereo.

## Best Practices
- Keep dialogue 12–18 dB louder than ambience/BGM; verify every SFX/BGM asset has documented CC0/royalty-free license in `assets` table.

## Common Mistakes
- Overpowering BGM that drowns out emotional Bangla dialogue or abrupt un-faded music cuts.

## Quality Benchmarks
- Integrated loudness `-14.0 +/- 1.5 LUFS`; True Peak `<= -1.0 dBTP`; zero audio clicks or clipping.

## Test Cases
- 1. Run `master_audio_lufs()` and assert `pipelines/qa_validator.py:evaluate_audio_and_visemes()` passes.

## Fallback Strategies
- If ducking filter fails on short clips, apply static -20 dB BGM bed with 1.5s fade-in/fade-out before `loudnorm`.
