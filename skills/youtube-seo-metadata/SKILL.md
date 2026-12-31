---
name: youtube-seo-metadata
description: Craft high-CTR Bangla titles, natural descriptions, chapters, tags, and localization metadata.
---

# Youtube Seo Metadata

## Instructions
Generate `metadata.json` with <=70-char Bangla title (hook + `|` + story title), 2-paragraph emotional synopsis, timestamps/chapters, community comment question, and relevant Bangla storytelling tags.

## Examples
- Title: `আব্বার পুরনো ট্রাংকে যে চিঠিটা ছিল | শেষ বিকেলের ডাক (পুরা গল্প)`.

## Best Practices
- Match title promise honestly to the first 15 seconds of the video; avoid clickbait that tanks 30-second retention.

## Common Mistakes
- Keyword-stuffing descriptions or misleading titles that trigger viewer drop-off and YouTube spam filters.

## Quality Benchmarks
- Title <=75 chars; description includes chapters + comment CTA; `metadata_sha256` hashed for approval gate.

## Test Cases
- 1. Validate metadata JSON schema, character limits, and non-empty Bangla title/description.

## Fallback Strategies
- Generate 2 title candidates for owner selection during the approval review step.
