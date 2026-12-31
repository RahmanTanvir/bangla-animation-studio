from pathlib import Path
import subprocess
import tempfile

from pipelines.audio_master import extract_visemes, master_audio_lufs, probe_media
from pipelines.qa_validator import evaluate_audio_and_visemes, validate_manifest
from pipelines.skill_registry import validate_all_skills


def test_all_25_studio_skills_valid():
    registry, errors = validate_all_skills()
    assert not errors, f"Skill validation errors: {errors}"
    assert len(registry) == 25, f"Expected 25 studio skills, found {len(registry)}"


def test_audio_master_and_qa_gate_end_to_end():
    """Verify Bangla speech -> Rhubarb visemes -> -14 LUFS mastering -> QA gate PASS."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        raw_wav = tmp_dir / "line_01_raw.wav"
        mastered_wav = tmp_dir / "line_01_master.wav"
        viseme_json = tmp_dir / "line_01_visemes.json"

        subprocess.run(
            ["espeak-ng", "-v", "bn", "বাবা, একটু বস না, চা-টা ঠান্ডা হয়ে গেল।", "-w", str(raw_wav)],
            capture_output=True,
            check=True,
        )

        visemes = extract_visemes(raw_wav, viseme_json)
        lufs_stats = master_audio_lufs(raw_wav, mastered_wav)
        probe = probe_media(mastered_wav)

        assert float(probe["format"]["duration"]) > 1.0
        qa = evaluate_audio_and_visemes(lufs_stats, visemes)
        assert qa.passed, f"QA gate failed: {qa.errors} (stats={lufs_stats})"


def test_manifest_validator_accepts_valid_and_rejects_invalid():
    valid_manifest = {
        "episode_id": "ep_0001_pilot",
        "title_bn": "শেষ বিকেলের ডাক",
        "language": "bn-BD",
        "resolution": {"width": 1920, "height": 1080},
        "fps": 24,
        "characters": [
            {
                "id": "amma",
                "name_bn": "আম্মা",
                "rig_asset_id": "rig_amma_v1",
                "voice_profile": {"provider": "gemini-tts", "voice_id": "bn-BD-warm-female"},
            }
        ],
        "scenes": [
            {
                "scene_id": "sc_01",
                "environment_asset_id": "env_veranda_monsoon",
                "time_of_day": "rainy",
                "camera": {"shot_type": "medium", "movement": "slow_zoom_in"},
                "dialogue": [
                    {
                        "line_id": "l_01",
                        "speaker_id": "amma",
                        "text_bn": "বাবা, একটু বস না, চা-টা ঠান্ডা হয়ে গেল।",
                        "emotion": "warm",
                    }
                ],
                "transition_out": "crossfade",
            }
        ],
        "audio_master": {"target_lufs": -14.0, "true_peak_db": -1.0},
        "compliance": {
            "original_ip_verified": True,
            "synthetic_content_disclosure": True,
            "human_approval_required": True,
        },
    }
    assert validate_manifest(valid_manifest) == []

    broken = dict(valid_manifest)
    broken["compliance"] = {
        "original_ip_verified": True,
        "synthetic_content_disclosure": True,
        "human_approval_required": False,
    }
    errs = validate_manifest(broken)
    assert errs, "Validator must reject human_approval_required=False"
