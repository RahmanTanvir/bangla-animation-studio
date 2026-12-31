#!/usr/bin/env python3
"""Cryptographic human-approval gate tied to exact final video, thumbnail, and metadata hashes."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import sqlite3


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class ApprovalStatus:
    approved: bool
    reason: str
    video_sha256: str
    thumbnail_sha256: str
    metadata_sha256: str


def verify_publish_approval(
    db_path: Path,
    episode_id: str,
    video_path: Path,
    thumbnail_path: Path,
    metadata_path: Path,
) -> ApprovalStatus:
    v_hash = sha256_file(video_path)
    t_hash = sha256_file(thumbnail_path)
    m_hash = sha256_file(metadata_path)

    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            """
            SELECT decision, video_sha256, thumbnail_sha256, metadata_sha256
            FROM approvals
            WHERE episode_id = ?
            ORDER BY approval_id DESC
            LIMIT 1
            """,
            (episode_id,),
        ).fetchone()

    if not row:
        return ApprovalStatus(False, "No approval record found", v_hash, t_hash, m_hash)

    decision, rec_v, rec_t, rec_m = row
    if decision != "APPROVED":
        return ApprovalStatus(False, f"Latest approval status is {decision}", v_hash, t_hash, m_hash)

    if (v_hash, t_hash, m_hash) != (rec_v, rec_t, rec_m):
        return ApprovalStatus(
            False,
            "Artifact hash mismatch: file changed after approval; re-approval required",
            v_hash,
            t_hash,
            m_hash,
        )

    return ApprovalStatus(True, "Verified exact-hash approval", v_hash, t_hash, m_hash)
