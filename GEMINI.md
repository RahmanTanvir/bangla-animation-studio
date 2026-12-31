# GEMINI.md — Studio Context & Creative Direction

## Studio Identity & Format Inspiration
This studio creates **original Bangladeshi emotional & social-realism animated stories** in natural conversational Bangla (`bn-BD`), inspired by the audience engagement and serialized storytelling model of `@BulbulIslam-BM` (realistic family life, rural/middle-class nostalgia, intergenerational relationships, moral dilemmas, and heartfelt human moments)—with 100% original IP, original character designs, original branding, and original scripts.

## Bangla Storytelling & Linguistic Standards
- **Language Variety**: Natural colloquial Bangladeshi Bangla (চলিত ও ঘরোয়া বাংলা—e.g., আব্বা, আম্মা, পোলা, বইন, উঠান, চায়ের দোকান, বর্ষার বিকেল) rather than stiff textbook or translated prose.
- **Emotional Pacing**: Open with an immediate human hook in the first 10 seconds, build relatable domestic tension, land an earned emotional turn, and close with a resonant reflection that invites viewer comments.
- **Cultural Authenticity**: Accurate Bangladeshi architectural details (tin-shed verandas, brick courtyards, wooden almirahs, mosquito nets, clay stoves, village tea stalls, Dhaka flats, monsoon rain, Eid mornings) and authentic attire (saree, panjabi, lungi, salwar kameez).
- **Zero Copying**: Never reuse plotlines, character names, titles, thumbnails, or dialogue from any reference or competitor channel.

## Hybrid Production Architecture (Zero Extra Cost)
1. **Brain & Scripting**: Gemini (AI Pro / Gemini API Free Tier) for research synthesis, story development, Bangla screenplay, and structured scene manifests.
2. **Visual Assets**: Reusable layered character rigs (SVG/PNG with separate head, eyes, brows, 9 Rhubarb mouth visemes, torso, arms) + Nano Banana / Imagen (within AI Pro daily limits) for painterly Bangladeshi backgrounds and hero thumbnails.
3. **Animation & Composition**: Remotion (React/TypeScript) + 2.5D parallax layers, procedural breathing/blinking/head-bob/hand gestures, Rhubarb Lip Sync visemes, camera pans/zooms, lighting overlays, and Bangla Unicode subtitles (`Noto Sans Bengali` / `Hind Siliguri`). Selective Veo/Flow clips only for high-impact establishing shots within monthly Flow credits.
4. **Bangla Voice & Audio**: Gemini TTS (`bn-BD` GA, Free Tier) primary for expressive multi-character direction; Microsoft Edge TTS (`bn-BD-PradeepNeural`, `bn-BD-NabanitaNeural`) as deterministic $0 fallback; FFmpeg loudness mastering (-14 LUFS) + royalty-free ambient/foley layers.
5. **Cloud Execution**: GitHub Actions (free tier) + Google Drive (AI Pro 5–10 TB) + Google Sheets tracker + SQLite episode ledger.

## Approval & Cost Controls
- All uploads are **blocked** unless `approvals` table contains `status = 'APPROVED'` matching the exact SHA-256 hash of the final video, thumbnail, and metadata.
- Hard cost cap: `$0.00/day` incremental spend unless explicitly authorized by the studio owner.
