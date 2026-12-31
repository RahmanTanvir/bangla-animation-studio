---
name: studio-management-orchestration
description: Orchestrate the daily end-to-end Bangla animation pipeline, state machine, checkpoints, and human approval handoff.
---

# Studio Management Orchestration

## Instructions
Run the episode state machine (`RESEARCH -> SCRIPTING -> ASSET_PREP -> VOICE_GEN -> ANIMATION -> RENDERING -> QA_PENDING -> AWAITING_APPROVAL -> APPROVED -> PUBLISHED`) tracked in `db/studio.db`. Never skip QA or human approval.

## Examples
- Daily cron triggers `ep_0001_briksher_chaya`, checkpoints after voice and render, pauses at `AWAITING_APPROVAL`, and notifies owner with Drive preview link + SHA-256.

## Best Practices
- Persist state after every stage; resume from last completed checkpoint on failure; log every provider call to `cost_ledger`.

## Common Mistakes
- Re-running expensive renders from scratch on minor metadata edits; bypassing `pipelines/approval_gate.py`.

## Quality Benchmarks
- 100% deterministic resume from checkpoint; zero unapproved uploads; <45 min total cloud wall-clock per 5-min episode.

## Test Cases
- 1. Kill pipeline mid-render and verify clean resume. 2. Verify upload blocks when `status != APPROVED`.

## Fallback Strategies
- If daily run misses window due to upstream quota, pause cleanly, alert owner, and queue for next 5-hour quota refresh.
