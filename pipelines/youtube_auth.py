#!/usr/bin/env python3
"""OAuth 2.0 credential manager for YouTube Data API v3 and YouTube Analytics API v2.

Supports:
  1. Cloud / GitHub Actions headless mode via YOUTUBE_TOKEN_JSON secret env var.
  2. Local token file at YOUTUBE_TOKEN_PATH (default: secrets/youtube_token.json).
  3. One-time interactive browser consent setup via `python pipelines/youtube_auth.py --init`.
Never prints or logs raw access tokens, refresh tokens, or client secrets.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

ROOT = Path(__file__).resolve().parent.parent


def load_youtube_credentials(
    token_path: Path | None = None,
    allow_refresh: bool = True,
) -> Credentials:
    """Load OAuth credentials from YOUTUBE_TOKEN_JSON env var or local token file."""
    env_json = os.environ.get("YOUTUBE_TOKEN_JSON", "").strip()
    resolved_token_path = token_path or Path(
        os.environ.get("YOUTUBE_TOKEN_PATH", str(ROOT / "secrets" / "youtube_token.json"))
    )

    creds: Credentials | None = None
    if env_json:
        info = json.loads(env_json)
        creds = Credentials.from_authorized_user_info(info, scopes=SCOPES)
    elif resolved_token_path.exists():
        creds = Credentials.from_authorized_user_file(str(resolved_token_path), scopes=SCOPES)
    else:
        raise FileNotFoundError(
            "YouTube OAuth token not found. Provide YOUTUBE_TOKEN_JSON secret or run "
            "`python pipelines/youtube_auth.py --init` locally once."
        )

    if allow_refresh and creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        if not env_json and resolved_token_path.parent.exists():
            resolved_token_path.write_text(creds.to_json(), encoding="utf-8")

    if not creds or not creds.valid:
        raise RuntimeError("YouTube OAuth credentials are invalid or expired without a refresh token.")

    return creds


def run_interactive_oauth_setup(client_secrets_path: Path, token_output_path: Path) -> None:
    if not client_secrets_path.exists():
        raise FileNotFoundError(
            f"Missing Google OAuth Desktop client secret JSON at {client_secrets_path}. "
            "Download it from Google Cloud Console (APIs & Services -> Credentials -> OAuth 2.0 Client ID)."
        )
    flow = InstalledAppFlow.from_client_secrets_file(str(client_secrets_path), SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    token_output_path.parent.mkdir(parents=True, exist_ok=True)
    token_output_path.write_text(creds.to_json(), encoding="utf-8")
    os.chmod(token_output_path, 0o600)
    print(f"OAuth token saved securely to {token_output_path} (permissions 0600).")
    print("For GitHub Actions cloud publishing, copy this file's contents into GitHub Secret YOUTUBE_TOKEN_JSON.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="YouTube OAuth 2.0 setup and verification")
    parser.add_argument("--init", action="store_true", help="Run one-time interactive OAuth consent flow")
    parser.add_argument("--check", action="store_true", help="Verify OAuth credentials without exposing secrets")
    parser.add_argument(
        "--client-secrets",
        type=Path,
        default=Path(os.environ.get("YOUTUBE_CLIENT_SECRETS_PATH", str(ROOT / "secrets" / "youtube_client_secret.json"))),
    )
    parser.add_argument(
        "--token-path",
        type=Path,
        default=Path(os.environ.get("YOUTUBE_TOKEN_PATH", str(ROOT / "secrets" / "youtube_token.json"))),
    )
    args = parser.parse_args(argv)

    if args.init:
        run_interactive_oauth_setup(args.client_secrets, args.token_path)
        return 0

    if args.check:
        try:
            creds = load_youtube_credentials(args.token_path, allow_refresh=True)
            print(json.dumps({"oauth_ready": True, "valid": creds.valid, "scopes": list(creds.scopes or [])}, indent=2))
            return 0
        except Exception as exc:
            print(json.dumps({"oauth_ready": False, "error": str(exc)}, indent=2))
            return 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
