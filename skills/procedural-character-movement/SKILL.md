---
name: procedural-character-movement
description: Drive natural idle breathing, blinking, head nods, eye-darts, and expressive hand gestures procedurally from audio energy.
---

# Procedural Character Movement

## Instructions
Compute deterministic per-frame procedural motion in Remotion: sinusoidal chest breathing (0.28 Hz), pseudo-random blinks every 3–5s, subtle head bob synced to speech RMS envelope, and emotion-mapped eyebrow/posture presets.

## Examples
- When `emotion === 'sad'`, lower head tilt by +4 deg, slow breathing cadence, and switch eye sprite to `eyes_soft_down`.

## Best Practices
- Seed all pseudo-random timers from `scene_id + character_id` so renders are 100% deterministic.

## Common Mistakes
- Robotic constant-speed bobbing or frantic blinking every 0.5 seconds.

## Quality Benchmarks
- Visible natural idle life in every shot; zero jitter or limb detachment at anchor joints.

## Test Cases
- 1. Render 3-second close-up and verify blink, breathing, and head-tilt keyframes across frames.

## Fallback Strategies
- Fall back to gentle breathing + blink + emotion pose crossfades if audio RMS envelope file is missing.
