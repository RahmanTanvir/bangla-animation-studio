import json
import os
from pathlib import Path
import subprocess
import tempfile

import pytest

from config.secrets_loader import load_settings

ROOT = Path(__file__).resolve().parent.parent
VENV_BIN = ROOT / ".venv" / "bin"
NODE_BIN = Path.home() / ".local" / "node" / "bin"


def _find_rhubarb() -> Path:
    matches = list((ROOT / "tools" / "rhubarb").rglob("rhubarb"))
    assert matches, "Rhubarb binary not found under tools/rhubarb"
    return matches[0]


def test_secrets_loader_guardrails(monkeypatch):
    settings = load_settings()
    assert settings.allow_paid_billing is False
    assert settings.max_daily_spend_usd == 0.0
    assert settings.require_exact_hash_approval is True

    monkeypatch.setenv("STUDIO_REQUIRE_EXACT_HASH_APPROVAL", "false")
    with pytest.raises(RuntimeError, match="SECURITY VIOLATION"):
        load_settings()


def test_bangla_edge_tts_and_rhubarb_lipsync_pipeline():
    """End-to-end verification: Bangla text -> Edge TTS -> WAV -> Rhubarb phonetic visemes."""
    rhubarb = _find_rhubarb()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        mp3_path = tmp_dir / "sample_bn.mp3"
        wav_path = tmp_dir / "sample_bn.wav"
        viseme_path = tmp_dir / "sample_visemes.json"

        # 1. Generate real Bangla (bn-BD) speech with Edge TTS
        tts_cmd = [
            str(VENV_BIN / "edge-tts"),
            "--voice", "bn-BD-PradeepNeural",
            "--text", "আম্মা, চায়ের কাপটা টেবিলেই রাখলাম।",
            "--write-media", str(mp3_path),
        ]
        res = subprocess.run(tts_cmd, capture_output=True, text=True, check=False)
        assert res.returncode == 0, f"edge-tts failed: {res.stderr}"
        assert mp3_path.exists() and mp3_path.stat().st_size > 2000

        # 2. Convert to 16kHz mono WAV via FFmpeg
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mp3_path), "-ar", "16000", "-ac", "1", str(wav_path)],
            capture_output=True,
            check=True,
        )
        assert wav_path.exists() and wav_path.stat().st_size > 4000

        # 3. Extract lip-sync visemes using Rhubarb phonetic recognizer (language-independent)
        res_rhubarb = subprocess.run(
            [str(rhubarb), "-r", "phonetic", "-f", "json", "-o", str(viseme_path), str(wav_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res_rhubarb.returncode == 0, f"rhubarb failed: {res_rhubarb.stderr}"
        data = json.loads(viseme_path.read_text(encoding="utf-8"))
        cues = data.get("mouthCues", [])
        assert len(cues) >= 4, f"Expected >=4 mouth cues, got {len(cues)}"
        assert data["metadata"]["duration"] > 1.0


def test_remotion_versions_valid():
    env = os.environ.copy()
    env["PATH"] = f"{NODE_BIN}:{env.get('PATH', '')}"
    res = subprocess.run(
        ["npx", "remotion", "versions"],
        cwd=str(ROOT / "renderer"),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"remotion versions failed: {res.stdout}\n{res.stderr}"
    assert "4.0." in res.stdout


def test_bangla_fonts_and_yt_dlp_available():
    res_font = subprocess.run(["fc-list", ":lang=bn"], capture_output=True, text=True, check=True)
    assert "Noto" in res_font.stdout

    res_yt = subprocess.run([str(VENV_BIN / "yt-dlp"), "--version"], capture_output=True, text=True, check=True)
    assert res_yt.stdout.strip()
