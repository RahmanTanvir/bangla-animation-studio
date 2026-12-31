#!/usr/bin/env python3
"""Generate the 25 specialized, domain-tailored studio SKILL.md modules."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"

SKILLS = [
    (
        "studio-management-orchestration",
        "Orchestrate the daily end-to-end Bangla animation pipeline, state machine, checkpoints, and human approval handoff.",
        "Run the episode state machine (`RESEARCH -> SCRIPTING -> ASSET_PREP -> VOICE_GEN -> ANIMATION -> RENDERING -> QA_PENDING -> AWAITING_APPROVAL -> APPROVED -> PUBLISHED`) tracked in `db/studio.db`. Never skip QA or human approval.",
        "Daily cron triggers `ep_0001_briksher_chaya`, checkpoints after voice and render, pauses at `AWAITING_APPROVAL`, and notifies owner with Drive preview link + SHA-256.",
        "Persist state after every stage; resume from last completed checkpoint on failure; log every provider call to `cost_ledger`.",
        "Re-running expensive renders from scratch on minor metadata edits; bypassing `pipelines/approval_gate.py`.",
        "100% deterministic resume from checkpoint; zero unapproved uploads; <45 min total cloud wall-clock per 5-min episode.",
        "1. Kill pipeline mid-render and verify clean resume. 2. Verify upload blocks when `status != APPROVED`.",
        "If daily run misses window due to upstream quota, pause cleanly, alert owner, and queue for next 5-hour quota refresh.",
    ),
    (
        "trend-competitor-intelligence",
        "Track trending Bangladeshi social/family themes, competitor packaging patterns, and audience demand without copying.",
        "Use `yt-dlp --flat-playlist --dump-json` (metadata only) and Google Trends (`geo=BD`) to log high-velocity themes, title hooks, and episode formats into `analytics/`.",
        "Identify rising monsoon/Eid family themes across Bangla drama channels (`@BulbulIslam-BM`, `Wahid Creation`, `Ghorer Alap`) while generating 100% original story premises.",
        "Analyze structural patterns (hook length, emotional tension, comment prompts) rather than copying plots or titles.",
        "Scraping copyrighted videos for reuse; chasing viral kids' cartoons instead of our adult/family realistic drama niche.",
        "Weekly brief with >=5 original validated story angles and <15% title/plot overlap with any competitor.",
        "1. Run metadata fetch on public channel feed. 2. Verify originality filter rejects near-duplicate titles.",
        "If YouTube Data API quota is exhausted, fall back to Google Trends RSS + cached competitor benchmarks.",
    ),
    (
        "audience-content-strategy",
        "Define series arcs, weekly 3-part compilation strategy, and Bangladeshi + diaspora audience targeting.",
        "Plan 3-episode serialized story arcs (4–6 min daily) that compile into a 15-min weekly `(পুরা গল্প)` upload. Map themes to Bangladeshi calendar events (Eid, Boishakh, Monsoon, Winter).",
        "Arc: 3-part drama about a retired village schoolmaster's handwritten ledger -> Mon/Tue/Wed daily parts -> Fri compiled full story.",
        "Balance nostalgia, family sacrifice, and moral dilemmas; end every episode with one authentic viewer question.",
        "Publishing disconnected random genres that confuse the YouTube recommendation algorithm.",
        ">=45% average percentage viewed on 5-min episodes; >=1.5% comment-to-view engagement rate.",
        "1. Audit 10-episode content calendar for theme diversity and arc continuity.",
        "If a serialized arc drops >25% retention by Part 2, pivot next cycle to standalone 5-min complete stories.",
    ),
    (
        "original-bangla-storytelling",
        "Craft emotionally resonant, 100% original Bangladeshi family and social-realism stories in authentic cultural settings.",
        "Follow `docs/bangla-storytelling-bible.md`: 15s cold hook, grounded domestic setup, subtext-rich escalation, earned emotional payoff, and resonant closing reflection.",
        "Hook: 'আব্বার পুরনো ট্রাংকটা খোলার পর বুঝলাম, উনি বিশ বছর ধরে আমাদের কাছে কী লুকিয়ে রেখেছিলেন।' (Original premise, zero competitor overlap).",
        "Anchor emotion in tangible Bangladeshi objects (tin veranda, clay teacup, worn panjabi, handwritten notebook, rain on tin roof).",
        "Generic melodrama, cliché villains, moralizing lectures, or translated English idioms.",
        "Zero plagiarism against episode ledger; clear emotional turn by 65% mark; natural Bangladeshi cultural specificity.",
        "1. Validate story outline JSON has hook <=15s and distinct act beats. 2. Run n-gram similarity check against archive.",
        "If a draft feels flat in QA review, run a second Gemini Pro rewrite pass focused solely on subtext and sensory detail.",
    ),
    (
        "screenplay-dialogue-writing",
        "Write natural colloquial Bangladeshi Bangla (bn-BD) dialogue structured for expressive TTS and crisp lip-sync.",
        "Convert story beats into `manifests/<ep_id>/script.json` with speaker IDs, `text_bn`, optional `pronunciation_override`, `emotion`, and `pause_after_ms`.",
        "Line: `{\"speaker_id\": \"amma\", \"text_bn\": \"বাবা, একটু বস না, চা-টা ঠান্ডা হয়ে গেল।\", \"emotion\": \"warm\", \"pause_after_ms\": 450}`.",
        "Keep lines 6–14 words; use `।` and `,` for breathing rhythm; match dialect to character age and rural/urban background.",
        "Long 40-word monologues without punctuation that cause flat TTS delivery and desynced subtitles.",
        "Average line duration 2.0–4.5s; 100% valid `episode_manifest.schema.json` dialogue objects.",
        "1. Validate script JSON against `schemas/episode_manifest.schema.json`. 2. Check max word count per line <=18.",
        "If TTS mispronounces a regional contraction, populate `pronunciation_override` while preserving clean subtitle text.",
    ),
    (
        "character-design-consistency",
        "Design and maintain reusable layered 2D/2.5D character rigs with consistent proportions, palettes, and expressions.",
        "Store each character under `assets/characters/<char_id>/` with canonical model sheet, hex palette, and layered SVG/PNG parts: torso, head, eyes (open/blink/sad/angry), brows, arms, and 9 Rhubarb mouth visemes (`A`–`H`, `X`).",
        "Character `char_rafiq_father`: warm olive skin tone, silver-streaked hair, cream cotton panjabi, 9 SVG mouth shapes aligned to facial anchor `(x: 120, y: 185)`.",
        "Lock color hex codes and stroke weights across all outfits; register every asset SHA-256 in `db/studio.db` (`assets` table).",
        "Generating a brand-new inconsistent AI face per scene, causing jarring identity drift.",
        "100% consistent facial anchor coordinates across all 9 visemes; zero transparent-edge halo artifacts.",
        "1. Render 9-viseme contact sheet in Remotion and verify alignment. 2. Verify asset registered in SQLite.",
        "When adding a new secondary character quickly, adapt a modular base rig template with distinct hair, wardrobe, and palette.",
    ),
    (
        "environment-background-design",
        "Create authentic painterly Bangladeshi environments split into foreground, midground, and sky layers for 2.5D parallax.",
        "Generate cohesive 16:9 painterly backgrounds via Nano Banana (within AI Pro quota) or layered SVG, then split/compose parallax planes (`bg_sky`, `bg_mid`, `fg_frame`) with matching time-of-day grading.",
        "Environment `env_village_veranda_monsoon`: tin-roof eaves, wet brick courtyard, banana leaves swaying in midground, slate-blue rain clouds.",
        "Maintain consistent illustration line-weight and painterly brushwork across scenes; design reusable day/dusk/night lighting variants.",
        "Using generic Western living rooms or clashing photorealistic stock photos behind 2D illustrated characters.",
        "Minimum 1920x1080 resolution; consistent art style score; reusable across >=3 episodes with lighting/prop swaps.",
        "1. Check image resolution >=1920x1080 via Pillow. 2. Verify day/night LUT overlay renders cleanly.",
        "If daily image generation quota is reached, reuse verified library environments with new camera crops, time-of-day lighting, and prop layers.",
    ),
    (
        "storyboarding-cinematography",
        "Translate scripts into shot lists with varied framing, purposeful camera motion, lighting moods, and transitions.",
        "Assign every scene in `manifest.json` a `shot_type` (`establishing`, `wide`, `medium`, `close_up`, `over_shoulder`), `movement` (`slow_zoom_in`, `pan_left`, `parallax_drift`), `time_of_day`, and `transition_out`.",
        "Emotional reveal uses `close_up` + `slow_zoom_in` (1.00 -> 1.08 scale over 4s) + warm tungsten vignette + `crossfade`.",
        "Never hold a static frame >7 seconds; use wide shots to establish geography and close-ups for emotional beats.",
        "Center-framing every character at identical scale for 5 minutes straight.",
        "At least 4 distinct shot types per episode; average shot duration 3.5–6.5 seconds.",
        "1. Run manifest linter verifying no consecutive identical static shots exceed 7 seconds.",
        "Apply rule-based camera choreography defaults (wide -> medium -> close-up -> reaction) if manual storyboard overrides are absent.",
    ),
    (
        "animation-2d-25d-3d",
        "Compose layered 2.5D animated scenes in Remotion (React/TypeScript) with optional hybrid Veo/Flow establishing clips.",
        "Build deterministic frame-accurate React compositions in `renderer/src/` driven by `manifest.json`: parallax depth layers, character rig components, rain/dust particle overlays, and camera transforms at 24fps.",
        "Remotion `<SceneRenderer>` animates `parallaxOffset = interpolate(frame, [0, duration], [0, -35])` while driving character head/mouth state from viseme JSON.",
        "Use `interpolate` and `spring` cleanly; keep heavy blur/SVG filters minimal for fast CPU Chromium rendering.",
        "Using CSS transitions or `setTimeout` instead of Remotion's deterministic `useCurrentFrame()`.",
        "Zero dropped frames; smooth 24fps motion; render speed >=0.3x realtime on 4-vCPU GitHub Actions.",
        "1. Render 5-second test scene to MP4 via `npx remotion render` and verify frame count via `ffprobe`.",
        "For complex camera flythroughs, pre-render static parallax plates or insert a single 5s Google Flow/Veo establishing clip.",
    ),
    (
        "procedural-character-movement",
        "Drive natural idle breathing, blinking, head nods, eye-darts, and expressive hand gestures procedurally from audio energy.",
        "Compute deterministic per-frame procedural motion in Remotion: sinusoidal chest breathing (0.28 Hz), pseudo-random blinks every 3–5s, subtle head bob synced to speech RMS envelope, and emotion-mapped eyebrow/posture presets.",
        "When `emotion === 'sad'`, lower head tilt by +4 deg, slow breathing cadence, and switch eye sprite to `eyes_soft_down`.",
        "Seed all pseudo-random timers from `scene_id + character_id` so renders are 100% deterministic.",
        "Robotic constant-speed bobbing or frantic blinking every 0.5 seconds.",
        "Visible natural idle life in every shot; zero jitter or limb detachment at anchor joints.",
        "1. Render 3-second close-up and verify blink, breathing, and head-tilt keyframes across frames.",
        "Fall back to gentle breathing + blink + emotion pose crossfades if audio RMS envelope file is missing.",
    ),
    (
        "bangla-voice-direction",
        "Generate expressive, natural Bangladeshi Bangla (`bn-BD`) character voiceovers with distinct voices and pacing.",
        "Primary: Gemini TTS (`gemini-3.8-flash-tts`, `bn-BD` GA Free Tier) with emotion/persona style prompts. Fallback: Edge TTS (`bn-BD-PradeepNeural`, `bn-BD-NabanitaNeural`) with per-character rate/pitch offsets.",
        "Narrator: warm reflective pace (`-5%` rate); Elderly mother: gentle softer pitch; Young protagonist: natural conversational cadence.",
        "Apply `config/bn_pronunciation_dict.json` before synthesis; generate line-by-line WAVs so pacing pauses are exact.",
        "Synthesizing an entire 5-minute script in one monolithic call, causing monotone drift and impossible per-line retakes.",
        "Natural `bn-BD` pronunciation; zero clipping; distinct recognizable voice profile per speaking character.",
        "1. Verify every dialogue line produces a non-empty WAV >0.4s. 2. Verify no paid-tier API call is triggered.",
        "If Gemini TTS Free Tier rate-limits, automatically fall back to Edge TTS on GitHub Actions or queue retry after backoff.",
    ),
    (
        "lip-sync-speech-alignment",
        "Extract frame-accurate mouth visemes from Bangla speech audio using Rhubarb Lip Sync phonetic recognition.",
        "Run `pipelines/audio_master.py:extract_visemes()` (`ffmpeg` -> 16kHz mono WAV -> `rhubarb -r phonetic -f json`) to map every spoken syllable to 9 standard Preston Blair visemes (`A`–`H`, `X`).",
        "Input: `line_01.wav` (2.79s) -> Output: `line_01.visemes.json` with 17 timed `mouthCues` (`0.00–0.15: B`, `0.15–0.28: A`, ...).",
        "Always use `-r phonetic` (not default English PocketSphinx) for Bangla; clamp viseme transitions to 24fps frame boundaries.",
        "Using Rhubarb's default English recognizer on Bangla audio, which degrades mouth accuracy.",
        "Lip-sync offset <=45ms; mouth returns cleanly to closed `X` during silences >120ms.",
        "1. Run `extract_visemes()` on Bangla test clip and assert `len(mouthCues) >= 6` and end state is `X`.",
        "If Rhubarb fails on a noisy clip, fall back to RMS amplitude-driven 4-shape mouth opening (`X/A/C/D`).",
    ),
    (
        "transcription-subtitle-generation",
        "Generate clean, accurately timed Bangla Unicode subtitles (SRT/VTT) and optional burned-in readability captions.",
        "Derive exact line timings from assembled dialogue audio (plus `faster-whisper` verification for word-level alignment) and emit UTF-8 Bangla `.srt` rendered with `Noto Sans Bengali`.",
        "SRT cue: `00:00:01,200 --> 00:00:04,050` / `আম্মা, চায়ের কাপটা টেবিলেই রাখলাম।` (max 2 lines, <=42 chars/line).",
        "Preserve clean literary Bangla spelling from `text_bn` (not phonetic TTS overrides); add subtle dark pill backdrop for mobile legibility.",
        "Auto-transcribing raw Whisper output directly without reconciling against the ground-truth Bangla script, introducing conjunct typos.",
        "100% Bangla Unicode accuracy against script; subtitle sync within +/-100ms; readable on 6-inch mobile screens.",
        "1. Verify SRT timestamps are strictly monotonic and non-overlapping. 2. Render frame and verify Bangla conjuncts render cleanly.",
        "If `faster-whisper` word alignment is unavailable, use exact line-level audio durations from `ffprobe` for SRT cues.",
    ),
    (
        "sound-design-audio-mastering",
        "Layer ambient environments, subtle foley SFX, ducked emotional BGM, and master final mix to -14 LUFS.",
        "Combine dialogue stem, scene-timed CC0 SFX (rain, teacup clink, crickets, footsteps), and gentle royalty-free BGM ducked -18 dB under speech, then master with `pipelines/audio_master.py:master_audio_lufs()`.",
        "FFmpeg filtergraph ducks BGM whenever voice stem is active, followed by `loudnorm=I=-14:TP=-1.0:LRA=11` at 48kHz stereo.",
        "Keep dialogue 12–18 dB louder than ambience/BGM; verify every SFX/BGM asset has documented CC0/royalty-free license in `assets` table.",
        "Overpowering BGM that drowns out emotional Bangla dialogue or abrupt un-faded music cuts.",
        "Integrated loudness `-14.0 +/- 1.5 LUFS`; True Peak `<= -1.0 dBTP`; zero audio clicks or clipping.",
        "1. Run `master_audio_lufs()` and assert `pipelines/qa_validator.py:evaluate_audio_and_visemes()` passes.",
        "If ducking filter fails on short clips, apply static -20 dB BGM bed with 1.5s fade-in/fade-out before `loudnorm`.",
    ),
    (
        "video-editing-composition",
        "Assemble multi-scene episodes with rhythm, reaction beats, title cards, end-screen space, and clean pacing.",
        "Sequence scenes in Remotion with intentional 300–600ms emotional breathing pauses between lines, subtle ambient crossfades, and a clean 15-second end-screen layout reserving space for YouTube cards.",
        "Scene 1 (Veranda hook, 12s) -> 0.5s warm crossfade -> Scene 2 (Kitchen conversation, 45s) -> ... -> End card (15s).",
        "Cut on emotional beats rather than strictly on sentence endings; vary scene length to prevent monotonous rhythm.",
        "Dead 3-second silences or abrupt mid-breath cuts between scenes.",
        "Total episode runtime within +/-15% of target; zero black-frame glitches between scenes.",
        "1. Probe assembled MP4 streams to confirm continuous audio/video timestamps with zero gaps.",
        "If Remotion multi-scene composition exceeds RAM on a long compilation, render per-scene MP4 chunks and concatenate via FFmpeg.",
    ),
    (
        "rendering-encoding",
        "Render and encode YouTube-ready 1080p MP4 masters reliably on CPU cloud runners within memory and time budgets.",
        "Render via `npx remotion render` (`--concurrency=2`, `--codec=h264`, `--crf=20`, `--pixel-format=yuv420p`, 24fps) and remux with `+faststart` for instant streaming.",
        "Command: `npx remotion render src/index.ts EpisodeComp out/final.mp4 --concurrency=2 --crf=20 --pixel-format=yuv420p`.",
        "Render per-scene chunks for episodes >5 minutes so GitHub Actions checkpoints survive transient runner hiccups.",
        "Using `--concurrency=8` on a 2–4 vCPU runner, causing Chromium OOM crashes.",
        "1920x1080, 24fps, H.264 High Profile, AAC 192kbps 48kHz, `moov` atom at front (`faststart`).",
        "1. Inspect rendered MP4 with `ffprobe` to verify codec, resolution, fps, pixel format, and duration.",
        "If Chromium headless render stalls, retry with `--gl=angle --angle-renderer=swiftshader` and `--concurrency=1`.",
    ),
    (
        "thumbnail-design",
        "Design high-CTR, emotionally compelling 1280x720 thumbnails with expressive characters and crisp Bangla typography.",
        "Compose 1280x720 PNG/JPG (<2 MB) combining a high-contrast emotional close-up, warm/cool lighting split, and 2–4 bold Bangla words (`Noto Sans Bengali Bold` with dark stroke + drop shadow) avoiding bottom-right timestamp zone.",
        "Split frame: elderly mother holding an old lantern on left (warm amber), empty doorway on right (cool blue), bold 3-word Bangla hook top-left.",
        "Test legibility at 320px mobile width; never clutter with >5 words or tiny text.",
        "Copying competitor thumbnails, using illegible thin Bangla fonts, or placing text behind YouTube's duration badge.",
        "1280x720, <2 MB, clear focal face, legible Bangla text at 25% zoom; SHA-256 recorded for approval gate.",
        "1. Verify dimensions (1280x720) and file size (<2 MB) via Pillow. 2. Downscale to 320x180 preview for legibility check.",
        "Generate 2 thumbnail variants via Pillow composition over scene stills if Nano Banana daily quota is paused.",
    ),
    (
        "youtube-seo-metadata",
        "Craft high-CTR Bangla titles, natural descriptions, chapters, tags, and localization metadata.",
        "Generate `metadata.json` with <=70-char Bangla title (hook + `|` + story title), 2-paragraph emotional synopsis, timestamps/chapters, community comment question, and relevant Bangla storytelling tags.",
        "Title: `আব্বার পুরনো ট্রাংকে যে চিঠিটা ছিল | শেষ বিকেলের ডাক (পুরা গল্প)`.",
        "Match title promise honestly to the first 15 seconds of the video; avoid clickbait that tanks 30-second retention.",
        "Keyword-stuffing descriptions or misleading titles that trigger viewer drop-off and YouTube spam filters.",
        "Title <=75 chars; description includes chapters + comment CTA; `metadata_sha256` hashed for approval gate.",
        "1. Validate metadata JSON schema, character limits, and non-empty Bangla title/description.",
        "Generate 2 title candidates for owner selection during the approval review step.",
    ),
    (
        "copyright-policy-compliance",
        "Enforce 100% original IP, verified asset licensing, and YouTube 2025–2026 inauthentic/synthetic-content compliance.",
        "Verify every asset in `db/studio.db` (`assets.license` in `ORIGINAL`, `CC0`, `ROYALTY_FREE_VERIFIED`), check story originality against archive, and set YouTube `containsSyntheticMedia` flag appropriately.",
        "Pre-approval compliance report confirms: original script, original character rigs, CC0 rain/piano stems, and accurate AI disclosure.",
        "Maintain an auditable license ledger for every BGM and SFX file; ensure visual/narrative variety to satisfy YouTube's July 2025 inauthentic-content policy.",
        "Downloading unverified 'copyright-free' YouTube audio or reusing identical background loops across episodes.",
        "100% assets licensed & hashed; zero copyright claims; policy checklist signed off in `qa_runs`.",
        "1. Assert every asset referenced in `manifest.json` exists in `assets` table with approved license.",
        "If any audio stem lacks verifiable license provenance, immediately swap with a verified CC0 asset or procedural FFmpeg ambience.",
    ),
    (
        "automated-quality-assurance",
        "Execute automated technical, linguistic, visual, and policy QA gates before any video reaches human approval.",
        "Run `pipelines/qa_validator.py`: verify manifest schema, `ffprobe` streams, loudness (`-14 +/- 1.5 LUFS`), true peak (`<= -1.0 dBTP`), viseme coverage, subtitle sync, black-frame detection (`blackdetect`), and log to `qa_runs`.",
        "QA detects `-19.2 LUFS` on `ep_0001` -> marks `QA_FAILED` -> triggers `audio_master.py` re-master -> re-runs QA -> `PASSED`.",
        "Auto-remediate deterministic failures (loudness, missing faststart) once before escalating to human review.",
        "Shipping a video with silent audio channels, desynced subtitles, or broken Bangla glyphs.",
        "Zero QA-failed videos reaching `AWAITING_APPROVAL`; every QA run logged with exact `video_sha256`.",
        "1. Inject a clipped audio fixture and verify QA blocks it. 2. Verify valid mastered fixture passes.",
        "If automated visual inspection detects rendering artifacts, render diagnostic contact sheet frames and pause for inspection.",
    ),
    (
        "approval-publishing",
        "Enforce mandatory human approval locked to exact SHA-256 hashes before uploading to YouTube.",
        "Compute SHA-256 of `final.mp4`, `thumbnail.png`, and `metadata.json`; send preview package to owner; run `pipelines/approval_gate.py:verify_publish_approval()` immediately before YouTube Data API upload.",
        "Owner approves `ep_0001` (`sha256: 8f3a...`) -> uploader verifies hash match -> uploads as `private` or scheduled per owner instruction.",
        "Default YouTube upload privacy to `private` as a second safety net; invalidate approval automatically if any file changes by 1 byte.",
        "Auto-publishing after QA pass without explicit human sign-off, or editing thumbnail after approval without re-approving.",
        "0 unapproved uploads ever; 100% cryptographic hash verification on every publish call.",
        "1. Run `test_db_schema_and_exact_hash_approval_gate` proving unapproved and modified artifacts are blocked.",
        "If YouTube Data API daily upload quota (10,000 units/day; ~1,600/upload) is hit, hold approved package in Drive and retry next quota reset.",
    ),
    (
        "channel-analytics",
        "Ingest YouTube Analytics & Data API metrics at 24h, 72h, 7d, and 28d intervals into `db/studio.db`.",
        "Pull views, impressions, CTR, average view duration, retention curve drop-offs, likes, comments, and subscriber delta into `channel_analytics` table and sync summary row to Google Sheets.",
        "72h snapshot for `ep_0001`: 4.2% CTR, 54% AVD, sharp drop at 0:22 -> flagged for hook pacing review.",
        "Track 30-second retention and CTR separately (thumbnail/title drives CTR; cold hook & voice pacing drive retention).",
        "Judging episode quality solely by raw 24-hour views without normalizing for impressions and CTR.",
        "100% of published episodes logged at 24h/7d/28d; actionable drop-off timestamp recorded.",
        "1. Insert mock analytics snapshot into SQLite and verify retention/CTR aggregation query.",
        "If YouTube Analytics API has 48h lag, use YouTube Data API public stats for 24h early checks and backfill Analytics at 72h.",
    ),
    (
        "continuous-improvement",
        "Run disciplined A/B creative experiments and iteratively refine studio skills based on real audience data.",
        "Log structured hypotheses in `experiments` table (testing one variable at a time: hook style, thumbnail contrast, voice pacing, episode length), evaluate after 7 days, and update relevant `SKILL.md` rules.",
        "Experiment #1: Cold dialogue hook vs. narrator hook -> +11% 30s retention -> update `original-bangla-storytelling/SKILL.md`.",
        "Change only one major variable per experiment; require >=3 episodes per cohort before permanently rewriting studio rules.",
        "Overreacting to a single underperforming video by changing art style, voice, and length simultaneously.",
        "At least 1 documented experiment every 2 weeks; measurable upward trend in 30s retention and CTR.",
        "1. Record a sample experiment in `db/studio.db` and verify queryable outcome history.",
        "Before sufficient channel data exists (<10 episodes), benchmark against qualitative pilot reviews and niche averages.",
    ),
    (
        "cloud-automation-recovery",
        "Run daily unattended production on GitHub Actions + Google Drive with checkpointing, retries, and failure alerts.",
        "Schedule daily `.github/workflows/daily-studio.yml` (4 vCPU, 16 GB RAM Ubuntu runner), sync state/assets with Google Drive, retry transient network errors with exponential backoff, and notify owner on failure.",
        "Cron runs 02:00 UTC (08:00 AM BST): restores `studio.db` from Drive, produces episode, uploads preview to Drive, emails approval link.",
        "Keep workflow idempotent; cache `.venv`, `node_modules`, and Rhubarb binary across runs to save GitHub Actions minutes.",
        "Running long monolithic jobs without artifact upload on failure, losing 20 minutes of render work.",
        "<=25 min GitHub Actions runtime per daily episode (~750 min/mo, well under 2,000 min/mo free private cap).",
        "1. Validate workflow YAML syntax and dry-run checkpoint/restore logic locally.",
        "If GitHub Actions free minutes exceed 80% monthly budget, switch non-rendering stages to lighter runs or pause non-essential jobs and notify owner.",
    ),
    (
        "resource-cost-optimization",
        "Enforce strict $0 incremental spend, track all free-tier quotas, and optimize asset reuse without visual repetition.",
        "Log every API call, image generation, Flow credit, and CI minute to `cost_ledger`; check remaining quotas before starting a run; maximize layered rig + lighting-variant reuse.",
        "Pre-flight check: `daily_images_used=8/40`, `monthly_flow_credits=120/800`, `incremental_spend=$0.00` -> GREEN.",
        "Hard-block any paid API fallback (`STUDIO_ALLOW_PAID_BILLING=false`); prioritize deterministic CPU Remotion over expensive video generation.",
        "Silently falling back to paid Gemini TTS (especially after Jan 1, 2027 rate increase) or exhausting Flow credits on routine dialogue shots.",
        "$0.00/day unauthorized spend; >=70% asset reuse across episodes with fresh camera/lighting/prop combinations.",
        "1. Verify `config/secrets_loader.py` rejects `max_daily_spend_usd > 0` when paid billing is disabled.",
        "If any daily free quota hits 90%, automatically shift to cached assets + Edge TTS fallback and log a quota alert.",
    ),
]


def build_skills() -> int:
    for slug, desc, instr, example, best, mistakes, bench, tests, fallback in SKILLS:
        skill_dir = SKILLS_DIR / slug
        skill_dir.mkdir(parents=True, exist_ok=True)
        content = f"""---
name: {slug}
description: {desc}
---

# {slug.replace('-', ' ').title()}

## Instructions
{instr}

## Examples
- {example}

## Best Practices
- {best}

## Common Mistakes
- {mistakes}

## Quality Benchmarks
- {bench}

## Test Cases
- {tests}

## Fallback Strategies
- {fallback}
"""
        (skill_dir / "SKILL.md").write_text(content, encoding="utf-8")
    return len(SKILLS)


if __name__ == "__main__":
    count = build_skills()
    print(f"Generated {count} specialized studio skills under skills/")
