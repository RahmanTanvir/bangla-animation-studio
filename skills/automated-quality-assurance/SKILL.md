---
name: automated-quality-assurance
description: Execute automated narrative retention, technical A/V, visual, and policy QA gates before any video reaches human approval.
---

# Automated Quality Assurance

## Instructions
Run both narrative and technical QA gates in order:
1. **Pre-Production Narrative Gate (`pipelines/story_qa.py`):** Verify sharp non-generic cold hook, >=8 min estimated runtime (`>=480s`), scene-to-scene `transition_hook_bn` on every non-final scene, and `ending_twist_bn` + `next_episode_tease_bn` for serialized parts.
2. **Post-Render Technical Gate (`pipelines/qa_validator.py`):** Verify manifest JSON Schema, `ffprobe` streams, `-14 +/- 1.5 LUFS` loudness, `<= -1.0 dBTP` true peak, Rhubarb viseme coverage, Bangla Unicode subtitle legibility, and zero thumbnail face overlap.

## Examples
- Pre-production rejection: 60-second script with small-talk hook and no twist -> `story_qa.py` blocks production before spending TTS or render compute.

## Best Practices
- Fail fast at script stage before generating audio/video; visually inspect a rendered frame + thumbnail PNG before approval handoff.

## Common Mistakes
- Skipping script retention checks and only validating FFmpeg/LUFS after rendering.

## Quality Benchmarks
- 100% of episodes pass `story_qa.py` AND `qa_validator.py` before reaching `AWAITING_APPROVAL`.

## Test Cases
- `pytest tests/test_story_qa.py tests/test_skills_and_pipelines_phase5.py`.

## Fallback Strategies
- Auto-remediate loudness/vignette defects once; escalate narrative or creative failures for rewrite before rendering.
