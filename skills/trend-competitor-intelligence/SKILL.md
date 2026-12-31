---
name: trend-competitor-intelligence
description: Track trending Bangladeshi social/family themes, competitor packaging patterns, and audience demand without copying.
---

# Trend Competitor Intelligence

## Instructions
Use `yt-dlp --flat-playlist --dump-json` (metadata only) and Google Trends (`geo=BD`) to log high-velocity themes, title hooks, and episode formats into `analytics/`.

## Examples
- Identify rising monsoon/Eid family themes across Bangla drama channels (`@BulbulIslam-BM`, `Wahid Creation`, `Ghorer Alap`) while generating 100% original story premises.

## Best Practices
- Analyze structural patterns (hook length, emotional tension, comment prompts) rather than copying plots or titles.

## Common Mistakes
- Scraping copyrighted videos for reuse; chasing viral kids' cartoons instead of our adult/family realistic drama niche.

## Quality Benchmarks
- Weekly brief with >=5 original validated story angles and <15% title/plot overlap with any competitor.

## Test Cases
- 1. Run metadata fetch on public channel feed. 2. Verify originality filter rejects near-duplicate titles.

## Fallback Strategies
- If YouTube Data API quota is exhausted, fall back to Google Trends RSS + cached competitor benchmarks.
