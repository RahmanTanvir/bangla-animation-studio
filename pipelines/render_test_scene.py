#!/usr/bin/env python3
"""Phase 6-7 end-to-end benchmark & technical test scene builder."""
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import time

from pipelines.audio_master import extract_visemes, master_audio_lufs, probe_media
from pipelines.qa_validator import evaluate_audio_and_visemes

ROOT = Path(__file__).resolve().parent.parent
TOOL_GEN = ROOT.parent / "user_uploaded_files" / "ttl=63d" / "tool_generated"
OUTPUT_DIR = ROOT.parent / "artifacts" / "file_generation" / "ttl=63d" / "output"
PUBLIC_DIR = ROOT / "renderer" / "public"
NODE_BIN = Path.home() / ".local" / "node" / "bin"


def main() -> None:
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    bg_src = TOOL_GEN / "watermarked_img_905270828120333383.jpg"
    tts_src = TOOL_GEN / "test_scene_amma_bn.wav"
    assert bg_src.exists(), f"Missing background image: {bg_src}"
    assert tts_src.exists(), f"Missing Bangla TTS audio: {tts_src}"

    bg_dst = PUBLIC_DIR / "env_veranda_monsoon.jpg"
    shutil.copy2(bg_src, bg_dst)

    # 1. Extract Rhubarb phonetic lip-sync visemes from real Gemini TTS Bangla audio
    t0 = time.perf_counter()
    viseme_path = ROOT / "manifests" / "test_scene_visemes.json"
    visemes = extract_visemes(tts_src, viseme_path)
    rhubarb_sec = time.perf_counter() - t0

    # 2. Mix gentle procedural monsoon rain bed (-28 dB) under dialogue and master to -14 LUFS
    t1 = time.perf_counter()
    raw_probe = probe_media(tts_src)
    speech_dur = float(raw_probe["format"]["duration"])
    total_dur = speech_dur + 0.8

    mixed_wav = ROOT / "assets" / "audio" / "test_scene_mixed.wav"
    mastered_wav = PUBLIC_DIR / "test_scene_master.wav"
    mixed_wav.parent.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(tts_src),
            "-f", "lavfi", "-t", f"{total_dur:.2f}",
            "-i", "anoisesrc=color=pink:amplitude=0.015:sample_rate=48000",
            "-filter_complex",
            "[1:a]lowpass=f=1800,highpass=f=220,afade=t=in:d=0.4,afade=t=out:st="
            f"{max(0.1, total_dur - 0.5):.2f}:d=0.5[rain];"
            "[0:a]adelay=300|300,aresample=48000[voice];"
            "[voice][rain]amix=inputs=2:duration=longest:normalize=0[out]",
            "-map", "[out]",
            str(mixed_wav),
        ],
        capture_output=True,
        check=True,
    )
    lufs_stats = master_audio_lufs(mixed_wav, mastered_wav)
    audio_sec = time.perf_counter() - t1

    # Shift visemes by +0.30s to match voice adelay=300ms
    shifted_cues = [
        {"start": round(c["start"] + 0.30, 3), "end": round(c["end"] + 0.30, 3), "value": c["value"]}
        for c in visemes["mouthCues"]
    ]

    qa = evaluate_audio_and_visemes(lufs_stats, visemes)
    assert qa.passed, f"Audio/Viseme QA failed: {qa.errors}"

    # 3. Write Remotion scene_props.json
    fps = 24
    duration_frames = math.ceil(total_dur * fps)
    scene_props = {
        "durationInFrames": duration_frames,
        "backgroundImage": "env_veranda_monsoon.jpg",
        "audioFile": "test_scene_master.wav",
        "speakerNameBn": "আম্মা",
        "subtitleText": "বাবা, একটু বস না। বাইরে কী বৃষ্টি নামলো দেখ, চা-টা ঠান্ডা হয়ে গেল তো।",
        "emotion": "warm",
        "mouthCues": shifted_cues,
    }
    props_path = ROOT / "renderer" / "src" / "scene_props.json"
    props_path.write_text(json.dumps(scene_props, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4. Render 1080p @ 24fps MP4 + mid-speech diagnostic still frame
    env = os.environ.copy()
    env["PATH"] = f"{NODE_BIN}:{env.get('PATH', '')}"
    out_mp4 = OUTPUT_DIR / "bangla_studio_test_scene_01.mp4"
    still_png = ROOT / "qa" / "test_scene_frame_60.png"

    t2 = time.perf_counter()
    subprocess.run(
        [
            "npx", "remotion", "render",
            "src/index.ts", "BanglaTestScene", str(out_mp4),
            "--concurrency=2", "--codec=h264", "--crf=20", "--pixel-format=yuv420p",
        ],
        cwd=str(ROOT / "renderer"),
        env=env,
        check=True,
    )
    render_sec = time.perf_counter() - t2

    subprocess.run(
        [
            "npx", "remotion", "still",
            "src/index.ts", "BanglaTestScene", str(still_png),
            "--frame=60",
        ],
        cwd=str(ROOT / "renderer"),
        env=env,
        check=True,
    )

    mp4_probe = probe_media(out_mp4)
    benchmark = {
        "speech_duration_sec": round(speech_dur, 2),
        "video_duration_sec": round(float(mp4_probe["format"]["duration"]), 2),
        "frames": duration_frames,
        "fps": fps,
        "resolution": "1920x1080",
        "viseme_cues": len(shifted_cues),
        "rhubarb_time_sec": round(rhubarb_sec, 2),
        "audio_master_time_sec": round(audio_sec, 2),
        "remotion_render_time_sec": round(render_sec, 2),
        "realtime_factor": round(float(mp4_probe["format"]["duration"]) / render_sec, 3),
        "estimated_5min_render_min_2vcpu": round((300.0 / float(mp4_probe["format"]["duration"])) * render_sec / 60.0, 1),
        "lufs_integrated": lufs_stats.get("output_i"),
        "true_peak_db": lufs_stats.get("output_tp"),
        "mp4_size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
        "qa_passed": qa.passed,
    }
    bench_path = ROOT / "qa" / "phase6_7_benchmark.json"
    bench_path.write_text(json.dumps(benchmark, indent=2), encoding="utf-8")
    print(json.dumps(benchmark, indent=2))


if __name__ == "__main__":
    main()
