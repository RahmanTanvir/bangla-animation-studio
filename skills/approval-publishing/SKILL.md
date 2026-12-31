---
name: approval-publishing
description: Enforce mandatory human approval locked to exact SHA-256 hashes before uploading to YouTube.
---

# Approval Publishing

## Instructions
Compute SHA-256 of `final.mp4`, `thumbnail.png`, and `metadata.json`; send preview package to owner; run `pipelines/approval_gate.py:verify_publish_approval()` immediately before YouTube Data API upload.

## Examples
- Owner approves `ep_0001` (`sha256: 8f3a...`) -> uploader verifies hash match -> uploads as `private` or scheduled per owner instruction.

## Best Practices
- Default YouTube upload privacy to `private` as a second safety net; invalidate approval automatically if any file changes by 1 byte.

## Common Mistakes
- Auto-publishing after QA pass without explicit human sign-off, or editing thumbnail after approval without re-approving.

## Quality Benchmarks
- 0 unapproved uploads ever; 100% cryptographic hash verification on every publish call.

## Test Cases
- 1. Run `test_db_schema_and_exact_hash_approval_gate` proving unapproved and modified artifacts are blocked.

## Fallback Strategies
- If YouTube Data API daily upload quota (10,000 units/day; ~1,600/upload) is hit, hold approved package in Drive and retry next quota reset.
