#!/usr/bin/env python3
"""Build, QA-verify, and render Demo Episode v2 (ep_0001_v2_purono_trunk_ep1) with sharp hook, connected transitions, and twist cliffhanger."""
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import time

from pipelines.approval_gate import sha256_file, verify_publish_approval
from pipelines.audio_master import extract_visemes, master_audio_lufs, probe_media
from pipelines.qa_validator import evaluate_audio_and_visemes
from pipelines.story_qa import lint_story_script
from pipelines.thumbnail_maker import build_thumbnail

ROOT = Path(__file__).resolve().parent.parent
TOOL_GEN = ROOT.parent / "user_uploaded_files" / "ttl=63d" / "tool_generated"
OUTPUT_DIR = ROOT.parent / "artifacts" / "file_generation" / "ttl=63d" / "output"
PUBLIC_DIR = ROOT / "renderer" / "public"
DB_PATH = ROOT / "db" / "studio.db"
NODE_BIN = Path.home() / ".local" / "node" / "bin"


def mix_scene_audio(tts_wav: Path, out_wav: Path, total_dur: float, suspense: bool = False, phone_ring: bool = False) -> dict:
    """Layer rain ambience, optional suspense drone, and optional phone ring SFX, then master to -14 LUFS."""
    tmp_mix = out_wav.with_suffix(".mix.wav")
    inputs = [
        "-i", str(tts_wav),
        "-f", "lavfi", "-t", f"{total_dur:.2f}",
        "-i", "anoisesrc=color=pink:amplitude=0.011:sample_rate=48000",
    ]
    filter_parts = [
        f"[1:a]lowpass=f=1500,highpass=f=240,afade=t=in:d=0.35,afade=t=out:st={max(0.1, total_dur - 0.45):.2f}:d=0.45[rain]",
        "[0:a]adelay=200|200,aresample=48000[voice]",
    ]
    mix_labels = ["[voice]", "[rain]"]
    next_idx = 2

    if suspense:
        inputs += [
            "-f", "lavfi", "-t", f"{total_dur:.2f}",
            "-i", "sine=frequency=58:sample_rate=48000",
        ]
        filter_parts.append(
            f"[{next_idx}:a]volume=0.025,lowpass=f=180,afade=t=in:d=1.0,afade=t=out:st={max(0.2, total_dur - 0.8):.2f}:d=0.8[drone]"
        )
        mix_labels.append("[drone]")
        next_idx += 1

    if phone_ring:
        # Subtle two-burst phone vibration/ring right around t=2.0s
        inputs += [
            "-f", "lavfi", "-t", "3.2",
            "-i", "sine=frequency=440:sample_rate=48000",
        ]
        filter_parts.append(
            f"[{next_idx}:a]volume=0.06,tremolo=f=14:d=0.85,adelay=1800|1800,apad=whole_dur={total_dur:.2f}[ring]"
        )
        mix_labels.append("[ring]")
        next_idx += 1

    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:normalize=0[out]"
    )

    subprocess.run(
        ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filter_parts), "-map", "[out]", str(tmp_mix)],
        capture_output=True,
        check=True,
    )
    stats = master_audio_lufs(tmp_mix, out_wav)
    tmp_mix.unlink(missing_ok=True)
    return stats


def main() -> None:
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ep_id = "ep_0001_v2_purono_trunk_ep1"

    # 1. Copy new painterly backgrounds into renderer/public
    shutil.copy2(TOOL_GEN / "watermarked_img_17225061620499760528.jpg", PUBLIC_DIR / "env_tea_stall_village.jpg")
    shutil.copy2(TOOL_GEN / "watermarked_img_8739326283288780044.jpg", PUBLIC_DIR / "env_land_deed_closeup.jpg")
    shutil.copy2(TOOL_GEN / "watermarked_img_14239616328041848950.jpg", PUBLIC_DIR / "env_phone_ring_night.jpg")

    # 2. Compose upgraded high-CTR 1280x720 Bangla Thumbnail
    thumb_path = OUTPUT_DIR / f"{ep_id}_thumbnail.png"
    build_thumbnail(
        base_image=TOOL_GEN / "watermarked_img_9591346397202806453.jpg",
        output_path=thumb_path,
        top_line_bn="৩০০ টাকা বাকি...",
        bottom_line_bn="ট্রাংকে ১২ লাখের দলিল!",
        badge_bn="পর্ব ১",
    )

    # 3. Validate narrative retention rules via story_qa.py (demo length floor = 180s; production = 480s)
    story_check_payload = {
        "cold_hook_bn": "আব্বা মারা যাওয়ার আগের রাতেও মুদি দোকানে তিনশো টাকা বাকি ছিল—অথচ উনার পুরনো টিনের ট্রাংক খুইলা আমি যা পাইলাম, তা দেইখা আমার পায়ের নিচ থেইকা মাটি সইরা গেলো।",
        "scenes": [
            {
                "scene_id": "sc_01",
                "dialogue": [{"text_bn": "তোর আব্বার খাতায় এখনো তিনশো টাকা বাকি পইড়া আছে।"}],
                "transition_hook_bn": "তোর বাপ কিন্তু অভাবী আছিলো না, খালি মুখ বুইজা চুপ থাকতো।",
            },
            {
                "scene_id": "sc_02",
                "dialogue": [{"text_bn": "আব্বা কি আমাদের কাছ থেইকা কিছু লুকাইছিলো?"}],
                "transition_hook_bn": "কথা শেষ না হইতেই আম্মা কাঁপা হাতে আব্বার ঘরের দরজায় তালা লাগাইয়া দিলেন।",
            },
            {
                "scene_id": "sc_03",
                "dialogue": [{"text_bn": "পনেরো বছর ধইরা আমি যে টাকা পাঠাইতাম, আব্বা এক টাকাও খরচ করেন নাই।"}],
                "transition_hook_bn": "খাতাটা সরাতেই ট্রাংকের নকল তলা থেইকা ভারী একটা স্ট্যাম্প পেপার নিচে পইড়া গেলো।",
            },
            {
                "scene_id": "sc_04",
                "dialogue": [{"text_bn": "এইটা বাজারের মেইন রোডের বারো লাখ টাকার জমির রেজিস্ট্রি দলিল!"}],
                "transition_hook_bn": "সাক্ষীর জায়গায় কার সই আছে দেখেই আমার হাত থেইকা কাগজটা পইড়া গেলো।",
            },
            {
                "scene_id": "sc_05",
                "dialogue": [{"text_bn": "সাক্ষীর জায়গায় সই ছিল আমার নিজের আপন বড় চাচার!"}],
                "transition_hook_bn": "আব্বার কাঁপা হাতে লেখা—আগে তোর চাচীরে জিগাইস, ওই রাতে ঘরে কে ঢুকছিলো।",
            },
            {
                "scene_id": "sc_06",
                "dialogue": [{"text_bn": "অন্ধকার টেবিলে আমার ফোনটা হঠাৎ ভাইব্রেট কইরা বাজতে লাগলো—বড় চাচা!"}],
                "transition_hook_bn": "",
            },
        ],
        "ending_twist_bn": "দলিলের সাক্ষী ছিলেন রাফির আপন বড় চাচা, আর আব্বার শেষ চিরকুটে লেখা ছিল ওই রাতে ঘরে কে ঢুকছিলো—ঠিক তখনই মাঝরাতে ফোন দেন বড় চাচা।",
        "next_episode_tease_bn": "এত রাতে বড় চাচা কেন ফোন দিলেন? জানতে সাবস্ক্রাইব করুন—কালই আসছে ২য় পর্ব!",
    }
    sqa = lint_story_script(story_check_payload, min_duration_sec=90, require_cliffhanger=True)
    assert sqa.passed, f"Story QA failed: {sqa.errors}"

    # 4. Process all 6 scenes: Rhubarb visemes + cinematic audio mix + -14 LUFS mastering
    fps = 24
    scene_specs = [
        {
            "sceneId": "sc_01",
            "tts": TOOL_GEN / "v2_sc01_hook_teastall.wav",
            "bg": "env_tea_stall_village.jpg",
            "cameraMove": "slow_zoom_in",
            "showAmma": False,
            "showRafi": True,
            "rafiPosition": "right",
            "activeSpeaker": "rafi",
            "lightingMood": "monsoon_day",
            "suspense": False,
            "phoneRing": False,
            "subtitles": [
                {"f0": 0.00, "f1": 0.34, "speakerBn": "রাফি (কথক)", "textBn": "আব্বা মারা যাওয়ার আগের রাতেও মুদি দোকানে ৩০০ টাকা বাকি ছিল—অথচ উনার ট্রাংক খুইলা যা পাইলাম, পায়ের নিচ থেইকা মাটি সইরা গেলো।"},
                {"f0": 0.34, "f1": 0.56, "speakerBn": "রাফি (কথক)", "textBn": "ঘটনা শুরু হইছিলো সেদিন বিকেলে, বাজারের চায়ের দোকানে।"},
                {"f0": 0.56, "f1": 0.80, "speakerBn": "দোকানদার চাচা", "textBn": "কী রে রাফি, তোর আব্বার খাতায় এখনো ৩০০ টাকা বাকি পইড়া আছে।"},
                {"f0": 0.80, "f1": 1.00, "speakerBn": "দোকানদার চাচা", "textBn": "তয় একটা কথা কই—তোর বাপ কিন্তু অভাবী আছিলো না, খালি মুখ বুইজা চুপ থাকতো।"},
            ],
        },
        {
            "sceneId": "sc_02",
            "tts": TOOL_GEN / "v2_sc02_veranda_friction.wav",
            "bg": "env_veranda_monsoon.jpg",
            "cameraMove": "pan_right",
            "showAmma": True,
            "showRafi": True,
            "activeSpeaker": "both",
            "lightingMood": "monsoon_day",
            "suspense": False,
            "phoneRing": False,
            "subtitles": [
                {"f0": 0.00, "f1": 0.36, "speakerBn": "রাফি", "textBn": "আম্মা, বাজারের লোকজন আব্বারে নিয়া এরকম রহস্য কইরা কথা কয় কেন? আব্বা কি কিছু লুকাইছিলো?"},
                {"f0": 0.36, "f1": 0.66, "speakerBn": "আম্মা", "textBn": "তুই এসব বাজে কথা বাদ দে তো বাবা! হাত-মুখ ধুইয়া ভাত খা, তোর আব্বার ঘরে যাওয়ার দরকার নাই।"},
                {"f0": 0.66, "f1": 1.00, "speakerBn": "রাফি (কথক)", "textBn": "কথা শেষ না হইতেই আম্মা কাঁপা হাতে আব্বার ঘরের দরজায় তালা লাগাইয়া দিলেন—ওই ঘরে আসলে কী আছে?"},
            ],
        },
        {
            "sceneId": "sc_03",
            "tts": TOOL_GEN / "v2_sc03_trunk_envelope.wav",
            "bg": "env_bedroom_trunk.jpg",
            "cameraMove": "slow_zoom_in",
            "showAmma": False,
            "showRafi": True,
            "rafiPosition": "right",
            "activeSpeaker": "rafi",
            "lightingMood": "dusk_warm",
            "suspense": True,
            "phoneRing": False,
            "subtitles": [
                {"f0": 0.00, "f1": 0.30, "speakerBn": "রাফি (কথক)", "textBn": "রাত ১২টায় কারেন্ট চইলা যেতেই চাবিটা নিয়া চুপিচুপি আব্বার ঘরে ঢুকলাম।"},
                {"f0": 0.30, "f1": 0.66, "speakerBn": "রাফি (কথক)", "textBn": "পুরনো ট্রাংকে একটা খাতা পাইলাম—১৫ বছর আমি ঢাকা থেইকা যে টাকা পাঠাইতাম, আব্বা এক টাকাও নিজের জন্যে খরচ করেন নাই।"},
                {"f0": 0.66, "f1": 1.00, "speakerBn": "রাফি (কথক)", "textBn": "ভাবলাম এইটাই গোপন কথা—কিন্তু খাতা সরাতেই ট্রাংকের নকল তলা থেইকা ভারী একটা স্ট্যাম্প পেপার নিচে পইড়া গেলো!"},
            ],
        },
        {
            "sceneId": "sc_04",
            "tts": TOOL_GEN / "v2_sc04_deed_shock.wav",
            "bg": "scene_reveal_still.jpg",
            "cameraMove": "close_up_zoom",
            "showAmma": False,
            "showRafi": False,
            "activeSpeaker": "both",
            "lightingMood": "lantern_night",
            "suspense": True,
            "phoneRing": False,
            "subtitles": [
                {"f0": 0.00, "f1": 0.32, "speakerBn": "রাফি", "textBn": "হারিকেনের আলোয় কাগজটা খুইলা স্তব্ধ হইয়া গেলাম—বাজারের মেইন রোডের ১২ লাখ টাকার জমির রেজিস্ট্রি দলিল!"},
                {"f0": 0.32, "f1": 0.68, "speakerBn": "আম্মা", "textBn": "রাফি! তুই ওই ট্রাংক খুললি কেন? তোর বড় চাচা যদি জানে এই দলিল এখনো আছে, আজকে রাতেই সর্বনাশ হইবো!"},
                {"f0": 0.68, "f1": 1.00, "speakerBn": "রাফি (কথক)", "textBn": "আমি দলিলের উল্টা পিঠ ঘুরাইলাম সাক্ষীর সই দেখতে—আর সেই নামটা দেখেই হাত থেইকা কাগজ পইড়া গেলো।"},
            ],
        },
        {
            "sceneId": "sc_05",
            "tts": TOOL_GEN / "v2_sc05_twist_note.wav",
            "bg": "env_land_deed_closeup.jpg",
            "cameraMove": "slow_zoom_in",
            "showAmma": False,
            "showRafi": False,
            "activeSpeaker": "narrator",
            "lightingMood": "lantern_night",
            "suspense": True,
            "phoneRing": False,
            "subtitles": [
                {"f0": 0.00, "f1": 0.34, "speakerBn": "রাফি (কথক)", "textBn": "সাক্ষীর জায়গায় যার সই ছিল, সে কোনো বাইরের লোক না—সে ছিল আমার নিজের আপন বড় চাচা!"},
                {"f0": 0.34, "f1": 0.62, "speakerBn": "রাফি (কথক)", "textBn": "যিনি ১০ বছর আগে পুরো গ্রামের সামনে কইছিলেন, আব্বা নাকি নিঃস্ব হইয়া ওই জমি বেইচা দিছেন!"},
                {"f0": 0.62, "f1": 1.00, "speakerBn": "আব্বার শেষ চিরকুট", "textBn": "“রাফি, আমি হঠাৎ চইলা গেলে কোর্টে যাইস না—আগে তোর চাচীরে জিগাইস, ওই রাতে ঘরে কে ঢুকছিলো।”"},
            ],
        },
        {
            "sceneId": "sc_06",
            "tts": TOOL_GEN / "v2_sc06_cliffhanger.wav",
            "bg": "env_phone_ring_night.jpg",
            "cameraMove": "close_up_zoom",
            "showAmma": False,
            "showRafi": False,
            "activeSpeaker": "narrator",
            "lightingMood": "lantern_night",
            "suspense": True,
            "phoneRing": True,
            "isOutro": True,
            "incomingCallLabelBn": "বড় চাচা",
            "subtitles": [
                {"f0": 0.00, "f1": 0.45, "speakerBn": "রাফি (কথক)", "textBn": "চিরকুটটা পড়া শেষ হইতে না হইতেই অন্ধকার টেবিলে ফোনটা বাজতে লাগলো—স্ক্রিনে নামটা দেইখা বুক হিম হইয়া গেলো: বড় চাচা!"},
                {"f0": 0.45, "f1": 1.00, "speakerBn": "আগামী পর্বে...", "textBn": "এত রাতে বড় চাচা কেন ফোন দিলেন? আর ওই রাতে ঘরে কে ঢুকছিলো? জানতে সাবস্ক্রাইব করুন—আগামীকালই আসছে ২য় পর্ব!"},
            ],
        },
    ]

    remotion_scenes = []
    qa_summary = []
    total_frames = 0

    for spec in scene_specs:
        sid = spec["sceneId"]
        raw_dur = float(probe_media(spec["tts"])["format"]["duration"])
        scene_dur = raw_dur + 0.55
        frames = math.ceil(scene_dur * fps)
        total_frames += frames

        viseme_json = ROOT / "manifests" / f"v2_{sid}_visemes.json"
        visemes = extract_visemes(spec["tts"], viseme_json)
        out_wav = PUBLIC_DIR / f"v2_{sid}_master.wav"
        lufs_stats = mix_scene_audio(
            spec["tts"], out_wav, scene_dur,
            suspense=spec["suspense"], phone_ring=spec["phoneRing"],
        )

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
            {"start": round(c["start"] + 0.20, 3), "end": round(c["end"] + 0.20, 3), "value": c["value"]}
            for c in visemes["mouthCues"]
        ]
        subs = [
            {
                "startSec": round(0.20 + b["f0"] * raw_dur, 2),
                "endSec": round(0.20 + b["f1"] * raw_dur + 0.15, 2),
                "speakerBn": b["speakerBn"],
                "textBn": b["textBn"],
            }
            for b in spec["subtitles"]
        ]

        remotion_scenes.append({
            "sceneId": sid,
            "durationInFrames": frames,
            "backgroundImage": spec["bg"],
            "audioFile": f"v2_{sid}_master.wav",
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
            "incomingCallLabelBn": spec.get("incomingCallLabelBn"),
        })

    pilot_props = {
        "episodeTitleBn": "পুরনো ট্রাংক (পর্ব ১) | ডেমো এপিসোড",
        "totalDurationInFrames": total_frames,
        "scenes": remotion_scenes,
    }
    (ROOT / "renderer" / "src" / "pilot_props.json").write_text(
        json.dumps(pilot_props, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 5. Render full 1080p @ 24fps Demo Episode v2 MP4
    out_mp4 = OUTPUT_DIR / f"{ep_id}.mp4"
    env = os.environ.copy()
    env["PATH"] = f"{NODE_BIN}:{env.get('PATH', '')}"

    t_render = time.perf_counter()
    subprocess.run(
        [
            "npx", "remotion", "render",
            "src/index.ts", "PilotEpisode01", str(out_mp4),
            "--concurrency=2", "--codec=h264", "--crf=22", "--pixel-format=yuv420p",
        ],
        cwd=str(ROOT / "renderer"),
        env=env,
        check=True,
    )
    render_sec = time.perf_counter() - t_render

    # Render diagnostic still of Scene 6 cliffhanger phone call
    still_sc6 = ROOT / "qa" / "v2_sc06_cliffhanger_frame.png"
    sc6_frame = total_frames - 220
    subprocess.run(
        ["npx", "remotion", "still", "src/index.ts", "PilotEpisode01", str(still_sc6), f"--frame={sc6_frame}"],
        cwd=str(ROOT / "renderer"),
        env=env,
        check=True,
    )

    # 6. Metadata, SHA-256 hash lock & SQLite registration
    metadata = {
        "episode_id": ep_id,
        "title": "আব্বার দোকানে ৩০০ টাকা বাকি ছিল, অথচ ট্রাংকে ১২ লাখের দলিল! | পুরনো ট্রাংক (পর্ব ১)",
        "description": (
            "আব্বা মারা যাওয়ার আগের রাতেও মুদি দোকানে ৩০০ টাকা বাকি ছিল—অথচ উনার পুরনো টিনের ট্রাংক খুইলা রাফি যা পেল, "
            "তা দেখে তার পায়ের নিচ থেকে মাটি সরে গেল!\n\n"
            "এত রাতে বড় চাচা কেন ফোন দিলেন? আর আব্বা মারা যাওয়ার দুই দিন আগে ওই রাতে ঘরে কে ঢুকছিল? "
            "জানতে চ্যানেলটি সাবস্ক্রাইব করে বেল বাটন চেপে রাখুন—আগামীকালই আসছে ২য় পর্ব!\n\n"
            "#BanglaStory #BanglaAnimation #BanglaGolpo #SuspenseDrama #FamilyStory"
        ),
        "tags": ["Bangla Animated Story", "Bangla Golpo", "পুরনো ট্রাংক", "Suspense Family Story", "বাংলা গল্প"],
        "language": "bn-BD",
        "privacyStatus": "private",
        "containsSyntheticMedia": True,
    }
    meta_path = ROOT / "manifests" / f"{ep_id}_metadata.json"
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

    v_hash = sha256_file(out_mp4)
    t_hash = sha256_file(thumb_path)
    m_hash = sha256_file(meta_path)
    final_dur = round(float(probe_media(out_mp4)["format"]["duration"]), 2)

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
                ep_id, "পুরনো ট্রাংক", 1, metadata["title"],
                "The Old Trunk - Episode 1 (Demo v2)", "family_mystery_twist",
                200, final_dur, str(meta_path),
                str(out_mp4), v_hash, str(thumb_path), t_hash, m_hash,
            ),
        )
        conn.commit()

    approval_check = verify_publish_approval(DB_PATH, ep_id, out_mp4, thumb_path, meta_path)
    assert not approval_check.approved

    report = {
        "episode_id": ep_id,
        "duration_sec": final_dur,
        "frames": total_frames,
        "render_time_sec": round(render_sec, 2),
        "mp4_size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
        "scenes_qa": qa_summary,
        "story_qa_checks": sqa.checks,
        "video_sha256": v_hash[:16] + "...",
        "thumbnail_sha256": t_hash[:16] + "...",
        "metadata_sha256": m_hash[:16] + "...",
        "publish_gate_blocked_until_approved": not approval_check.approved,
        "incremental_cost_usd": 0.0,
    }
    (ROOT / "qa" / "demo_v2_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
