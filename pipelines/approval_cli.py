#!/usr/bin/env python3
"""Human-in-the-loop CLI for inspecting, approving, rejecting, or revoking episodes.

Every approval is cryptographically bound to the exact SHA-256 hashes of the
final video, thumbnail, and metadata JSON on disk.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sqlite3
import sys

from pipelines.approval_gate import sha256_file, verify_publish_approval

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "db" / "studio.db"


def _resolve_metadata_path(episode_id: str, metadata_path: Path | None = None) -> Path:
    if metadata_path is not None:
        return metadata_path
    return ROOT / "qa" / f"{episode_id}_metadata.json"


def list_pending(db_path: Path = DEFAULT_DB) -> list[dict]:
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT episode_id, title_bn, status, actual_duration_sec,
                   final_video_path, final_video_sha256,
                   thumbnail_path, thumbnail_sha256, metadata_sha256, updated_at
            FROM episodes
            WHERE status IN ('AWAITING_APPROVAL', 'APPROVED', 'QA_PENDING')
            ORDER BY updated_at DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def inspect_episode(db_path: Path, episode_id: str, metadata_path: Path | None = None) -> dict:
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        ep = conn.execute("SELECT * FROM episodes WHERE episode_id = ?", (episode_id,)).fetchone()
        if not ep:
            raise KeyError(f"Episode not found: {episode_id}")
        latest = conn.execute(
            """
            SELECT decision, reviewer, comments, decided_at, video_sha256, thumbnail_sha256, metadata_sha256
            FROM approvals WHERE episode_id = ?
            ORDER BY approval_id DESC LIMIT 1
            """,
            (episode_id,),
        ).fetchone()

    v_path = Path(ep["final_video_path"])
    t_path = Path(ep["thumbnail_path"])
    m_path = _resolve_metadata_path(episode_id, metadata_path)

    live_v = sha256_file(v_path) if v_path.exists() else None
    live_t = sha256_file(t_path) if t_path.exists() else None
    live_m = sha256_file(m_path) if m_path.exists() else None

    gate = (
        verify_publish_approval(db_path, episode_id, v_path, t_path, m_path)
        if (live_v and live_t and live_m)
        else None
    )

    return {
        "episode_id": episode_id,
        "title_bn": ep["title_bn"],
        "status": ep["status"],
        "duration_sec": ep["actual_duration_sec"],
        "files_present": {"video": bool(live_v), "thumbnail": bool(live_t), "metadata": bool(live_m)},
        "live_sha256": {"video": live_v, "thumbnail": live_t, "metadata": live_m},
        "latest_approval": dict(latest) if latest else None,
        "publish_gate_approved": bool(gate and gate.approved),
        "publish_gate_reason": gate.reason if gate else "Missing one or more deliverable files on disk",
    }


def record_decision(
    db_path: Path,
    episode_id: str,
    decision: str,
    reviewer: str = "owner",
    comments: str = "",
    expected_video_sha_prefix: str | None = None,
    metadata_path: Path | None = None,
) -> dict:
    if decision not in {"APPROVED", "REJECTED", "REVOKED"}:
        raise ValueError(f"Unsupported decision: {decision}")

    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        ep = conn.execute("SELECT * FROM episodes WHERE episode_id = ?", (episode_id,)).fetchone()
        if not ep:
            raise KeyError(f"Episode not found: {episode_id}")

        v_path = Path(ep["final_video_path"])
        t_path = Path(ep["thumbnail_path"])
        m_path = _resolve_metadata_path(episode_id, metadata_path)

        for label, path in [("video", v_path), ("thumbnail", t_path), ("metadata", m_path)]:
            if not path.exists():
                raise FileNotFoundError(f"Cannot {decision.lower()} episode: missing {label} file at {path}")

        v_hash = sha256_file(v_path)
        t_hash = sha256_file(t_path)
        m_hash = sha256_file(m_path)

        if decision == "APPROVED":
            if not expected_video_sha_prefix or len(expected_video_sha_prefix.strip()) < 8:
                raise ValueError(
                    "Explicit approval requires --video-sha with at least the first 8 hex chars of the exact video SHA-256."
                )
            if not v_hash.startswith(expected_video_sha_prefix.strip().lower()):
                raise ValueError(
                    f"Video SHA-256 mismatch! Provided prefix '{expected_video_sha_prefix}' "
                    f"does not match live file hash '{v_hash[:16]}...'."
                )

        conn.execute(
            """
            INSERT INTO approvals
            (episode_id, video_sha256, thumbnail_sha256, metadata_sha256, decision, reviewer, comments, decided_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            (episode_id, v_hash, t_hash, m_hash, decision, reviewer, comments),
        )

        new_status = "APPROVED" if decision == "APPROVED" else "AWAITING_APPROVAL"
        conn.execute(
            """
            UPDATE episodes
            SET status = ?, final_video_sha256 = ?, thumbnail_sha256 = ?, metadata_sha256 = ?,
                updated_at = datetime('now')
            WHERE episode_id = ?
            """,
            (new_status, v_hash, t_hash, m_hash, episode_id),
        )
        conn.commit()

    gate = verify_publish_approval(db_path, episode_id, v_path, t_path, m_path)
    return {
        "episode_id": episode_id,
        "decision": decision,
        "episode_status": new_status,
        "reviewer": reviewer,
        "video_sha256": v_hash,
        "thumbnail_sha256": t_hash,
        "metadata_sha256": m_hash,
        "publish_gate_approved": gate.approved,
        "publish_gate_reason": gate.reason,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Studio Human Approval CLI (Exact-Hash Locked)")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="Path to studio.db")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-pending", help="List episodes awaiting approval or approved")

    p_inspect = sub.add_parser("inspect", help="Inspect exact SHA-256 hashes & gate status for an episode")
    p_inspect.add_argument("episode_id")
    p_inspect.add_argument("--metadata", type=Path, default=None)

    p_approve = sub.add_parser("approve", help="Explicitly approve exact video/thumbnail/metadata hashes")
    p_approve.add_argument("episode_id")
    p_approve.add_argument("--video-sha", required=True, help="First 8+ hex chars (or full) SHA-256 of video")
    p_approve.add_argument("--reviewer", default="owner")
    p_approve.add_argument("--comment", default="Approved exact final video for YouTube upload")
    p_approve.add_argument("--metadata", type=Path, default=None)

    p_reject = sub.add_parser("reject", help="Reject an episode and keep publish gate blocked")
    p_reject.add_argument("episode_id")
    p_reject.add_argument("--reason", required=True)
    p_reject.add_argument("--reviewer", default="owner")
    p_reject.add_argument("--metadata", type=Path, default=None)

    p_revoke = sub.add_parser("revoke", help="Revoke a previous approval immediately")
    p_revoke.add_argument("episode_id")
    p_revoke.add_argument("--reason", required=True)
    p_revoke.add_argument("--reviewer", default="owner")
    p_revoke.add_argument("--metadata", type=Path, default=None)

    args = parser.parse_args(argv)
    if args.cmd == "list-pending":
        print(json.dumps(list_pending(args.db), ensure_ascii=False, indent=2))
    elif args.cmd == "inspect":
        print(json.dumps(inspect_episode(args.db, args.episode_id, args.metadata), ensure_ascii=False, indent=2))
    elif args.cmd == "approve":
        res = record_decision(
            args.db,
            args.episode_id,
            "APPROVED",
            reviewer=args.reviewer,
            comments=args.comment,
            expected_video_sha_prefix=args.video_sha,
            metadata_path=args.metadata,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "reject":
        res = record_decision(
            args.db, args.episode_id, "REJECTED", reviewer=args.reviewer, comments=args.reason, metadata_path=args.metadata
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.cmd == "revoke":
        res = record_decision(
            args.db, args.episode_id, "REVOKED", reviewer=args.reviewer, comments=args.reason, metadata_path=args.metadata
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
