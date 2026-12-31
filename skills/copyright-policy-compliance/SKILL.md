---
name: copyright-policy-compliance
description: Enforce 100% original IP, verified asset licensing, and YouTube 2025–2026 inauthentic/synthetic-content compliance.
---

# Copyright Policy Compliance

## Instructions
Verify every asset in `db/studio.db` (`assets.license` in `ORIGINAL`, `CC0`, `ROYALTY_FREE_VERIFIED`), check story originality against archive, and set YouTube `containsSyntheticMedia` flag appropriately.

## Examples
- Pre-approval compliance report confirms: original script, original character rigs, CC0 rain/piano stems, and accurate AI disclosure.

## Best Practices
- Maintain an auditable license ledger for every BGM and SFX file; ensure visual/narrative variety to satisfy YouTube's July 2025 inauthentic-content policy.

## Common Mistakes
- Downloading unverified 'copyright-free' YouTube audio or reusing identical background loops across episodes.

## Quality Benchmarks
- 100% assets licensed & hashed; zero copyright claims; policy checklist signed off in `qa_runs`.

## Test Cases
- 1. Assert every asset referenced in `manifest.json` exists in `assets` table with approved license.

## Fallback Strategies
- If any audio stem lacks verifiable license provenance, immediately swap with a verified CC0 asset or procedural FFmpeg ambience.
