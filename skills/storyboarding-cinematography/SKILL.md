---
name: storyboarding-cinematography
description: Translate scripts into shot lists with varied framing, purposeful camera motion, lighting moods, and transitions.
---

# Storyboarding Cinematography

## Instructions
Assign every scene in `manifest.json` a `shot_type` (`establishing`, `wide`, `medium`, `close_up`, `over_shoulder`), `movement` (`slow_zoom_in`, `pan_left`, `parallax_drift`), `time_of_day`, and `transition_out`.

## Examples
- Emotional reveal uses `close_up` + `slow_zoom_in` (1.00 -> 1.08 scale over 4s) + warm tungsten vignette + `crossfade`.

## Best Practices
- Never hold a static frame >7 seconds; use wide shots to establish geography and close-ups for emotional beats.

## Common Mistakes
- Center-framing every character at identical scale for 5 minutes straight.

## Quality Benchmarks
- At least 4 distinct shot types per episode; average shot duration 3.5–6.5 seconds.

## Test Cases
- 1. Run manifest linter verifying no consecutive identical static shots exceed 7 seconds.

## Fallback Strategies
- Apply rule-based camera choreography defaults (wide -> medium -> close-up -> reaction) if manual storyboard overrides are absent.
