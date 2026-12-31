---
name: video-editing-composition
description: Assemble multi-scene episodes with rhythm, reaction beats, title cards, end-screen space, and clean pacing.
---

# Video Editing Composition

## Instructions
Sequence scenes in Remotion with intentional 300–600ms emotional breathing pauses between lines, subtle ambient crossfades, and a clean 15-second end-screen layout reserving space for YouTube cards.

## Examples
- Scene 1 (Veranda hook, 12s) -> 0.5s warm crossfade -> Scene 2 (Kitchen conversation, 45s) -> ... -> End card (15s).

## Best Practices
- Cut on emotional beats rather than strictly on sentence endings; vary scene length to prevent monotonous rhythm.

## Common Mistakes
- Dead 3-second silences or abrupt mid-breath cuts between scenes.

## Quality Benchmarks
- Total episode runtime within +/-15% of target; zero black-frame glitches between scenes.

## Test Cases
- 1. Probe assembled MP4 streams to confirm continuous audio/video timestamps with zero gaps.

## Fallback Strategies
- If Remotion multi-scene composition exceeds RAM on a long compilation, render per-scene MP4 chunks and concatenate via FFmpeg.
