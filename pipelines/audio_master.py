#!/usr/bin/env python3
"""Audio preparation, Rhubarb phonetic lip-sync extraction, and -14 LUFS mastering."""
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parent.parent


def find_rhubarb() -> Path:
    matches = list((ROOT / "tools" / "rhubarb").rglob("rhubarb"))
    if not matches:
        raise FileNotFoundError("Rhubarb binary not found under tools/rhubarb")
    return matches[0]


def extract_visemes(input_audio: Path, output_json: Path) -> dict:
    """Convert audio to 16kHz mono WAV and run Rhubarb phonetic lip-sync."""
    output_json.parent.mkdir(parents=True, exist_ok=True)
    wav_16k = output_json.with_suffix(".16k.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(input_audio), "-ar", "16000", "-ac", "1", str(wav_16k)],
        capture_output=True,
        check=True,
    )
    rhubarb = find_rhubarb()
    subprocess.run(
        [str(rhubarb), "-r", "phonetic", "-f", "json", "-o", str(output_json), str(wav_16k)],
        capture_output=True,
        check=True,
    )
    wav_16k.unlink(missing_ok=True)
    return json.loads(output_json.read_text(encoding="utf-8"))


def master_audio_lufs(input_audio: Path, output_audio: Path, target_lufs: float = -14.0, true_peak: float = -1.0) -> dict:
    """Apply EBU R128 loudness normalization via FFmpeg loudnorm and return measured stats."""
    output_audio.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-i", str(input_audio),
        "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:print_format=json",
        "-ar", "48000", "-ac", "2",
        str(output_audio),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    match = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", proc.stderr)
    stats = json.loads(match.group(0)) if match else {}
    return stats


def probe_media(media_path: Path) -> dict:
    """Return FFprobe JSON metadata for audio or video files."""
    proc = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(media_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)
