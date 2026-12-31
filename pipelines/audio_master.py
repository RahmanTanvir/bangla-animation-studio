#!/usr/bin/env python3
"""Audio preparation, Rhubarb phonetic lip-sync extraction, and two-pass -14 LUFS mastering."""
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


def _parse_loudnorm_json(stderr_text: str) -> dict:
    matches = re.findall(r"\{\s*\"input_i\"[\s\S]*?\}", stderr_text)
    return json.loads(matches[-1]) if matches else {}


def master_audio_lufs(input_audio: Path, output_audio: Path, target_lufs: float = -14.0, true_peak: float = -1.0) -> dict:
    """Apply two-pass linear EBU R128 loudness normalization via FFmpeg loudnorm and return measured stats."""
    output_audio.parent.mkdir(parents=True, exist_ok=True)

    # Pass 1: measure true integrated loudness, LRA, true peak, threshold, and offset
    pass1_cmd = [
        "ffmpeg", "-y", "-i", str(input_audio),
        "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:print_format=json",
        "-f", "null", "-",
    ]
    p1 = subprocess.run(pass1_cmd, capture_output=True, text=True, check=True)
    measured = _parse_loudnorm_json(p1.stderr)

    # Pass 2: linear normalization when valid non-infinite measurements exist
    valid_measured = (
        measured
        and measured.get("input_i") not in (None, "-inf", "inf")
        and measured.get("input_tp") not in (None, "-inf", "inf")
        and measured.get("input_lra") not in (None, "-inf", "inf")
        and measured.get("input_thresh") not in (None, "-inf", "inf")
    )
    if valid_measured:
        af = (
            f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:"
            f"measured_I={measured['input_i']}:measured_TP={measured['input_tp']}:"
            f"measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}:"
            f"offset={measured.get('target_offset', '0.0')}:linear=true:print_format=json"
        )
    else:
        af = f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:print_format=json"

    pass2_cmd = [
        "ffmpeg", "-y", "-i", str(input_audio),
        "-af", af,
        "-ar", "48000", "-ac", "2",
        str(output_audio),
    ]
    p2 = subprocess.run(pass2_cmd, capture_output=True, text=True, check=True)
    return _parse_loudnorm_json(p2.stderr)


def probe_media(media_path: Path) -> dict:
    """Return FFprobe JSON metadata for audio or video files."""
    proc = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(media_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)
