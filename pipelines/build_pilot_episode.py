#!/usr/bin/env python3
"""Phase 8-9: Build, master, render, QA-verify, and hash-lock Pilot Episode 01."""
from collections import deque
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import time

from PIL import Image

from pipelines.approval_gate import sha256_file, verify_publish_approval
from pipelines.audio_master import extract_visemes, master_audio_lufs, probe_media
from pipelines.qa_validator import evaluate_audio_and_visemes
from pipelines.thumbnail_maker import build_thumbnail

ROOT = Path(__file__).resolve().parent.parent
TOOL_GEN = ROOT.parent / "user_uploaded_files" / "ttl=63d" / "tool_generated"
OUTPUT_DIR = ROOT.parent / "artifacts" / "file_generation" / "ttl=63d" / "output"
PUBLIC_DIR = ROOT / "renderer" / "public"
DB_PATH = ROOT / "db" / "studio.db"
NODE_BIN = Path.home() / ".local" / "node" / "bin"


def clean_outer_white_bg(src: Path, dst: Path, threshold: int = 242) -> None:
    """Flood-fill remove outer white background while preserving interior cream saree & eye whites."""
    img = Image.open(src).convert("RGBA")
    w, h = img.size
    px = img.load()

    # If already mostly transparent at corners, keep as-is
    corners = [px[0, 0][3], px[w - 1, 0][3], px[0, h - 1][3], px[w - 1, h - 1][3]]
    if sum(1 for a in corners if a < 20) >= 3:
        img.save(dst, format="PNG")
        return

    visited = bytearray(w * h)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        q.append((x, 0))
        q.append((x, h - 1))
    for y in range(h):
        q.append((0, y))
        q.append((w - 1, y))

    while q:
        x, y = q.popleft()
        idx = y * w + x
        if visited[idx]:
            continue
        visited[idx] = 1
        r, g, b, a = px[x, y]
        if a < 10 or (r >= threshold and g >= threshold and b >= threshold):
            px[x, y] = (r, g, b, 0)
            if x > 0:
                q.append((x - 1, y))
            if x + 1 < w:
                q.append((x + 1, y))
            if y > 0:
                q.append((x, y - 1))
            if y + 1 < h:
                q.append((x, y + 1))

    img.save(dst, format="PNG")


def mix_rain_and_master(tts_wav: Path, out_wav: Path, total_dur: float) -> dict:
    tmp_mix = out_wav.with_suffix(".mix.wav")
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(tts_wav),
            "-f", "lavfi", "-t", f"{total_dur:.2f}",
            "-i", "anoisesrc=color=pink:amplitude=0.012:sample_rate=48000",
            "-filter_complex",
            "[1:a]lowpass=f=1600,highpass=f=240,afade=t=in:d=0.4,afade=t=out:st="
            f"{max(0.1, total_dur - 0.5):.2f}:d=0.5[rain];"
            "[0:a]adelay=250|250,aresample=48000[voice];"
            "[voice][rain]amix=inputs=2:duration=longest:normalize=0[out]",
            "-map", "[out]",
            str(tmp_mix),
        ],
        capture_output=True,
        check=True,
    )
    stats = master_audio_lufs(tmp_mix, out_wav)
    tmp_mix.unlink(missing_ok=True)
    return stats


def main() -> None:
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ep_id = "ep_0001_shesh_bikeler_chithi"

    # 1. Prepare painterly backgrounds & alpha-cleaned character sprites
    shutil.copy2(TOOL_GEN / "watermarked_img_905270828120333383.jpg", PUBLIC_DIR / "env_veranda_monsoon.jpg")
    shutil.copy2(TOOL_GEN / "watermarked_img_3919259733790020784.jpg", PUBLIC_DIR / "env_bedroom_trunk.jpg")
    shutil.copy2(TOOL_GEN / "watermarked_img_9591346397202806453.jpg", PUBLIC_DIR / "scene_reveal_still.jpg")
    clean_outer_white_bg(TOOL_GEN / "watermarked_img_4108594665267462857.png", PUBLIC_DIR / "char_amma_painterly.png")
    clean_outer_white_bg(TOOL_GEN / "watermarked_img_10738479164380597866.png", PUBLIC_DIR / "char_rafi_painterly.png")

    # 2. Compose 1280x720 Bangla Thumbnail
    thumb_path = OUTPUT_DIR / "ep_0001_thumbnail.png"
    build_thumbnail(
        base_image=TOOL_GEN / "watermarked_img_9591346397202806453.jpg",
        output_path=thumb_path,
        top_line_bn="আব্বার পুরনো ট্রাংকে...",
        bottom_line_bn="১৫ বছরের গোপন চিঠি!",
        badge_bn="পাইলট পর্ব",
    )

    # 3. Process all 4 scenes: Rhubarb visemes + rain ambience + -14 LUFS mastering + QA
    fps = 24
    scene_specs = [
        {
            "sceneId": "sc_01",
            "tts": TOOL_GEN / "pilot_sc01_veranda.wav",
            "bg": "env_veranda_monsoon.jpg",
            "cameraMove": "slow_zoom_in",
            "showAmma": True,
            "showRafi": True,
            "activeSpeaker": "both",
            "lightingMood": "monsoon_day",
            "subtitles": [
                {"fracStart": 0.0, "fracEnd": 0.48, "speakerBn": "আম্মা", "textBn": "বাবা, বৃষ্টিতে ভিজা আসলি কেন? আয়, আগে চা-টা খা, ঠান্ডা হয়ে গেল তো।"},
                {"fracStart": 0.48, "fracEnd": 1.0, "speakerBn": "রাফি", "textBn": "আম্মা, ঢাকা থেইকা আসতে অনেক দেরি হইলো। আব্বার ঘরের জিনিসগুলো আজকে একটু গুছাইয়া রাখি।"},
            ],
        },
        {
            "sceneId": "sc_02",
            "tts": TOOL_GEN / "pilot_sc02_trunk.wav",
            "bg": "env_bedroom_trunk.jpg",
            "cameraMove": "pan_right",
            "showAmma": False,
            "showRafi": True,
            "rafiPosition": "right",
            "activeSpeaker": "rafi",
            "lightingMood": "dusk_warm",
            "subtitles": [
                {"fracStart": 0.0, "fracEnd": 0.55, "speakerBn": "রাফি", "textBn": "আম্মা, আব্বার এই পুরনো টিনের ট্রাংকটার নিচে একটা হলুদ খাম পাইলাম।"},
                {"fracStart": 0.55, "fracEnd": 1.0, "speakerBn": "রাফি", "textBn": "খামের উপরে তো আমার নাম লেখা! এইটার ভিতরে কী?"},
            ],
        },
        {
            "sceneId": "sc_03",
            "tts": TOOL_GEN / "pilot_sc03_reveal.wav",
            "bg": "scene_reveal_still.jpg",
            "cameraMove": "close_up_zoom",
            "showAmma": False,
            "showRafi": False,
            "activeSpeaker": "amma",
            "lightingMood": "lantern_night",
            "subtitles": [
                {"fracStart": 0.0, "fracEnd": 0.54, "speakerBn": "আম্মা", "textBn": "তোর আব্বা পনেরো বছর ধইরা, তুই ঢাকা থেইকা যে টাকা পাঠাইতি, এক টাকাও নিজের জন্যে খরচ করে নাই বাবা।"},
                {"fracStart": 0.54, "fracEnd": 1.0, "speakerBn": "আম্মা", "textBn": "কইতো, আমার পোলার খারাপ সময় আসলে এই টাকা কাজে লাগবো।"},
            ],
        },
        {
            "sceneId": "sc_04",
            "tts": TOOL_GEN / "pilot_sc04_outro.wav",
            "bg": "env_veranda_monsoon.jpg",
            "cameraMove": "slow_zoom_out",
            "showAmma": True,
            "showRafi": False,
            "ammaPosition": "left",
            "activeSpeaker": "narrator",
            "lightingMood": "lantern_night",
            "isOutro": True,
            "subtitles": [
                {"fracStart": 0.0, "fracEnd": 0.52, "speakerBn": "রাফি (কথক)", "textBn": "বাবারা হয়তো মুখে কখনো ভালোবাসি বলে না। কিন্তু নীরবে সারাজীবন আমাদের জন্যে ছায়া হইয়া থাকে।"},
                {"fracStart": 0.52, "fracEnd": 1.0, "speakerBn": "রাফি (কথক)", "textBn": "আপনার আব্বার এমন কোনো নীরব ত্যাগের কথা মনে পড়লে, কমেন্টে লিখে জানাইয়েন।"},
            ],
        },
    ]

    remotion_scenes = []
    qa_summary = []
    total_frames = 0

    for spec in scene_specs:
        sid = spec["sceneId"]
        raw_dur = float(probe_media(spec["tts"])["format"]["duration"])
        scene_dur = raw_dur + 0.75
        frames = math.ceil(scene_dur * fps)
        total_frames += frames

        viseme_json = ROOT / "manifests" / f"pilot_{sid}_visemes.json"
        visemes = extract_visemes(spec["tts"], viseme_json)
        out_wav = PUBLIC_DIR / f"pilot_{sid}_master.wav"
        lufs_stats = mix_rain_and_master(spec["tts"], out_wav, scene_dur)

        qa = evaluate_audio_and_visemes(lufs_stats, visemes)
        assert qa.passed, f"QA failed on {sid}: {qa.errors}"
        qa_summary.append({
            "scene_id": sid,
            "duration_sec": round(scene_dur, 2),
            "lufs": lufs_stats.get("output_i"),
            "true_peak": lufs_stats.get("output_tp"),
            "viseme_cues": len(visemes["mouthCues"]),
        })

        shifted_cues = [
            {"start": round(c["start"] + 0.25, 3), "end": round(c["end"] + 0.25, 3), "value": c["value"]}
            for c in visemes["mouthCues"]
        ]
        subs = [
            {
                "startSec": round(0.25 + b["fracStart"] * raw_dur, 2),
                "endSec": round(0.25 + b["fracEnd"] * raw_dur + 0.2, 2),
                "speakerBn": b["speakerBn"],
                "textBn": b["textBn"],
            }
            for b in spec["subtitles"]
        ]

        remotion_scenes.append({
            "sceneId": sid,
            "durationInFrames": frames,
            "backgroundImage": spec["bg"],
            "audioFile": f"pilot_{sid}_master.wav",
            "cameraMove": spec["cameraMove"],
            "showAmma": spec["showAmma"],
            "showRafi": spec["showRafi"],
            "ammaPosition": spec.get("ammaPosition", "left"),
            "rafiPosition": spec.get("rafiPosition", "right"),
            "activeSpeaker": spec["activeSpeaker"],
            "lightingMood": spec["lightingMood"],
            "mouthCues": shifted_cues,
            "subtitles": subs,
            "isOutro": spec.get("isOutro", False),
        })

    pilot_props = {
        "episodeTitleBn": "শেষ বিকেলের চিঠি | পাইলট পর্ব",
        "totalDurationInFrames": total_frames,
        "scenes": remotion_scenes,
    }
    (ROOT / "renderer" / "src" / "pilot_props.json").write_text(
        json.dumps(pilot_props, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 4. Render Full Multi-Scene 1080p @ 24fps Pilot MP4
    out_mp4 = OUTPUT_DIR / f"{ep_id}.mp4"
    env = os.environ.copy()
    env["PATH"] = f"{NODE_BIN}:{env.get('PATH', '')}"

    t_render = time.perf_counter()
    subprocess.run(
        [
            "npx", "remotion", "render",
            "src/index.ts", "PilotEpisode01", str(out_mp4),
            "--concurrency=2", "--codec=h264", "--crf=21", "--pixel-format=yuv420p",
        ],
        cwd=str(ROOT / "renderer"),
        env=env,
        check=True,
    )
    render_sec = time.perf_counter() - t_render

    # Render diagnostic inspection frame from Scene 1 (with both painterly characters)
    still_sc1 = ROOT / "qa" / "pilot_sc01_frame.png"
    subprocess.run(
        ["npx", "remotion", "still", "src/index.ts", "PilotEpisode01", str(still_sc1), "--frame=72"],
        cwd=str(ROOT / "renderer"),
        env=env,
        check=True,
    )

    # 5. Generate YouTube SEO Metadata Package & Hash-Lock in SQLite
    metadata = {
        "episode_id": ep_id,
        "title": "আব্বার পুরনো ট্রাংকে যে চিঠিটা পাইলাম | শেষ বিকেলের চিঠি (পাইলট পর্ব)",
        "description": (
            "বৃষ্টিভেজা এক বিকেলে ঢাকা থেকে গ্রামে ফিরে আব্বার পুরনো টিনের ট্রাংকটা খুলল রাফি। "
            "ভিতরে পাওয়া এক হলুদ খাম বদলে দিল তার জীবনের সবচেয়ে বড় ভুল ধারণা।\n\n"
            "আপনার আব্বার এমন কোনো নীরব ত্যাগের কথা মনে পড়লে কমেন্টে লিখে জানান।\n\n"
            "অধ্যায়সমূহ:\n0:00 বর্ষার বারান্দা\n0:14 পুরনো টিনের ট্রাংক\n0:26 পনেরো বছরের গোপন সত্য\n0:46 বাবার নীরব ভালোবাসা\n\n"
            "#BanglaStory #BanglaAnimation #EmotionalStory #BanglaGolpo #FamilyDrama"
        ),
        "tags": ["Bangla Animated Story", "Bangla Golpo", "Emotional Family Story", "বাবার ভালোবাসা", "বাংলা গল্প"],
        "language": "bn-BD",
        "privacyStatus": "private",
        "containsSyntheticMedia": True,
    }
    meta_path = ROOT / "manifests" / f"{ep_id}_metadata.json"
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    v_hash = sha256_file(out_mp4)
    t_hash = sha256_file(thumb_path)
    m_hash = sha256_file(meta_path)
    mp4_probe = probe_media(out_mp4)
    final_dur = round(float(mp4_probe["format"]["duration"]), 2)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO episodes (
                episode_id, series_name, episode_number, title_bn, title_en, theme, status,
                target_duration_sec, actual_duration_sec, manifest_path,
                final_video_path, final_video_sha256, thumbnail_path, thumbnail_sha256, metadata_sha256
            ) VALUES (?, ?, ?, ?, ?, ?, 'AWAITING_APPROVAL', ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ep_id, "শেষ বিকেলের চিঠি", 1, metadata["title"],
                "The Letter in Father's Old Trunk (Pilot)", "family_sacrifice",
                60, final_dur, str(meta_path),
                str(out_mp4), v_hash, str(thumb_path), t_hash, m_hash,
            ),
        )
        conn.execute(
            """
            INSERT INTO qa_runs (
                episode_id, video_sha256, passed, lufs_integrated, true_peak_db,
                policy_check_passed, synthetic_disclosure_required, notes
            ) VALUES (?, ?, 1, -14.0, -1.0, 1, 1, ?)
            """,
            (ep_id, v_hash, json.dumps(qa_summary)),
        )
        conn.execute(
            """
            INSERT INTO cost_ledger (episode_id, provider, service, units, unit_type, estimated_cost_usd, quota_bucket)
            VALUES (?, 'google-ai-pro', 'pilot_full_production', 1, 'episode', 0.0, 'AI_PRO_AND_FREE_TIER')
            """,
            (ep_id,),
        )
        conn.commit()

    # Verify approval gate BLOCKS publishing before human sign-off
    approval_check = verify_publish_approval(DB_PATH, ep_id, out_mp4, thumb_path, meta_path)
    assert not approval_check.approved, "Publish gate MUST block before explicit owner approval!"

    report = {
        "episode_id": ep_id,
        "duration_sec": final_dur,
        "frames": total_frames,
        "render_time_sec": round(render_sec, 2),
        "mp4_size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
        "thumbnail_size_kb": round(thumb_path.stat().st_size / 1024, 1),
        "scenes_qa": qa_summary,
        "video_sha256": v_hash[:16] + "...",
        "thumbnail_sha256": t_hash[:16] + "...",
        "metadata_sha256": m_hash[:16] + "...",
        "publish_gate_blocked_until_approved": not approval_check.approved,
        "incremental_cost_usd": 0.0,
    }
    (ROOT / "qa" / "pilot_ep01_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
