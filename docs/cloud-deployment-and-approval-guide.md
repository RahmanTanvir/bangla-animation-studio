# Cloud Deployment, YouTube OAuth & Human Approval Runbook

## 1. Free-Tier Capacity & Zero-Spend Guarantee
- **GitHub Actions (Ubuntu 4-vCPU runner):** ~16–18 min/day for a 9–10 min 1080p@24fps episode = **~540 min/month** (well inside GitHub's 2,000 free min/month on private repos, and unlimited on public repos).
- **YouTube Data API v3:** Free quota is **10,000 units/day**. One upload (`videos.insert` = 1,600) + thumbnail (`thumbnails.set` = 50) = **1,650 units/day** (16.5% of daily free quota).
- **Gemini Free Tier + Google AI Pro:** Billing remains disabled (`STUDIO_ALLOW_PAID_BILLING=false`, `STUDIO_MAX_DAILY_SPEND_USD=0.00`).

## 2. One-Time YouTube OAuth Setup (5 Minutes)
1. In Google Cloud Console, create a project (no billing account needed) and enable **YouTube Data API v3** and **YouTube Analytics API**.
2. Create an **OAuth 2.0 Client ID** (Application type: **Desktop app**), download the JSON, and save it to `secrets/youtube_client_secret.json` (gitignored).
3. Run the one-time consent flow locally:
   ```bash
   PYTHONPATH=. .venv/bin/python pipelines/youtube_auth.py --init
   PYTHONPATH=. .venv/bin/python pipelines/youtube_auth.py --check
   ```
4. Copy the contents of `secrets/youtube_token.json` into your GitHub repository secret **`YOUTUBE_TOKEN_JSON`**.

## 3. GitHub Repository Secrets & Variables
| Type | Name | Purpose |
| :--- | :--- | :--- |
| Secret | `GEMINI_API_KEY` | Free-tier Gemini API key (paid billing disabled) |
| Secret | `YOUTUBE_TOKEN_JSON` | Full JSON from `secrets/youtube_token.json` |
| Variable | `ENABLE_DAILY_AUTONOMOUS_PRODUCTION` | Set to `true` only when ready to enable the 08:00 AM BDT daily cron |

## 4. Mandatory Exact-Hash Approval & Publishing Flow
No video is ever uploaded automatically. Every daily run halts in `AWAITING_APPROVAL` and outputs an approval package with the exact SHA-256 hash of the final MP4, thumbnail, and metadata.

**Inspect pending episodes:**
```bash
PYTHONPATH=. .venv/bin/python pipelines/approval_cli.py list-pending
PYTHONPATH=. .venv/bin/python pipelines/approval_cli.py inspect ep_0001_v3_purono_trunk_ep1
```

**Approve exact final video & dry-run / publish:**
```bash
PYTHONPATH=. .venv/bin/python pipelines/approval_cli.py approve ep_0001_v3_purono_trunk_ep1 --video-sha 7b1458ed099d26d0
PYTHONPATH=. .venv/bin/python pipelines/youtube_publisher.py ep_0001_v3_purono_trunk_ep1 --privacy private --dry-run
# Remove --dry-run when ready for real YouTube upload:
PYTHONPATH=. .venv/bin/python pipelines/youtube_publisher.py ep_0001_v3_purono_trunk_ep1 --privacy private
```

**Revoke approval immediately (re-locks gate):**
```bash
PYTHONPATH=. .venv/bin/python pipelines/approval_cli.py revoke ep_0001_v3_purono_trunk_ep1 --reason "Updating thumbnail"
```
