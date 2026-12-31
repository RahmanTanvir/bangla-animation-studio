#!/usr/bin/env python3
"""Autonomous Daily Bangla Episode Generator (Episode 2+ via Gemini Free Tier API).

End-to-end cloud production pipeline:
  1. Reads studio.db to determine the next episode number & serialized story continuity.
  2. Calls Gemini 2.5 Flash (free tier, GEMINI_API_KEY) to write an original 10-scene
     Bangla (bn-BD) emotional family drama script targeting 7-10 minutes with a strong
     cold hook, connected transitions, and an unexpected cliffhanger twist.
  3. Validates Story QA (lint_story_script) and On-Screen Cast rules automatically.
  4. Synthesizes expressive Bangla voiceovers per scene using Gemini TTS REST API
     locked to config/voice_cast.json (Rafi=Charon, Amma=Kore, Dokandar=Orus, Boro Chacha=Fenrir).
  5. Masters every scene via two-pass linear FFmpeg loudnorm + Rhubarb phonetic visemes
     + automated Audio QA checks.
  6. Renders all 10 scenes in 1080p@24fps via Remotion (with scene caching), stitches
     losslessly, builds the Bangla thumbnail, and locks SHA-256 hashes in studio.db.
  7. Optionally uploads strictly as PRIVATE to YouTube (`upload_private_review_draft`)
     and emits a GitHub Issue Markdown payload with the private link & SHA-256 hash.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import wave

import requests

from config.secrets_loader import load_settings
from pipelines.approval_gate import sha256_file
from pipelines.db_init import ensure_studio_db
from pipelines.audio_master import extract_visemes, probe_media
from pipelines.build_demo_v3 import build_subtitles_by_char_weight, mix_scene_audio, validate_cast_on_screen
from pipelines.qa_validator import evaluate_audio_and_visemes
from pipelines.story_qa import lint_story_script
from pipelines.thumbnail_maker import build_thumbnail
from pipelines.youtube_publisher import upload_private_review_draft

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "db" / "studio.db"
PUBLIC_DIR = ROOT / "renderer" / "public"
VOICE_CAST_PATH = ROOT / "config" / "voice_cast.json"
STATE_PATH = ROOT / "config" / "episode_state.json"

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
PREFERRED_SCRIPT_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-4-hydrogen",
    "gemini-3.6-flash",
    "gemini-3.1-flash-lite",
    "gemini-helium",
]
PREFERRED_TTS_MODELS = [
    "gemini-3.8-flash-tts",
    "gemini-3.8-flash-lite-tts",
    "gemini-3.1-flash-tts-preview",
]
_DISCOVERED_MODELS_CACHE: list[str] | None = None


def discover_available_models(api_key: str) -> list[str]:
    """Query Gemini API /v1beta/models dynamically so model deprecations never break daily runs."""
    global _DISCOVERED_MODELS_CACHE
    if _DISCOVERED_MODELS_CACHE is not None:
        return _DISCOVERED_MODELS_CACHE
    resp = requests.get(f"{GEMINI_API_BASE}?key={api_key}&pageSize=200", timeout=30)
    resp.raise_for_status()
    models = []
    for m in resp.json().get("models", []):
        methods = m.get("supportedGenerationMethods", [])
        if "generateContent" in methods:
            name = m.get("name", "").removeprefix("models/")
            if name:
                models.append(name)
    _DISCOVERED_MODELS_CACHE = models
    return models


def select_script_model(api_key: str) -> str:
    available = discover_available_models(api_key)
    for pref in PREFERRED_SCRIPT_MODELS:
        if pref in available:
            return pref
    for m in available:
        if "flash" in m and "tts" not in m and "image" not in m and "live" not in m and "omni" not in m:
            return m
    if available:
        return available[0]
    return PREFERRED_SCRIPT_MODELS[0]


def select_tts_model(api_key: str) -> str | None:
    available = discover_available_models(api_key)
    for pref in PREFERRED_TTS_MODELS:
        if pref in available:
            return pref
    for m in available:
        if "tts" in m:
            return m
    return None

ALLOWED_BACKGROUNDS = [
    "env_tea_stall.jpg",
    "env_village_path_rain.jpg",
    "env_veranda_dusk.jpg",
    "env_locked_door_night.jpg",
    "env_bedroom_trunk.jpg",
    "scene_reveal_still.jpg",
    "env_land_deed_closeup.jpg",
    "env_phone_ring_night.jpg",
]

ALLOWED_CAMERA_MOVES = [
    "slow_zoom_in",
    "pan_right",
    "close_up_zoom",
    "slow_zoom_out",
    "shot_reverse_shot",
]

ALLOWED_MOODS = ["monsoon_day", "dusk_warm", "lantern_night"]


def load_voice_cast() -> dict[str, str]:
    raw = json.loads(VOICE_CAST_PATH.read_text(encoding="utf-8"))
    return {char_id: info["gemini_voice"] for char_id, info in raw["cast"].items()}


def get_next_episode_context(db_path: Path) -> dict:
    ensure_studio_db(db_path)
    date_slug = datetime.now(timezone.utc).strftime("%Y%m%d")

    state = {}
    if STATE_PATH.exists():
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """
            SELECT episode_id, series_name, episode_number, title_bn, theme
            FROM episodes
            ORDER BY COALESCE(episode_number, 0) DESC, created_at DESC
            LIMIT 1
            """
        ).fetchone()

    db_num = int(row["episode_number"] or 0) if row else 0
    st_num = int(state.get("last_episode_number", 1))
    last_num = max(db_num, st_num, 1)
    next_num = last_num + 1

    return {
        "next_number": next_num,
        "episode_id": f"ep_{next_num:04d}_{date_slug}",
        "series_name": state.get("series_name") or (row["series_name"] if row else None) or "পুরনো ট্রাংকের গোপন দলিল",
        "previous_title_bn": state.get("last_title_bn") or (row["title_bn"] if row else "পর্ব ১"),
        "previous_cliffhanger": state.get("last_cliffhanger_bn") or "আগের পর্বের শেষের চমকে দেওয়া রহস্য থেকে সরাসরি গল্পটি শুরু হবে।",
    }


def build_script_prompt(ctx: dict) -> str:
    return f"""তুমি একজন অভিজ্ঞ বাংলাদেশি পারিবারিক ও সামাজিক রহস্য-নাট্যকার।
আগের পর্ব ছিল: "{ctx['previous_title_bn']}" (সিরিজ: "{ctx['series_name']}").
আগের পর্বের শেষ অবস্থা: {ctx['previous_cliffhanger']}

এখন সরাসরি **পর্ব {ctx['next_number']}** এর একটি সম্পূর্ণ, ১০০% মৌলিক, আবেগঘন ও টানটান বাংলা (bn-BD) অ্যানিমেশন এপিসোডের স্ক্রিপ্ট তৈরি করো।

কঠোর নিয়ম:
1. মোট **১০টি দৃশ্য** (`sc_01` থেকে `sc_10`) থাকবে যাতে পুরো এপিসোডের দৈর্ঘ্য ৭ থেকে ১০ মিনিট হয় (প্রতি দৃশ্যে ৪-৫টি সমৃদ্ধ সংলাপ/বর্ণনা, প্রতি সংলাপ ১৮-৩২ শব্দের স্বাভাবিক কথ্য বাংলাদেশি বাংলায়)।
2. প্রথম ২০ সেকেন্ডেই তীব্র **Cold Hook** থাকতে হবে যাতে দর্শক ভিডিও ছাড়তে না পারে।
3. প্রতিটা দৃশ্যের শেষ সংলাপে পরের দৃশ্যের জন্য স্পষ্ট **Transition Hook** থাকতে হবে।
4. শেষ দৃশ্যে (`sc_10`) একটি অপ্রত্যাশিত **Ending Twist** এবং পর্ব {ctx['next_number'] + 1} দেখার জন্য শক্তিশালী **Subscribe Cliffhanger** থাকতে হবে।
5. চরিত্র শুধু এই ৪ জনের মধ্যে সীমাবদ্ধ: `rafi`, `amma`, `dokandar`, `boro_chacha` (এবং বর্ণনার জন্য `narrator`)।
   - `rafi`, `amma`, `dokandar` যে দৃশ্যে কথা বলবে, সেই দৃশ্যের `characters` তালিকায় তাদের অবশ্যই থাকতে হবে!
   - `boro_chacha` শুধু ফোনে বা অফ-স্ক্রিনে কথা বলবে (`characters`-এ রাখার দরকার নেই)।
6. শুধু নিচের ব্যাকগ্রাউন্ডগুলো ব্যবহার করো: {json.dumps(ALLOWED_BACKGROUNDS)}
7. শুধু নিচের ক্যামেরা মুভগুলো ব্যবহার করো: {json.dumps(ALLOWED_CAMERA_MOVES)}
8. শুধু নিচের লাইটিং মুডগুলো ব্যবহার করো: {json.dumps(ALLOWED_MOODS)}

শুধুমাত্র বৈধ JSON আউটপুট দাও (কোনো Markdown code fence নয়) এই ঠিক কাঠামোতে:
{{
  "episode_title_bn": "পর্ব {ctx['next_number']}: ...",
  "youtube_title_bn": "... | পর্ব {ctx['next_number']} | বাংলা গল্প",
  "youtube_description_bn": "...",
  "tags": ["বাংলা গল্প", "Bangla Story", "Emotional Bangla Story", "পারিবারিক গল্প", "পর্ব {ctx['next_number']}"],
  "thumbnail": {{
    "top_line_bn": "৩-৪ শব্দের চমক",
    "bottom_line_bn": "৩-৪ শব্দের মূল রহস্য!",
    "badge_bn": "পর্ব {ctx['next_number']}"
  }},
  "ending_twist_bn": "...",
  "scenes": [
    {{
      "sceneId": "sc_01",
      "bg": "env_phone_ring_night.jpg",
      "cameraMove": "slow_zoom_in",
      "lightingMood": "lantern_night",
      "suspense": true,
      "emotional_pad": false,
      "phoneRing": false,
      "showTitleCard": true,
      "isOutro": false,
      "incomingCallLabelBn": null,
      "characters": [
        {{"characterId": "rafi", "side": "right", "enterFrom": "none", "defaultPose": "emotional", "scale": 1.0}}
      ],
      "beats": [
        {{"speakerId": "rafi", "speakerBn": "রাফি", "emotion": "emotional", "textBn": "..."}}
      ]
    }}
  ]
}}"""


def call_gemini_script_api(prompt: str, api_key: str) -> dict:
    model_id = select_script_model(api_key)
    print(f"[SCRIPT] Using active Gemini model: {model_id}")
    url = f"{GEMINI_API_BASE}/{model_id}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.85,
            "responseMimeType": "application/json",
        },
    }
    resp = requests.post(url, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    return json.loads(text)


def sanitize_and_validate_script(script: dict) -> dict:
    """Normalize LLM fields and run strict Story QA + On-Screen Cast QA."""
    scenes = script.get("scenes", [])
    if len(scenes) < 6:
        raise ValueError(f"Expected >= 6 scenes, got {len(scenes)}")

    valid_chars = {"rafi", "amma", "dokandar"}
    for idx, sc in enumerate(scenes):
        sc["sceneId"] = f"sc_{idx + 1:02d}"
        if sc.get("bg") not in ALLOWED_BACKGROUNDS:
            sc["bg"] = ALLOWED_BACKGROUNDS[idx % len(ALLOWED_BACKGROUNDS)]
        if sc.get("cameraMove") not in ALLOWED_CAMERA_MOVES:
            sc["cameraMove"] = "shot_reverse_shot" if len(sc.get("characters", [])) >= 2 else "slow_zoom_in"
        if sc.get("lightingMood") not in ALLOWED_MOODS:
            sc["lightingMood"] = "lantern_night"

        # Clean characters & auto-guarantee every speaking on-screen character is present
        chars = [c for c in sc.get("characters", []) if c.get("characterId") in valid_chars]
        present_ids = {c["characterId"] for c in chars}
        for beat in sc.get("beats", []):
            sp = beat.get("speakerId", "narrator")
            if sp in valid_chars and sp not in present_ids:
                side = "left" if not any(c.get("side") == "left" for c in chars) else "right"
                chars.append(
                    {
                        "characterId": sp,
                        "side": side,
                        "enterFrom": side,
                        "defaultPose": beat.get("emotion", "neutral") if beat.get("emotion") in {"neutral", "emotional"} else "neutral",
                        "scale": 1.0,
                    }
                )
                present_ids.add(sp)
        sc["characters"] = chars[:2]  # Max 2 characters framed cleanly on left/right

    validate_cast_on_screen(scenes)

    story_payload = {
        "cold_hook_bn": " ".join(b["textBn"] for b in scenes[0]["beats"][:2]),
        "scenes": [
            {
                "scene_id": sc["sceneId"],
                "dialogue": [{"text_bn": b["textBn"]} for b in sc["beats"]],
                "transition_hook_bn": sc["beats"][-1]["textBn"] if idx < len(scenes) - 1 else "",
            }
            for idx, sc in enumerate(scenes)
        ],
        "ending_twist_bn": script.get("ending_twist_bn") or scenes[-1]["beats"][0]["textBn"],
        "next_episode_tease_bn": scenes[-1]["beats"][-1]["textBn"],
    }
    sqa = lint_story_script(story_payload, min_duration_sec=360, require_cliffhanger=True)
    if not sqa.passed:
        raise ValueError(f"Story QA failed: {sqa.errors}")

    script["story_qa_checks"] = sqa.checks
    return script


def pcm16_to_wav(pcm_bytes: bytes, wav_path: Path, sample_rate: int = 24000, channels: int = 1) -> None:
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)  # 16-bit signed PCM
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)


def synthesize_scene_tts(scene: dict, voice_cast: dict[str, str], out_wav: Path, api_key: str) -> None:
    """Call Gemini TTS REST API with locked per-character voices and emotional direction."""
    speakers_in_scene: list[str] = []
    dialogue_lines: list[str] = []
    for beat in scene["beats"]:
        sp = beat["speakerId"]
        mapped = "rafi" if sp == "narrator" else sp
        if mapped not in speakers_in_scene:
            speakers_in_scene.append(mapped)
        mood_hint = "(আবেগঘন ও নাটকীয় স্বরে)" if beat.get("emotion") == "emotional" else "(স্বাভাবিক বাংলাদেশি কথ্য ভঙ্গিতে)"
        dialogue_lines.append(f"{mapped}: {mood_hint} {beat['textBn']}")

    prompt_text = (
        "Read the following Bangladeshi Bangla (bn-BD) dramatic story scene naturally with rich human emotion, "
        "authentic pauses, and clear pronunciation. Do not read speaker names or parenthetical cues aloud:\n\n"
        + "\n".join(dialogue_lines)
    )

    if len(speakers_in_scene) >= 2:
        # Gemini multiSpeakerVoiceConfig supports up to 2 distinct speakers per scene
        pair = speakers_in_scene[:2]
        speech_cfg = {
            "multiSpeakerVoiceConfig": {
                "speakerVoiceConfigs": [
                    {
                        "speaker": sp,
                        "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_cast.get(sp, "Charon")}},
                    }
                    for sp in pair
                ]
            }
        }
    else:
        sp = speakers_in_scene[0] if speakers_in_scene else "rafi"
        speech_cfg = {
            "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_cast.get(sp, "Charon")}}
        }

    tts_model = select_tts_model(api_key)
    if not tts_model:
        raise RuntimeError("No Gemini TTS model available on this API key")
    print(f"[TTS] Scene {scene['sceneId']} using active model: {tts_model}")
    url = f"{GEMINI_API_BASE}/{tts_model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": speech_cfg,
        },
    }

    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            resp = requests.post(url, json=payload, timeout=180)
            resp.raise_for_status()
            data = resp.json()
            part = data["candidates"][0]["content"]["parts"][0]["inlineData"]
            raw_bytes = base64.b64decode(part["data"])
            mime = part.get("mimeType", "")
            if "wav" in mime:
                out_wav.write_bytes(raw_bytes)
            else:
                pcm16_to_wav(raw_bytes, out_wav, sample_rate=24000, channels=1)
            return
        except Exception as exc:
            last_err = exc
            time.sleep(3 * attempt)
    # Fallback to free Microsoft Edge Neural Bangla TTS (bn-BD-PradeepNeural / bn-BD-NabanitaNeural)
    print(f"[TTS-FALLBACK] Gemini TTS failed ({last_err}); falling back to Edge Neural bn-BD TTS for {scene['sceneId']}")
    full_bn = " ".join(b["textBn"] for b in scene["beats"])
    lead_sp = speakers_in_scene[0] if speakers_in_scene else "rafi"
    edge_voice = "bn-BD-NabanitaNeural" if lead_sp == "amma" else "bn-BD-PradeepNeural"
    tmp_mp3 = out_wav.with_suffix(".mp3")
    subprocess.run(["edge-tts", "--voice", edge_voice, "--text", full_bn, "--write-media", str(tmp_mp3)], check=True)
    subprocess.run(["ffmpeg", "-y", "-i", str(tmp_mp3), "-ar", "24000", "-ac", "1", str(out_wav)], capture_output=True, check=True)
    tmp_mp3.unlink(missing_ok=True)


def emit_private_review_issue_markdown(
    episode_id: str,
    title_bn: str,
    duration_sec: float,
    video_sha: str,
    thumb_sha: str,
    upload_result: dict,
    out_md: Path,
) -> None:
    mm_ss = f"{int(duration_sec // 60)}m {int(duration_sec % 60):02d}s"
    private_url = upload_result.get("youtube_private_url", "Not uploaded (dry run)")
    studio_url = upload_result.get("studio_edit_url", "https://studio.youtube.com")

    md = f"""# [Approval Required] {episode_id}

- **Title (Bangla):** {title_bn}
- **Duration:** {mm_ss} ({duration_sec:.1f}s)
- **YouTube Privacy Status:** `PRIVATE` (invisible to viewers until you publish)
- **Private Video Link:** {private_url}
- **YouTube Studio Review Link:** {studio_url}
- **Incremental Cost:** `$0.00`

## Cryptographic Verification
- **Video SHA-256:** `{video_sha}`
- **Thumbnail SHA-256:** `{thumb_sha}`

## Next Step (1 Tap on Mobile)
1. Watch the private video at {private_url}.
2. If everything looks good, open YouTube Studio ({studio_url}) and switch Visibility from **Private → Public**, then close this issue.
"""
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(md, encoding="utf-8")


def run_daily_production(
    db_path: Path = DEFAULT_DB,
    upload_private: bool = True,
    dry_run: bool = False,
) -> dict:
    settings = load_settings()
    if settings.allow_paid_billing or settings.max_daily_spend_usd > 0.0:
        raise RuntimeError("BUDGET GUARDRAIL: Paid billing must remain disabled ($0.00).")

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable.")

    ctx = get_next_episode_context(db_path)
    ep_id = ctx["episode_id"]
    work_dir = ROOT / "qa" / f"run_{ep_id}"
    scene_cache = work_dir / "scenes"
    work_dir.mkdir(parents=True, exist_ok=True)
    scene_cache.mkdir(parents=True, exist_ok=True)

    # 1. Generate & QA-validate Bangla 10-scene script (up to 3 attempts)
    script = None
    last_err: Exception | None = None
    for _ in range(3):
        try:
            raw_script = call_gemini_script_api(build_script_prompt(ctx), api_key)
            script = sanitize_and_validate_script(raw_script)
            break
        except Exception as exc:
            last_err = exc
    if script is None:
        raise RuntimeError(f"Failed to generate QA-passing Bangla script: {last_err}") from last_err

    (work_dir / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    if dry_run:
        return {
            "mode": "DRY_RUN_SCRIPT_ONLY",
            "episode_id": ep_id,
            "title_bn": script["youtube_title_bn"],
            "scene_count": len(script["scenes"]),
            "story_qa_checks": script["story_qa_checks"],
        }

    # 2. Synthesize locked-voice TTS + Master audio + Rhubarb visemes
    voice_cast = load_voice_cast()
    fps = 24
    remotion_scenes = []
    qa_summary = []

    for sc in script["scenes"]:
        sid = sc["sceneId"]
        raw_wav = work_dir / f"{sid}_raw.wav"
        if not raw_wav.exists():
            synthesize_scene_tts(sc, voice_cast, raw_wav, api_key)

        speech_dur = float(probe_media(raw_wav)["format"]["duration"])
        total_dur = speech_dur + 0.55

        mastered_name = f"{ep_id}_{sid}_master.wav"
        mastered_path = PUBLIC_DIR / mastered_name
        stats = mix_scene_audio(
            raw_wav,
            mastered_path,
            total_dur,
            suspense=bool(sc.get("suspense", False)),
            emotional_pad=bool(sc.get("emotional_pad", False)),
            phone_ring=bool(sc.get("phoneRing", False)),
        )

        vis_data = extract_visemes(raw_wav, work_dir / f"{sid}_visemes.json")
        qa_res = evaluate_audio_and_visemes(stats, vis_data)
        if not qa_res.passed:
            raise RuntimeError(f"Audio QA failed on {sid}: {qa_res.errors}")

        shifted_cues = [
            {"start": round(c["start"] + 0.2, 3), "end": round(c["end"] + 0.2, 3), "value": c["value"]}
            for c in vis_data["mouthCues"]
        ]
        subtitles = build_subtitles_by_char_weight(sc["beats"], speech_dur, start_offset=0.2)
        remotion_scenes.append(
            {
                "sceneId": sid,
                "durationInFrames": math.ceil(total_dur * fps),
                "backgroundImage": sc["bg"],
                "audioFile": mastered_name,
                "cameraMove": sc["cameraMove"],
                "characters": sc["characters"],
                "lightingMood": sc["lightingMood"],
                "mouthCues": shifted_cues,
                "subtitles": subtitles,
                "isOutro": bool(sc.get("isOutro", False)),
                "incomingCallLabelBn": sc.get("incomingCallLabelBn"),
                "showTitleCard": bool(sc.get("showTitleCard", False)),
            }
        )
        qa_summary.append({"scene_id": sid, "duration_sec": round(total_dur, 2), "lufs": stats.get("output_i"), "true_peak": stats.get("output_tp")})

    # 3. Render each scene via Remotion SingleScene (checkpointed) & stitch lossless MP4
    concat_lines = []
    for sc in remotion_scenes:
        sid = sc["sceneId"]
        sc_mp4 = scene_cache / f"{sid}.mp4"
        if not sc_mp4.exists():
            prop_file = scene_cache / f"{sid}_props.json"
            prop_file.write_text(
                json.dumps({"episodeTitleBn": script["episode_title_bn"], "scene": sc}, ensure_ascii=False),
                encoding="utf-8",
            )
            subprocess.run(
                [
                    "npx", "remotion", "render", "src/index.ts", "SingleScene",
                    str(sc_mp4), f"--props={prop_file}", "--codec=h264", "--crf=22", "--concurrency=2", "--log=error",
                ],
                cwd=ROOT / "renderer",
                check=True,
            )
        concat_lines.append(f"file '{sc_mp4.resolve()}'")

    concat_list = scene_cache / "concat_list.txt"
    concat_list.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    final_mp4 = work_dir / f"{ep_id}.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(final_mp4)],
        capture_output=True,
        check=True,
    )

    # 4. Build Bangla thumbnail & metadata
    thumb_cfg = script.get("thumbnail", {})
    thumb_base = PUBLIC_DIR / remotion_scenes[0]["backgroundImage"]
    final_thumb = work_dir / f"{ep_id}_thumbnail.png"
    build_thumbnail(
        base_image=thumb_base,
        output_path=final_thumb,
        top_line_bn=thumb_cfg.get("top_line_bn", "নতুন রহস্য..."),
        bottom_line_bn=thumb_cfg.get("bottom_line_bn", "অজানা সত্য ফাঁস!"),
        badge_bn=thumb_cfg.get("badge_bn", f"পর্ব {ctx['next_number']}"),
    )

    final_dur = float(probe_media(final_mp4)["format"]["duration"])
    meta_path = ROOT / "qa" / f"{ep_id}_metadata.json"
    metadata = {
        "episode_id": ep_id,
        "title_bn": script["youtube_title_bn"],
        "description_bn": script["youtube_description_bn"],
        "tags": script.get("tags", ["বাংলা গল্প", "Bangla Story"]),
        "made_for_kids": False,
        "voice_cast_locked": voice_cast,
    }
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    v_sha = sha256_file(final_mp4)
    t_sha = sha256_file(final_thumb)
    m_sha = sha256_file(meta_path)

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO episodes
            (episode_id, series_name, episode_number, title_bn, theme, status,
             target_duration_sec, actual_duration_sec, final_video_path, final_video_sha256,
             thumbnail_path, thumbnail_sha256, metadata_sha256)
            VALUES (?, ?, ?, ?, 'Bangladeshi serialized family mystery drama', 'AWAITING_APPROVAL',
                    480, ?, ?, ?, ?, ?, ?)
            """,
            (ep_id, ctx["series_name"], ctx["next_number"], metadata["title_bn"], final_dur, str(final_mp4), v_sha, str(final_thumb), t_sha, m_sha),
        )
        conn.commit()

    # 5. Upload strictly as PRIVATE to YouTube for owner review
    upload_res = (
        upload_private_review_draft(db_path, ep_id, metadata_path=meta_path, dry_run=False)
        if upload_private
        else {"mode": "SKIPPED_UPLOAD"}
    )

    # 6. Emit GitHub Issue Markdown payload for Gemini App morning notification
    issue_md = ROOT / "qa" / "latest_approval_issue.md"
    emit_private_review_issue_markdown(ep_id, metadata["title_bn"], final_dur, v_sha, t_sha, upload_res, issue_md)
    (ROOT / "qa" / "latest_episode_id.txt").write_text(ep_id, encoding="utf-8")
    STATE_PATH.write_text(
        json.dumps(
            {
                "series_name": ctx["series_name"],
                "last_episode_number": ctx["next_number"],
                "last_episode_id": ep_id,
                "last_title_bn": metadata["title_bn"],
                "last_cliffhanger_bn": script.get("ending_twist_bn", ""),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return {
        "episode_id": ep_id,
        "title_bn": metadata["title_bn"],
        "duration_sec": round(final_dur, 2),
        "video_sha256": v_sha,
        "upload_result": upload_res,
        "issue_markdown": str(issue_md),
        "incremental_cost_usd": 0.0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Autonomous Daily Bangla Episode Generator")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--dry-run", action="store_true", help="Generate & QA-validate script only (no render/upload)")
    parser.add_argument("--skip-upload", action="store_true", help="Render locally without uploading private draft")
    args = parser.parse_args(argv)

    res = run_daily_production(db_path=args.db, upload_private=not args.skip_upload, dry_run=args.dry_run)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
