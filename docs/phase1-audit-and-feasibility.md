# Phase 1: Environment Audit, Reference Channel Research, Tool Discovery & Feasibility Assessment

**Date:** 2026-12-31

## 1. Cloud Sandbox Environment Audit (Verified)
- **OS / Hardware:** Debian GNU/Linux 12 (bookworm), `x86_64`, 2 vCPU, 7.8 GiB RAM (6.8 GiB available), 20 GiB workspace disk (18 GiB free), **No GPU (CPU-only)**.
- **Verified Installed Runtimes & Tools:**
  - `git` 2.39.5
  - `node` v18.20.4, `npm` / `npx` 9.2.0
  - `python3` 3.11.2 (system) + `python3.15` 3.15.3 (via `uv` 0.14.0)
  - `ffmpeg` 5.1.9 + `ffprobe`
  - `whisper` (`openai-whisper` 20250625 + `torch` 2.16.0+cpu)
  - `chromium` & `google-chrome` (ready for headless Remotion rendering)
  - Existing user skill: `remotion-best-practices` (v4.0.553)
- **Missing (Planned for Phase 4):** `Node 20/22 LTS` (recommended for Remotion 4.x), `edge-tts`, `faster-whisper`, `rhubarb-lip-sync` (Linux binary), `yt-dlp`, `pillow`, `pydub`, `pytest`.

## 2. Reference Channel & Niche Intelligence (`@BulbulIslam-BM`)
- **Profile:** ~139K subscribers, 107 videos; tagline *"বুলবুল ইসলাম — জীবনের গল্প, পরিবারের গল্প, আপন মানুষের গল্প"*.
- **Genre & Audience:** Adult/family-oriented **Bangladeshi emotional & social-realism animated drama**, not children's fairy tales.
- **High-Performing Themes:** Mother's sacrifice (478K views), rural childhood nostalgia (1.8M–2.1M views), marriage/in-laws tension (660K–1.5M views), land/inheritance conflict (575K–772K views), migrant father (`প্রবাসী আব্বার ফোন`, 1.1M views).
- **Packaging & Structure:** Colloquial Bangladeshi Bangla (`আব্বা`, `আম্মা`, `কইলাম`, `দেইখা`), first-person confessional or punchy dialogue hook + `|` + story title + `(পুরা গল্প)` or 3-episode bundles `(পর্ব ১-৩)`, ending with a personal memory comment prompt.
- **Direct Competitors Identified:** `ঘরের আলাপ | Ghorer Alap`, `টুন বাংলা | Toon Bangla`, `Wahid Creation` (979K–2.1M views), `পুরান চিঠি`, `উঠানের গল্প`, `Stories by Robi`.
- **IP Rule:** Zero copying of plots, characters, titles, voices, or thumbnails.

## 3. Google AI Pro & Zero-Spend Tool Stack Evaluation
- **Google AI Pro ($19.99/mo, existing):** 1M context window, Gemini 3.1/3.5 Pro, Deep Research (up to 20/day), up to 1,000 daily image generations (Nano Banana / Pro), 1,000 Flow Credits/mo (Google Flow / Veo), $10/mo Google Cloud credits, 5–10 TB Google Drive storage.
- **Bangla TTS:**
  - *Primary:* **Gemini TTS** (`gemini-3.8-flash-tts` / `gemini-3.8-flash-lite-tts`, `bn-BD` GA, Free Tier = $0). Note: Paid tier doubles Jan 1, 2027, so paid billing must remain disabled.
  - *Fallback:* **Microsoft Edge TTS** (`bn-BD-PradeepNeural`, `bn-BD-NabanitaNeural`) — $0, deterministic, ~123–125 WPM.
- **Animation & Lip-Sync (Hybrid 2.5D Architecture):**
  - **Remotion (React/TypeScript)** + layered character SVG/PNG rigs (separate head, eyes, brows, 9 mouth visemes, torso, limbs) + procedural breathing/blinking/camera moves + **Rhubarb Lip Sync** (`phonetic` recognizer for Bangla) + **Nano Banana** painterly Bangladeshi backgrounds.
  - **Why not full-video Veo/Blender?** Full Veo drains 1,000 Flow credits in a few days; Blender 3D on CPU is too slow for daily 5–8 min episodes. Hybrid 2.5D Remotion renders deterministically on CPU, guarantees 100% character consistency, and avoids YouTube's "inauthentic/mass-produced" slideshow trap.
- **YouTube Compliance (2025–2026 Policy):**
  - YouTube's July 2025 "inauthentic content" policy (and May 2026 automatic AI labeling) allows monetizing AI-assisted animation **only** when stories, pacing, visuals, and authorial voice are original and varied—not templated slideshows.
  - Non-photorealistic stylized animation generally does not trigger front-of-player realistic-AI labels, though AI-generated audio/visuals can still be disclosed cleanly in YouTube Studio without hurting monetization.

## 4. Daily Cloud Production Feasibility Verdict
**FEASIBLE at $0/day incremental cost**, with three architectural constraints:
1. **Unattended Cloud Runner:** This sandbox is session-scoped. Unattended daily runs require **GitHub Actions** (free tier: 2,000 min/mo private, unlimited public; 4 vCPU / 16 GB RAM) + **Google Drive** (AI Pro 5–10 TB) for asset/render persistence.
2. **Episode Length vs. CPU Render Budget:** Target **4–6 minute episodes (1080p @ 24fps)** for daily cadence so Remotion CPU rendering completes in ~10–20 minutes on GitHub Actions; bundle 3 daily parts into weekly 15-minute `(পুরা গল্প)` compilations for high watch-time monetization.
3. **Human Approval Bottleneck:** Pipeline pauses at `AWAITING_APPROVAL`, uploads preview to Google Drive / sends notification, and blocks YouTube upload until the owner approves the exact SHA-256 hash.
