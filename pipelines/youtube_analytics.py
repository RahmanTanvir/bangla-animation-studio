#!/usr/bin/env python3
"""YouTube Analytics API v2 collector and evidence-based continuous improvement engine.

Pulls performance metrics for published episodes into SQLite `channel_analytics`,
evaluates CTR / retention / subscriber conversion benchmarks, proposes targeted
experiments in `experiments`, and writes `analytics/continuous_improvement_report.md`.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import sys
from typing import Any

from pipelines.db_init import ensure_studio_db

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "db" / "studio.db"
DEFAULT_REPORT = ROOT / "analytics" / "continuous_improvement_report.md"


def record_analytics_snapshot(db_path: Path, snapshot: dict) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO channel_analytics
            (episode_id, hours_since_publish, views, impressions, ctr_percent,
             avg_view_duration_sec, avg_percent_viewed, likes, comments,
             subscribers_gained, estimated_revenue_usd)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                snapshot["episode_id"],
                int(snapshot.get("hours_since_publish", 24)),
                int(snapshot.get("views", 0)),
                int(snapshot.get("impressions", 0)),
                snapshot.get("ctr_percent"),
                snapshot.get("avg_view_duration_sec"),
                snapshot.get("avg_percent_viewed"),
                int(snapshot.get("likes", 0)),
                int(snapshot.get("comments", 0)),
                int(snapshot.get("subscribers_gained", 0)),
                snapshot.get("estimated_revenue_usd"),
            ),
        )
        conn.commit()


def fetch_youtube_analytics_for_published(
    db_path: Path,
    analytics_service: Any | None = None,
) -> list[dict]:
    ensure_studio_db(db_path)
    """Query YouTube Analytics API v2 for all episodes with a youtube_video_id."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        published = conn.execute(
            "SELECT episode_id, youtube_video_id, updated_at FROM episodes WHERE youtube_video_id IS NOT NULL"
        ).fetchall()

    if not published:
        return []

    service = analytics_service
    if service is None:
        from googleapiclient.discovery import build
        from pipelines.youtube_auth import load_youtube_credentials

        creds = load_youtube_credentials(allow_refresh=True)
        service = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)

    end_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    start_date = (datetime.now(timezone.utc) - timedelta(days=28)).strftime("%Y-%m-%d")

    snapshots = []
    for ep in published:
        vid = ep["youtube_video_id"]
        resp = (
            service.reports()
            .query(
                ids="channel==MINE",
                startDate=start_date,
                endDate=end_date,
                metrics="views,averageViewDuration,averageViewPercentage,likes,comments,subscribersGained",
                filters=f"video=={vid}",
            )
            .execute()
        )
        rows = resp.get("rows", [])
        if not rows:
            continue
        views, avg_dur, avg_pct, likes, comments, subs = rows[0]
        snap = {
            "episode_id": ep["episode_id"],
            "hours_since_publish": 24,
            "views": int(views),
            "impressions": 0,
            "ctr_percent": None,
            "avg_view_duration_sec": float(avg_dur),
            "avg_percent_viewed": float(avg_pct),
            "likes": int(likes),
            "comments": int(comments),
            "subscribers_gained": int(subs),
            "estimated_revenue_usd": None,
        }
        record_analytics_snapshot(db_path, snap)
        snapshots.append(snap)

    return snapshots


def generate_improvement_recommendations(db_path: Path, report_path: Path = DEFAULT_REPORT) -> dict:
    ensure_studio_db(db_path)
    """Analyze latest snapshots and produce concrete creative/production recommendations."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT a.*, e.title_bn, e.actual_duration_sec
            FROM channel_analytics a
            JOIN episodes e ON e.episode_id = a.episode_id
            ORDER BY a.recorded_at DESC
            LIMIT 20
            """
        ).fetchall()

    recommendations: list[dict] = []
    for r in rows:
        ep_id = r["episode_id"]
        ctr = r["ctr_percent"]
        avg_pct = r["avg_percent_viewed"]
        views = r["views"] or 0
        subs = r["subscribers_gained"] or 0

        if ctr is not None and ctr < 4.5:
            recommendations.append(
                {
                    "episode_id": ep_id,
                    "variable": "THUMBNAIL_CONTRAST",
                    "finding": f"CTR is {ctr:.1f}% (below 4.5% target).",
                    "action": "Increase character facial emotion close-up and shorten Bangla thumbnail hook to <= 4 bold words.",
                }
            )
        if avg_pct is not None and avg_pct < 40.0:
            recommendations.append(
                {
                    "episode_id": ep_id,
                    "variable": "HOOK_STYLE",
                    "finding": f"Average percentage viewed is {avg_pct:.1f}% (below 40% target).",
                    "action": "Tighten first 20s cold hook, raise conflict earlier in Scene 1, and add a sharper mid-episode reveal at 50%.",
                }
            )
        if views >= 500 and (subs / max(views, 1)) >= 0.015:
            recommendations.append(
                {
                    "episode_id": ep_id,
                    "variable": "CLIFFHANGER_SERIALIZATION",
                    "finding": f"Strong subscriber conversion ({subs}/{views} = {100*subs/views:.2f}%).",
                    "action": "Prioritize Part 2 continuation within 24 hours keeping the exact cliffhanger reveal structure.",
                }
            )

    # Record proposed experiments cleanly without duplicating identical open hypotheses
    with sqlite3.connect(db_path) as conn:
        for rec in recommendations:
            existing = conn.execute(
                "SELECT 1 FROM experiments WHERE control_episode_id = ? AND variable_tested = ?",
                (rec["episode_id"], rec["variable"]),
            ).fetchone()
            if not existing:
                conn.execute(
                    """
                    INSERT INTO experiments (hypothesis, variable_tested, control_episode_id, decision)
                    VALUES (?, ?, ?, 'PROPOSED')
                    """,
                    (rec["action"], rec["variable"], rec["episode_id"]),
                )
        conn.commit()

    report_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Studio Continuous Improvement Report",
        f"_Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}_",
        "",
        f"Analyzed **{len(rows)}** recent analytics snapshot(s).",
        "",
    ]
    if not recommendations:
        lines.append("- No threshold alerts triggered yet (or no published episodes with analytics snapshots).")
    else:
        lines.append("## Evidence-Based Recommendations")
        for rec in recommendations:
            lines.append(f"- **{rec['episode_id']} ({rec['variable']}):** {rec['finding']} -> {rec['action']}")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "snapshots_analyzed": len(rows),
        "recommendations_count": len(recommendations),
        "recommendations": recommendations,
        "report_path": str(report_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="YouTube Analytics ingestion & continuous improvement runner")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--fetch", action="store_true", help="Fetch live YouTube Analytics API v2 metrics")
    args = parser.parse_args(argv)

    fetched = fetch_youtube_analytics_for_published(args.db) if args.fetch else []
    summary = generate_improvement_recommendations(args.db, args.report)
    summary["fetched_snapshots"] = len(fetched)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
