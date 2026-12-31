---
name: cloud-automation-recovery
description: Run daily unattended production on GitHub Actions + Google Drive with checkpointing, retries, and failure alerts.
---

# Cloud Automation Recovery

## Instructions
Schedule daily `.github/workflows/daily-studio.yml` (4 vCPU, 16 GB RAM Ubuntu runner), sync state/assets with Google Drive, retry transient network errors with exponential backoff, and notify owner on failure.

## Examples
- Cron runs 02:00 UTC (08:00 AM BST): restores `studio.db` from Drive, produces episode, uploads preview to Drive, emails approval link.

## Best Practices
- Keep workflow idempotent; cache `.venv`, `node_modules`, and Rhubarb binary across runs to save GitHub Actions minutes.

## Common Mistakes
- Running long monolithic jobs without artifact upload on failure, losing 20 minutes of render work.

## Quality Benchmarks
- <=25 min GitHub Actions runtime per daily episode (~750 min/mo, well under 2,000 min/mo free private cap).

## Test Cases
- 1. Validate workflow YAML syntax and dry-run checkpoint/restore logic locally.

## Fallback Strategies
- If GitHub Actions free minutes exceed 80% monthly budget, switch non-rendering stages to lighter runs or pause non-essential jobs and notify owner.
