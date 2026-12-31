---
name: channel-analytics
description: Ingest YouTube Analytics & Data API metrics at 24h, 72h, 7d, and 28d intervals into `db/studio.db`.
---

# Channel Analytics

## Instructions
Pull views, impressions, CTR, average view duration, retention curve drop-offs, likes, comments, and subscriber delta into `channel_analytics` table and sync summary row to Google Sheets.

## Examples
- 72h snapshot for `ep_0001`: 4.2% CTR, 54% AVD, sharp drop at 0:22 -> flagged for hook pacing review.

## Best Practices
- Track 30-second retention and CTR separately (thumbnail/title drives CTR; cold hook & voice pacing drive retention).

## Common Mistakes
- Judging episode quality solely by raw 24-hour views without normalizing for impressions and CTR.

## Quality Benchmarks
- 100% of published episodes logged at 24h/7d/28d; actionable drop-off timestamp recorded.

## Test Cases
- 1. Insert mock analytics snapshot into SQLite and verify retention/CTR aggregation query.

## Fallback Strategies
- If YouTube Analytics API has 48h lag, use YouTube Data API public stats for 24h early checks and backfill Analytics at 72h.
