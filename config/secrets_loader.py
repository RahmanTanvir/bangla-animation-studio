#!/usr/bin/env python3
"""Secure configuration and guardrail loader (never logs secret values)."""
from dataclasses import dataclass
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class StudioSettings:
    allow_paid_billing: bool
    max_daily_spend_usd: float
    require_exact_hash_approval: bool
    has_gemini_api_key: bool
    has_youtube_oauth: bool


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_settings(config_path: Path | None = None) -> StudioSettings:
    cfg_file = config_path or (ROOT / "config" / "studio.config.json")
    if not cfg_file.exists():
        cfg_file = ROOT / "config" / "studio.config.example.json"
    cfg = json.loads(cfg_file.read_text(encoding="utf-8"))

    allow_paid = _parse_bool(
        os.environ.get("STUDIO_ALLOW_PAID_BILLING"),
        bool(cfg["budget_guardrails"].get("allow_paid_api_fallback", False)),
    )
    max_spend = float(
        os.environ.get(
            "STUDIO_MAX_DAILY_SPEND_USD",
            cfg["budget_guardrails"].get("max_additional_spend_usd_per_day", 0.0),
        )
    )
    require_approval = _parse_bool(
        os.environ.get("STUDIO_REQUIRE_EXACT_HASH_APPROVAL"),
        bool(cfg["publishing"].get("require_exact_hash_approval", True)),
    )

    if not require_approval:
        raise RuntimeError("SECURITY VIOLATION: Human approval gate cannot be disabled.")
    if not allow_paid and max_spend > 0.0:
        raise RuntimeError("BUDGET VIOLATION: Paid billing is disabled; max_daily_spend_usd must be 0.0.")

    yt_token = Path(os.environ.get("YOUTUBE_TOKEN_PATH", "secrets/youtube_token.json"))
    return StudioSettings(
        allow_paid_billing=allow_paid,
        max_daily_spend_usd=max_spend,
        require_exact_hash_approval=require_approval,
        has_gemini_api_key=bool(os.environ.get("GEMINI_API_KEY", "").strip()),
        has_youtube_oauth=yt_token.exists(),
    )
