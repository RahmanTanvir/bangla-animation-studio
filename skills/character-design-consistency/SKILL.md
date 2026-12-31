---
name: character-design-consistency
description: Design and maintain reusable layered 2D/2.5D character rigs with consistent proportions, palettes, and expressions.
---

# Character Design Consistency

## Instructions
Store each character under `assets/characters/<char_id>/` with canonical model sheet, hex palette, and layered SVG/PNG parts: torso, head, eyes (open/blink/sad/angry), brows, arms, and 9 Rhubarb mouth visemes (`A`–`H`, `X`).

## Examples
- Character `char_rafiq_father`: warm olive skin tone, silver-streaked hair, cream cotton panjabi, 9 SVG mouth shapes aligned to facial anchor `(x: 120, y: 185)`.

## Best Practices
- Lock color hex codes and stroke weights across all outfits; register every asset SHA-256 in `db/studio.db` (`assets` table).

## Common Mistakes
- Generating a brand-new inconsistent AI face per scene, causing jarring identity drift.

## Quality Benchmarks
- 100% consistent facial anchor coordinates across all 9 visemes; zero transparent-edge halo artifacts.

## Test Cases
- 1. Render 9-viseme contact sheet in Remotion and verify alignment. 2. Verify asset registered in SQLite.

## Fallback Strategies
- When adding a new secondary character quickly, adapt a modular base rig template with distinct hair, wardrobe, and palette.
