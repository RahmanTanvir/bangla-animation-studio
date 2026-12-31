---
name: environment-background-design
description: Create authentic painterly Bangladeshi environments split into foreground, midground, and sky layers for 2.5D parallax.
---

# Environment Background Design

## Instructions
Generate cohesive 16:9 painterly backgrounds via Nano Banana (within AI Pro quota) or layered SVG, then split/compose parallax planes (`bg_sky`, `bg_mid`, `fg_frame`) with matching time-of-day grading.

## Examples
- Environment `env_village_veranda_monsoon`: tin-roof eaves, wet brick courtyard, banana leaves swaying in midground, slate-blue rain clouds.

## Best Practices
- Maintain consistent illustration line-weight and painterly brushwork across scenes; design reusable day/dusk/night lighting variants.

## Common Mistakes
- Using generic Western living rooms or clashing photorealistic stock photos behind 2D illustrated characters.

## Quality Benchmarks
- Minimum 1920x1080 resolution; consistent art style score; reusable across >=3 episodes with lighting/prop swaps.

## Test Cases
- 1. Check image resolution >=1920x1080 via Pillow. 2. Verify day/night LUT overlay renders cleanly.

## Fallback Strategies
- If daily image generation quota is reached, reuse verified library environments with new camera crops, time-of-day lighting, and prop layers.
