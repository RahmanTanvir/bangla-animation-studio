---
name: thumbnail-design
description: Design high-CTR, emotionally compelling 1280x720 thumbnails with expressive characters and crisp Bangla typography.
---

# Thumbnail Design

## Instructions
Compose 1280x720 PNG/JPG (<2 MB) combining a high-contrast emotional close-up, warm/cool lighting split, and 2–4 bold Bangla words (`Noto Sans Bengali Bold` with dark stroke + drop shadow) avoiding bottom-right timestamp zone.

## Examples
- Split frame: elderly mother holding an old lantern on left (warm amber), empty doorway on right (cool blue), bold 3-word Bangla hook top-left.

## Best Practices
- Test legibility at 320px mobile width; never clutter with >5 words or tiny text.

## Common Mistakes
- Copying competitor thumbnails, using illegible thin Bangla fonts, or placing text behind YouTube's duration badge.

## Quality Benchmarks
- 1280x720, <2 MB, clear focal face, legible Bangla text at 25% zoom; SHA-256 recorded for approval gate.

## Test Cases
- 1. Verify dimensions (1280x720) and file size (<2 MB) via Pillow. 2. Downscale to 320x180 preview for legibility check.

## Fallback Strategies
- Generate 2 thumbnail variants via Pillow composition over scene stills if Nano Banana daily quota is paused.
