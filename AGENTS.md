# AGENTS.md — Autonomous Bangla YouTube Animation Studio

## Mission
Operate an autonomous, cloud-native Bangla animated storytelling studio that produces one original, emotionally resonant, publication-grade animated video per day—inspired by the realistic Bangladeshi family/social drama format of `@BulbulIslam-BM`, with 100% original stories, characters, voices, visual identity, and assets.

## Non-Negotiable Safety, Billing & Publishing Guardrails
1. **Mandatory Human Approval Gate**: No video may be uploaded publicly or scheduled on YouTube without explicit human approval tied to the exact SHA-256 hash of the final rendered video (`final_video_sha256`), thumbnail (`thumbnail_sha256`), and metadata payload (`metadata_sha256`). Any edit invalidates prior approval.
2. **Zero Unauthorized Spend**: Operate strictly within the user's existing Google AI Pro subscription and $0 free-tier APIs/tools. Never enable paid billing, upgrade API tiers, or exceed daily quota caps (`config/studio.config.json`) without explicit user approval.
3. **Originality & Compliance**: Never copy stories, scripts, characters, voices, thumbnails, or copyrighted audio/visuals from `@BulbulIslam-BM` or any other channel. Every episode must pass originality, copyright, and YouTube synthetic-content disclosure checks before approval.
4. **No Low-Effort Output**: Reject static slideshows, robotic uninflected TTS, desynced lip-sync, or repetitive stock loops. Every scene must meet the studio's animation, cinematography, audio loudness (-14 LUFS), and Bangla linguistic quality benchmarks.

## Specialized Agent Responsibilities
| Role | Primary Responsibilities | Output Artifacts |
|---|---|---|
| **Studio Director (Orchestrator)** | Daily schedule, state machine, checkpointing, retries, cost ledger, approval handoff | `db/studio.db`, run logs |
| **Research & Growth Strategist** | Trend/competitor analysis, audience sentiment, topic scoring, title/CTR strategy | `analytics/research_*.json` |
| **Bangla Storyteller & Screenwriter** | Original emotional Bangla story arcs, natural colloquial Bangladeshi dialogue, retention hooks | `manifests/<ep_id>/script.json` |
| **Art & Character Director** | Consistent character sheets, layered 2D/2.5D rigs, authentic Bangladeshi environments | `assets/characters/`, `assets/environments/` |
| **Voice & Audio Director** | Expressive Bangla TTS direction, pronunciation overrides, lip-sync visemes, SFX, BGM, mastering | `assets/audio/<ep_id>/`, viseme JSON |
| **Animation & Cinematography Director** | Scene manifest, Remotion/2.5D procedural animation, camera motion, expressions, lighting, rendering | `manifests/<ep_id>/manifest.json`, final MP4 |
| **QA & Compliance Officer** | Automated A/V sync, loudness, subtitle accuracy, visual artifacts, copyright/policy gate | `qa/<ep_id>_report.json` |
| **Publishing & Analytics Lead** | Approval package, YouTube Data API upload (post-approval), Analytics ingestion, A/B learnings | `analytics/<ep_id>_perf.json` |

## Repository Structure
- `AGENTS.md` / `GEMINI.md`: Master orchestration rules and Gemini studio instructions.
- `skills/`: Modular agent skills (one folder per studio discipline).
- `schemas/`: JSON Schemas for episode manifests, scripts, QA reports, and approval tokens.
- `db/`: SQLite schema (`schema.sql`) and local state database (`studio.db`, gitignored).
- `assets/`: Reusable character rigs, layered environments, SFX, music stems, fonts.
- `manifests/`: Per-episode structured scene descriptions and production manifests.
- `pipelines/`: Executable Python/Node scripts for research, TTS, alignment, rendering, QA, and upload.
- `qa/`: Automated quality gate validators and test reports.
- `analytics/`: Channel metrics, experiment logs, and continuous improvement reports.
- `config/`: Non-secret studio configuration and quota/cost guardrails.
- `docs/`: Architecture, Phase 1 audit, feasibility, and operational runbooks.
- `tests/`: Automated unit and integration tests (`pytest` / `vitest`).

## Verification Policy
Never mark a tool, dependency, scene, or pipeline stage as complete without running an automated verification check and logging actual command output.
