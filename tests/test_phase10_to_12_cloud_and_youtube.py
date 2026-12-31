"""End-to-end verification tests for Phases 10-12:
- Human approval CLI (exact-hash lock, tamper detection, revoke/reject)
- YouTube Data API v3 publisher (approval gate, dry-run, resumable upload mock, quota guard)
- YouTube Analytics API v2 collector & continuous improvement engine
- Cloud orchestrator (stage checkpoints, retry recovery, approval Markdown)
- GitHub Actions workflow YAML & guardrail validation
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sqlite3

import pytest
import yaml

from pipelines.approval_cli import inspect_episode, record_decision
from pipelines.approval_gate import sha256_file
from pipelines.db_init import ensure_studio_db
from pipelines.cloud_orchestrator import (
    CheckpointStore,
    generate_approval_request_markdown,
    run_preflight_checks,
    run_stage_with_retry,
)
from pipelines.youtube_analytics import (
    fetch_youtube_analytics_for_published,
    generate_improvement_recommendations,
    record_analytics_snapshot,
)
from pipelines.youtube_publisher import (
    UPLOAD_TOTAL_QUOTA_COST,
    YOUTUBE_DAILY_QUOTA_LIMIT,
    publish_approved_episode,
)

ROOT = Path(__file__).resolve().parent.parent


def _init_temp_studio_db(tmp_path: Path) -> tuple[Path, Path, Path, Path, str]:
    db_path = tmp_path / "studio.db"
    ensure_studio_db(db_path)

    ep_id = "ep_test_9001"
    v_path = tmp_path / f"{ep_id}.mp4"
    t_path = tmp_path / f"{ep_id}_thumb.png"
    m_path = tmp_path / f"{ep_id}_metadata.json"

    v_path.write_bytes(b"FAKE_MP4_VIDEO_PAYLOAD_V1")
    t_path.write_bytes(b"FAKE_PNG_THUMBNAIL_V1")
    m_path.write_text(
        json.dumps(
            {
                "episode_id": ep_id,
                "title_bn": "পরীক্ষামূলক বাংলা গল্প | পর্ব ১",
                "description_bn": "টেস্ট বিবরণ",
                "tags": ["বাংলা গল্প"],
                "made_for_kids": False,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO episodes
            (episode_id, series_name, episode_number, title_bn, theme, status,
             target_duration_sec, actual_duration_sec, final_video_path, final_video_sha256,
             thumbnail_path, thumbnail_sha256, metadata_sha256)
            VALUES (?, 'Test Series', 1, ?, 'Test Theme', 'AWAITING_APPROVAL',
                    480, 592.7, ?, ?, ?, ?, ?)
            """,
            (
                ep_id,
                "পরীক্ষামূলক বাংলা গল্প | পর্ব ১",
                str(v_path),
                sha256_file(v_path),
                str(t_path),
                sha256_file(t_path),
                sha256_file(m_path),
            ),
        )
        conn.commit()
    return db_path, v_path, t_path, m_path, ep_id


class _FakeInsertRequest:
    def __init__(self) -> None:
        self._done = False

    def next_chunk(self):
        if not self._done:
            self._done = True
            return None, {"id": "YT_TEST_VIDEO_123"}
        return None, {"id": "YT_TEST_VIDEO_123"}


class _FakeYouTubeService:
    def __init__(self) -> None:
        self.thumb_called_for: list[str] = []

    def videos(self):
        class _V:
            @staticmethod
            def insert(part, body, media_body):
                assert part == "snippet,status"
                assert body["status"]["containsSyntheticMedia"] is True
                return _FakeInsertRequest()

        return _V()

    def thumbnails(self):
        outer = self

        class _T:
            @staticmethod
            def set(videoId, media_body):
                outer.thumb_called_for.append(videoId)

                class _Exec:
                    @staticmethod
                    def execute():
                        return {"items": [{"default": {"url": "https://example.com/thumb.png"}}]}

                return _Exec()

        return _T()


class _FakeAnalyticsService:
    def reports(self):
        class _R:
            @staticmethod
            def query(**kwargs):
                class _Exec:
                    @staticmethod
                    def execute():
                        # views, avgViewDuration, avgViewPercentage, likes, comments, subscribersGained
                        return {"rows": [[1200, 210.5, 35.2, 85, 19, 28]]}

                return _Exec()

        return _R()


def test_approval_cli_exact_hash_lock_tamper_and_revoke(tmp_path: Path):
    db_path, v_path, _, m_path, ep_id = _init_temp_studio_db(tmp_path)
    v_sha = sha256_file(v_path)

    # Unapproved by default -> publisher MUST block
    with pytest.raises(PermissionError, match="PUBLISH BLOCKED"):
        publish_approved_episode(db_path, ep_id, metadata_path=m_path, dry_run=True)

    # Wrong SHA prefix -> approval CLI MUST reject
    with pytest.raises(ValueError, match="Video SHA-256 mismatch"):
        record_decision(db_path, ep_id, "APPROVED", expected_video_sha_prefix="deadbeef", metadata_path=m_path)

    # Exact SHA prefix -> approves & unlocks dry-run
    res = record_decision(db_path, ep_id, "APPROVED", expected_video_sha_prefix=v_sha[:12], metadata_path=m_path)
    assert res["publish_gate_approved"] is True

    dry = publish_approved_episode(db_path, ep_id, metadata_path=m_path, dry_run=True)
    assert dry["mode"] == "DRY_RUN"
    assert dry["approval_verified"] is True
    assert dry["incremental_cost_usd"] == 0.0

    # Tamper with 1 byte of the video -> publish gate MUST immediately block again!
    v_path.write_bytes(b"FAKE_MP4_VIDEO_PAYLOAD_V2_TAMPERED")
    with pytest.raises(PermissionError, match="hash mismatch"):
        publish_approved_episode(db_path, ep_id, metadata_path=m_path, dry_run=True)

    # Restore original & revoke -> publish gate MUST block
    v_path.write_bytes(b"FAKE_MP4_VIDEO_PAYLOAD_V1")
    rev = record_decision(db_path, ep_id, "REVOKED", comments="Holding release", metadata_path=m_path)
    assert rev["publish_gate_approved"] is False
    info = inspect_episode(db_path, ep_id, metadata_path=m_path)
    assert info["publish_gate_approved"] is False


def test_youtube_publisher_mock_upload_and_quota_guard(tmp_path: Path):
    db_path, v_path, _, m_path, ep_id = _init_temp_studio_db(tmp_path)
    record_decision(db_path, ep_id, "APPROVED", expected_video_sha_prefix=sha256_file(v_path)[:16], metadata_path=m_path)

    fake_yt = _FakeYouTubeService()
    pub = publish_approved_episode(
        db_path, ep_id, privacy_status="private", metadata_path=m_path, dry_run=False, youtube_service=fake_yt
    )
    assert pub["mode"] == "PUBLISHED"
    assert pub["youtube_video_id"] == "YT_TEST_VIDEO_123"
    assert fake_yt.thumb_called_for == ["YT_TEST_VIDEO_123"]
    assert pub["quota_units_spent"] == UPLOAD_TOTAL_QUOTA_COST
    assert pub["incremental_cost_usd"] == 0.0

    # Exhaust daily free quota -> next publish MUST be blocked by quota guard
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO cost_ledger
            (episode_id, provider, service, units, unit_type, estimated_cost_usd, quota_bucket)
            VALUES (?, 'youtube_data_api', 'test_quota_fill', ?, 'quota_units', 0.0, 'YOUTUBE_DATA_API_FREE_10K')
            """,
            (ep_id, YOUTUBE_DAILY_QUOTA_LIMIT - UPLOAD_TOTAL_QUOTA_COST + 100),
        )
        conn.commit()

    with pytest.raises(RuntimeError, match="daily quota guard tripped"):
        publish_approved_episode(db_path, ep_id, metadata_path=m_path, dry_run=True)


def test_youtube_analytics_and_continuous_improvement(tmp_path: Path):
    db_path, v_path, _, m_path, ep_id = _init_temp_studio_db(tmp_path)
    record_decision(db_path, ep_id, "APPROVED", expected_video_sha_prefix=sha256_file(v_path)[:16], metadata_path=m_path)
    publish_approved_episode(
        db_path, ep_id, privacy_status="private", metadata_path=m_path, youtube_service=_FakeYouTubeService()
    )

    snaps = fetch_youtube_analytics_for_published(db_path, analytics_service=_FakeAnalyticsService())
    assert len(snaps) == 1
    assert snaps[0]["views"] == 1200

    # Also add a low-CTR snapshot to verify CTR experiment recommendation
    record_analytics_snapshot(
        db_path,
        {
            "episode_id": ep_id,
            "hours_since_publish": 48,
            "views": 1800,
            "impressions": 50000,
            "ctr_percent": 3.6,
            "avg_view_duration_sec": 210.0,
            "avg_percent_viewed": 35.4,
            "likes": 120,
            "comments": 25,
            "subscribers_gained": 35,
        },
    )

    report_path = tmp_path / "improvement_report.md"
    summary = generate_improvement_recommendations(db_path, report_path=report_path)
    vars_found = {r["variable"] for r in summary["recommendations"]}
    assert "THUMBNAIL_CONTRAST" in vars_found
    assert "HOOK_STYLE" in vars_found
    assert "CLIFFHANGER_SERIALIZATION" in vars_found
    assert report_path.exists()


def test_cloud_orchestrator_checkpointing_retry_and_approval_package(tmp_path: Path):
    db_path, v_path, _, m_path, ep_id = _init_temp_studio_db(tmp_path)
    pre = run_preflight_checks(db_path)
    assert pre["allow_paid_billing"] is False
    assert pre["require_exact_hash_approval"] is True

    store = CheckpointStore(ep_id, checkpoint_dir=tmp_path / "checkpoints")
    attempts = {"count": 0}

    def flaky_stage() -> str:
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise ConnectionError("Transient network blip")
        return "Recovered on attempt 2"

    r1 = run_stage_with_retry(store, "voice_gen", flaky_stage, max_retries=3, backoff_sec=0.01)
    assert r1.status == "COMPLETED"
    assert r1.attempts == 2

    # Second run MUST skip from checkpoint without executing fn again
    r2 = run_stage_with_retry(store, "voice_gen", flaky_stage, max_retries=3, backoff_sec=0.01)
    assert r2.status == "SKIPPED_CHECKPOINT"
    assert attempts["count"] == 2

    md_path = tmp_path / "approval_request.md"
    pkg = generate_approval_request_markdown(db_path, ep_id, md_path, metadata_path=m_path)
    assert pkg["publish_gate_blocked"] is True
    md_text = md_path.read_text(encoding="utf-8")
    assert sha256_file(v_path) in md_text
    assert "approval_cli.py approve" in md_text


def test_github_actions_workflows_valid_yaml_and_guardrails():
    wf_dir = ROOT / ".github" / "workflows"
    expected = ["ci-tests.yml", "daily-produce.yml", "publish-approved.yml", "analytics-improve.yml"]
    for name in expected:
        wf_path = wf_dir / name
        assert wf_path.exists(), f"Missing workflow: {wf_path}"
        parsed = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
        assert isinstance(parsed, dict) and "jobs" in parsed

    # Verify daily production and publish workflows hard-lock paid billing OFF & approval ON
    for name in ["daily-produce.yml", "publish-approved.yml"]:
        text = (wf_dir / name).read_text(encoding="utf-8")
        assert 'STUDIO_ALLOW_PAID_BILLING: "false"' in text
        assert 'STUDIO_REQUIRE_EXACT_HASH_APPROVAL: "true"' in text
