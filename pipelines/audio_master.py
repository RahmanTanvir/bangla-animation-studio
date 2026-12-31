#!/usr/bin/env python3
"""Audio preparation, Rhubarb phonetic lip-sync extraction, and broadcast two-pass -14 LUFS mastering."""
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
    """Apply two-pass EBU R128 loudness normalization with peak-safe makeup so hushed scenes still hit -14 LUFS."""
    output_audio.parent.mkdir(parents=True, exist_ok=True)

    # Pass 1: measure true integrated loudness
    pass1_cmd = [
        "ffmpeg", "-y", "-i", str(input_audio),
        "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:print_format=json",
        "-f", "null", "-",
    ]
    p1 = subprocess.run(pass1_cmd, capture_output=True, text=True, check=True)
    measured = _parse_loudnorm_json(p1.stderr)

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
    stats = _parse_loudnorm_json(p2.stderr)

    # If peak ceiling prevented reaching target_lufs (e.g. hushed whisper with one sharp gasp),
    # apply transparent lookahead limiter + makeup gain and re-verify
    try:
        out_i = float(stats.get("output_i", target_lufs))
    except (TypeError, ValueError):
        out_i = target_lufs

    if out_i < target_lufs - 1.5:
        gain_db = min(6.0, (target_lufs - out_i) + 0.5)
        tmp_boost = output_audio.with_suffix(".boost.wav")
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(output_audio),
                "-af", f"volume={gain_db:.2f}dB,alimiter=limit=0.84:level=disabled:attack=5:release=50",
                "-ar", "48000", "-ac", "2",
                str(tmp_boost),
            ],
            capture_output=True,
            check=True,
        )
        tmp_boost.replace(output_audio)
        p3 = subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(output_audio),
                "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11:print_format=json",
                "-f", "null", "-",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        re_meas = _parse_loudnorm_json(p3.stderr)
        if re_meas and re_meas.get("input_i") not in (None, "-inf", "inf"):
            stats["output_i"] = re_meas["input_i"]
            stats["output_tp"] = re_meas.get("input_tp", "-1.0")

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
