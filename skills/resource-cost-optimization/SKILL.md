---
name: resource-cost-optimization
description: Enforce strict $0 incremental spend, track all free-tier quotas, and optimize asset reuse without visual repetition.
---

# Resource Cost Optimization

## Instructions
Log every API call, image generation, Flow credit, and CI minute to `cost_ledger`; check remaining quotas before starting a run; maximize layered rig + lighting-variant reuse.

## Examples
- Pre-flight check: `daily_images_used=8/40`, `monthly_flow_credits=120/800`, `incremental_spend=$0.00` -> GREEN.

## Best Practices
- Hard-block any paid API fallback (`STUDIO_ALLOW_PAID_BILLING=false`); prioritize deterministic CPU Remotion over expensive video generation.

## Common Mistakes
- Silently falling back to paid Gemini TTS (especially after Jan 1, 2027 rate increase) or exhausting Flow credits on routine dialogue shots.

## Quality Benchmarks
- $0.00/day unauthorized spend; >=70% asset reuse across episodes with fresh camera/lighting/prop combinations.

## Test Cases
- 1. Verify `config/secrets_loader.py` rejects `max_daily_spend_usd > 0` when paid billing is disabled.

## Fallback Strategies
- If any daily free quota hits 90%, automatically shift to cached assets + Edge TTS fallback and log a quota alert.
