#!/usr/bin/env python3
"""Automated QA gate validator for episode manifests, audio loudness, and viseme integrity."""
from dataclasses import dataclass
import json
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schemas" / "episode_manifest.schema.json"


@dataclass
class QAResult:
    passed: bool
    checks: dict[str, bool]
    errors: list[str]


def validate_manifest(manifest_data: dict) -> list[str]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    return [f"{list(e.path)}: {e.message}" for e in validator.iter_errors(manifest_data)]


def evaluate_audio_and_visemes(
    lufs_stats: dict,
    viseme_data: dict,
    min_lufs: float = -16.0,
    max_lufs: float = -12.0,
    max_true_peak: float = -0.5,
) -> QAResult:
    errors: list[str] = []
    checks: dict[str, bool] = {}

    out_i = float(lufs_stats.get("output_i", -99.0))
    out_tp = float(lufs_stats.get("output_tp", 0.0))
    lufs_ok = min_lufs <= out_i <= max_lufs
    peak_ok = out_tp <= max_true_peak
    checks["loudness_in_range"] = lufs_ok
    checks["true_peak_safe"] = peak_ok
    if not lufs_ok:
        errors.append(f"Integrated loudness {out_i:.2f} LUFS outside [{min_lufs}, {max_lufs}]")
    if not peak_ok:
        errors.append(f"True peak {out_tp:.2f} dBTP exceeds {max_true_peak} dBTP")

    cues = viseme_data.get("mouthCues", [])
    duration = float(viseme_data.get("metadata", {}).get("duration", 0.0))
    viseme_ok = len(cues) >= 3 and duration > 0.5
    checks["visemes_populated"] = viseme_ok
    if not viseme_ok:
        errors.append(f"Insufficient visemes ({len(cues)}) or duration ({duration:.2f}s)")

    return QAResult(passed=all(checks.values()), checks=checks, errors=errors)
