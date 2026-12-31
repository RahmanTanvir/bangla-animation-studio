#!/usr/bin/env python3
"""YouTube Data API v3 Publisher with mandatory exact-hash human approval & quota guardrails.

Hard invariants:
  1. Public/Unlisted publishing (`publish_approved_episode`) NEVER uploads unless
     verify_publish_approval() returns approved=True for exact SHA-256 hashes.
  2. Private review upload (`upload_private_review_draft`) is strictly hardcoded to
     privacyStatus='private' (invisible to viewers) so the owner can watch on mobile
     YouTube Studio and flip to Public manually.
  3. Never exceeds the free YouTube Data API v3 daily quota (10,000 units/day).
  4. Never enables paid billing (enforced via config.secrets_loader.load_settings()).
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys
from typing import Any

from config.secrets_loader import load_settings
from pipelines.approval_gate import sha256_file, verify_publish_approval

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "db" / "studio.db"

YOUTUBE_DAILY_QUOTA_LIMIT = 10_000
VIDEO_INSERT_QUOTA_COST = 1_600
THUMBNAIL_SET_QUOTA_COST = 50
UPLOAD_TOTAL_QUOTA_COST = VIDEO_INSERT_QUOTA_COST + THUMBNAIL_SET_QUOTA_COST


def get_today_youtube_quota_used(db_path: Path) -> int:
    today_prefix = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT COALESCE(SUM(units), 0)
            FROM cost_ledger
            WHERE provider = 'youtube_data_api'
              AND recorded_at LIKE ?
            """,
            (f"{today_prefix}%",),
        ).fetchone()
    return int(row[0] or 0)


def build_youtube_insert_body(metadata: dict, privacy_status: str = "private") -> dict:
    if privacy_status not in {"private", "unlisted", "public"}:
        raise ValueError(f"Invalid privacy_status: {privacy_status}")
    return {
        "snippet": {
            "title": metadata["title_bn"][:100],
            "description": metadata["description_bn"],
            "tags": metadata.get("tags", []),
            "categoryId": str(metadata.get("category_id", "24")),  # 24 = Entertainment
            "defaultLanguage": "bn",
            "defaultAudioLanguage": "bn-BD",
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": bool(metadata.get("made_for_kids", False)),
            "containsSyntheticMedia": True,
        },
    }


def _execute_resumable_upload(
    video_path: Path,
    thumb_path: Path,
    body: dict,
    youtube_service: Any | None = None,
) -> str:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from pipelines.youtube_auth import load_youtube_credentials

    service = youtube_service
    if service is None:
        creds = load_youtube_credentials(allow_refresh=True)
        service = build("youtube", "v3", credentials=creds, cache_discovery=False)

    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    request = service.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        _, response = request.next_chunk()

    youtube_video_id = response["id"]
    thumb_media = MediaFileUpload(str(thumb_path), mimetype="image/png")
    service.thumbnails().set(videoId=youtube_video_id, media_body=thumb_media).execute()
    return youtube_video_id


def upload_private_review_draft(
    db_path: Path,
    episode_id: str,
    metadata_path: Path | None = None,
    dry_run: bool = False,
    youtube_service: Any | None = None,
) -> dict:
    """Upload a QA-passed episode strictly as PRIVATE for owner review in YouTube Studio.

    Hardcoded to privacyStatus='private' — can NEVER publish publicly.
    """
    settings = load_settings()
    if settings.allow_paid_billing or settings.max_daily_spend_usd > 0.0:
        raise RuntimeError("BUDGET VIOLATION: Paid billing must remain disabled ($0.00).")

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        ep = conn.execute("SELECT * FROM episodes WHERE episode_id = ?", (episode_id,)).fetchone()
    if not ep:
        raise KeyError(f"Episode not found: {episode_id}")

    video_path = Path(ep["final_video_path"])
    thumb_path = Path(ep["thumbnail_path"])
    meta_path = metadata_path or (ROOT / "qa" / f"{episode_id}_metadata.json")
    for label, path in [("video", video_path), ("thumbnail", thumb_path), ("metadata", meta_path)]:
        if not path.exists():
            raise FileNotFoundError(f"Missing {label} file: {path}")

    quota_used = get_today_youtube_quota_used(db_path)
    if quota_used + UPLOAD_TOTAL_QUOTA_COST > YOUTUBE_DAILY_QUOTA_LIMIT:
        raise RuntimeError(
            f"YouTube Data API daily quota guard tripped: {quota_used} + {UPLOAD_TOTAL_QUOTA_COST} > {YOUTUBE_DAILY_QUOTA_LIMIT}"
        )

    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    # Strictly hardcoded to 'private' — never public or unlisted!
    body = build_youtube_insert_body(metadata, privacy_status="private")
    assert body["status"]["privacyStatus"] == "private"

    v_sha = sha256_file(video_path)
    if dry_run:
        return {
            "mode": "PRIVATE_DRAFT_DRY_RUN",
            "episode_id": episode_id,
            "privacy_status": "private",
            "video_sha256": v_sha,
            "quota_cost_planned": UPLOAD_TOTAL_QUOTA_COST,
            "incremental_cost_usd": 0.0,
        }

    youtube_video_id = _execute_resumable_upload(video_path, thumb_path, body, youtube_service=youtube_service)

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            UPDATE episodes
            SET status = 'AWAITING_APPROVAL', youtube_video_id = ?, updated_at = datetime('now')
            WHERE episode_id = ?
            """,
            (youtube_video_id, episode_id),
        )
        conn.execute(
            """
            INSERT INTO cost_ledger
            (episode_id, provider, service, units, unit_type, estimated_cost_usd, quota_bucket)
            VALUES (?, 'youtube_data_api', 'private_draft_upload+thumbnail', ?, 'quota_units', 0.0, 'YOUTUBE_DATA_API_FREE_10K')
            """,
            (episode_id, UPLOAD_TOTAL_QUOTA_COST),
        )
        conn.commit()

    return {
        "mode": "PRIVATE_REVIEW_UPLOADED",
        "episode_id": episode_id,
        "youtube_video_id": youtube_video_id,
        "youtube_private_url": f"https://youtu.be/{youtube_video_id}",
        "studio_edit_url": f"https://studio.youtube.com/video/{youtube_video_id}/edit",
        "privacy_status": "private",
        "video_sha256": v_sha,
        "quota_units_spent": UPLOAD_TOTAL_QUOTA_COST,
        "incremental_cost_usd": 0.0,
    }


def publish_approved_episode(
    db_path: Path,
    episode_id: str,
    privacy_status: str = "private",
    metadata_path: Path | None = None,
    dry_run: bool = False,
    youtube_service: Any | None = None,
) -> dict:
    # 1. Enforce studio budget & security guardrails
    settings = load_settings()
    if not settings.require_exact_hash_approval:
        raise PermissionError("SECURITY VIOLATION: Exact-hash approval gate must remain enabled.")

    # 2. Load episode record
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        ep = conn.execute("SELECT * FROM episodes WHERE episode_id = ?", (episode_id,)).fetchone()
    if not ep:
        raise KeyError(f"Episode not found: {episode_id}")

    video_path = Path(ep["final_video_path"])
    thumb_path = Path(ep["thumbnail_path"])
    meta_path = metadata_path or (ROOT / "qa" / f"{episode_id}_metadata.json")

    for label, path in [("video", video_path), ("thumbnail", thumb_path), ("metadata", meta_path)]:
        if not path.exists():
            raise FileNotFoundError(f"Missing {label} file: {path}")

    # 3. Cryptographic exact-hash human approval verification
    gate = verify_publish_approval(db_path, episode_id, video_path, thumb_path, meta_path)
    if not gate.approved:
        raise PermissionError(f"PUBLISH BLOCKED for {episode_id}: {gate.reason}")

    # 4. Free YouTube Data API v3 daily quota guard
    quota_used = get_today_youtube_quota_used(db_path)
    if quota_used + UPLOAD_TOTAL_QUOTA_COST > YOUTUBE_DAILY_QUOTA_LIMIT:
        raise RuntimeError(
            f"YouTube Data API daily quota guard tripped: {quota_used} + {UPLOAD_TOTAL_QUOTA_COST} > {YOUTUBE_DAILY_QUOTA_LIMIT}"
        )

    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    body = build_youtube_insert_body(metadata, privacy_status=privacy_status)

    if dry_run:
        return {
            "mode": "DRY_RUN",
            "episode_id": episode_id,
            "approval_verified": True,
            "video_sha256": gate.video_sha256,
            "thumbnail_sha256": gate.thumbnail_sha256,
            "metadata_sha256": gate.metadata_sha256,
            "quota_used_before": quota_used,
            "quota_cost_planned": UPLOAD_TOTAL_QUOTA_COST,
            "privacy_status": privacy_status,
            "request_body": body,
            "incremental_cost_usd": 0.0,
        }

    # 5. Live resumable upload via Google YouTube Data API v3
    youtube_video_id = _execute_resumable_upload(video_path, thumb_path, body, youtube_service=youtube_service)

    # 6. Record published state and $0 free-tier quota ledger entry
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            UPDATE episodes
            SET status = 'PUBLISHED', youtube_video_id = ?, updated_at = datetime('now')
            WHERE episode_id = ?
            """,
            (youtube_video_id, episode_id),
        )
        conn.execute(
            """
            INSERT INTO cost_ledger
            (episode_id, provider, service, units, unit_type, estimated_cost_usd, quota_bucket)
            VALUES (?, 'youtube_data_api', 'videos.insert+thumbnails.set', ?, 'quota_units', 0.0, 'YOUTUBE_DATA_API_FREE_10K')
            """,
            (episode_id, UPLOAD_TOTAL_QUOTA_COST),
        )
        conn.commit()

    return {
        "mode": "PUBLISHED",
        "episode_id": episode_id,
        "youtube_video_id": youtube_video_id,
        "youtube_url": f"https://www.youtube.com/watch?v={youtube_video_id}",
        "privacy_status": privacy_status,
        "video_sha256": gate.video_sha256,
        "quota_units_spent": UPLOAD_TOTAL_QUOTA_COST,
        "incremental_cost_usd": 0.0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publish an exact-hash approved episode to YouTube")
    parser.add_argument("episode_id")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--metadata", type=Path, default=None)
    parser.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    parser.add_argument("--private-draft", action="store_true", help="Upload strictly as PRIVATE for owner review")
    parser.add_argument("--dry-run", action="store_true", help="Validate all gates and payload without uploading")
    args = parser.parse_args(argv)

    if args.private_draft:
        result = upload_private_review_draft(
            db_path=args.db,
            episode_id=args.episode_id,
            metadata_path=args.metadata,
            dry_run=args.dry_run,
        )
    else:
        result = publish_approved_episode(
            db_path=args.db,
            episode_id=args.episode_id,
            privacy_status=args.privacy,
            metadata_path=args.metadata,
            dry_run=args.dry_run,
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
