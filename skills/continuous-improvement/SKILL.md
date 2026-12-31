---
name: continuous-improvement
description: Run disciplined A/B creative experiments and iteratively refine studio skills based on real audience data.
---

# Continuous Improvement

## Instructions
Log structured hypotheses in `experiments` table (testing one variable at a time: hook style, thumbnail contrast, voice pacing, episode length), evaluate after 7 days, and update relevant `SKILL.md` rules.

## Examples
- Experiment #1: Cold dialogue hook vs. narrator hook -> +11% 30s retention -> update `original-bangla-storytelling/SKILL.md`.

## Best Practices
- Change only one major variable per experiment; require >=3 episodes per cohort before permanently rewriting studio rules.

## Common Mistakes
- Overreacting to a single underperforming video by changing art style, voice, and length simultaneously.

## Quality Benchmarks
- At least 1 documented experiment every 2 weeks; measurable upward trend in 30s retention and CTR.

## Test Cases
- 1. Record a sample experiment in `db/studio.db` and verify queryable outcome history.

## Fallback Strategies
- Before sufficient channel data exists (<10 episodes), benchmark against qualitative pilot reviews and niche averages.
