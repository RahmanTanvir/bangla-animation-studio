# Approval Required: `ep_0001_v3_purono_trunk_ep1`

- **Title (Bangla):** আব্বার ৩০০ টাকা বাকি... অথচ পুরনো ট্রাংকে ১২ লাখের দলিল! | পর্ব ১ | বাংলা গল্প
- **Duration:** 9m 52s (592.7s)
- **Current Status:** `AWAITING_APPROVAL`
- **Publish Gate Blocked:** `True` (No approval record found)
- **Incremental Cost:** `$0.00`

## Cryptographic Hashes (Exact-Version Lock)
- **Video SHA-256:** `7b1458ed099d26d00be515596fa70ad146596868cfacfc78db1f9037276b3018`
- **Thumbnail SHA-256:** `92280ebdb52a24daafc595ddcb599e672de6e1ec741de0c88736d1c63a5b9d74`
- **Metadata SHA-256:** `8b20d1c9c25ac55bfb9c83c4321f9ea471cc7ea6bf5b55fb00ca6c3a17396883`

## How to Approve & Publish
1. Download and watch the preview video artifact (`ep_0001_v3_purono_trunk_ep1.mp4`) and inspect `ep_0001_v3_purono_trunk_ep1_thumbnail.png`.
2. **Local CLI approval:**
   ```bash
   PYTHONPATH=. .venv/bin/python pipelines/approval_cli.py approve ep_0001_v3_purono_trunk_ep1 --video-sha 7b1458ed099d26d0
   PYTHONPATH=. .venv/bin/python pipelines/youtube_publisher.py ep_0001_v3_purono_trunk_ep1 --privacy private
   ```
3. **GitHub Actions cloud publish:**
   Run workflow **Publish Approved Episode** with:
   - `episode_id`: `ep_0001_v3_purono_trunk_ep1`
   - `video_sha256`: `7b1458ed099d26d0`
   - `privacy_status`: `private` (or `public`)
