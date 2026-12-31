"""Tests for autonomous daily Episode 2+ generator & private-only YouTube review uploader."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sqlite3
import wave

from pipelines.approval_gate import sha256_file
from pipelines.db_init import ensure_studio_db
from pipelines.daily_episode_generator import (
    emit_private_review_issue_markdown,
    get_next_episode_context,
    pcm16_to_wav,
    sanitize_and_validate_script,
)
from pipelines.youtube_publisher import upload_private_review_draft

ROOT = Path(__file__).resolve().parent.parent


def _make_sample_script() -> dict:
    scenes = []
    for i in range(1, 11):
        scenes.append(
            {
                "sceneId": f"sc_{i:02d}",
                "bg": "env_locked_door_night.jpg" if i % 2 else "env_veranda_dusk.jpg",
                "cameraMove": "shot_reverse_shot",
                "lightingMood": "lantern_night",
                "suspense": True,
                "characters": [
                    {"characterId": "rafi", "side": "right", "enterFrom": "none", "defaultPose": "emotional", "scale": 1.0}
                ],
                "beats": [
                    {
                        "speakerId": "rafi",
                        "speakerBn": "রাফি",
                        "emotion": "emotional",
                        "textBn": f"দৃশ্য {i}: মাঝরাতে বড় চাচার ফোনটা শুনেই আমার হাত কাঁপতে লাগলো, কারণ দরজার বাইরে পায়ের শব্দ শোনা যাচ্ছে।",
                    },
                    {
                        "speakerId": "amma",
                        "speakerBn": "আম্মা",
                        "emotion": "emotional",
                        "textBn": "রাফি চুপ কর বাবা, এখনই বাতি নিভিয়ে দে—তোর বড় চাচা যদি দেখে দলিলটা আমাদের হাতে, আজ রাতেই সর্বনাশ হবে!",
                    },
                    {
                        "speakerId": "rafi",
                        "speakerBn": "রাফি",
                        "emotion": "emotional",
                        "textBn": "কিন্তু আম্মা, আব্বার চিরকুটে তো লেখা ছিল চাচী সব জানেন—আমি আজকেই সত্যিটা বের করবো, আর চুপ থাকবো না।",
                    },
                    {
                        "speakerId": "amma",
                        "speakerBn": "আম্মা",
                        "emotion": "emotional",
                        "textBn": "দরজার খিল লাগা তাড়াতাড়ি, কিন্তু ঠিক সেই মুহূর্তে বারান্দার জানালায় কেউ আস্তে টোকা দিলো—কে এলো এত রাতে?!",
                    },
                ],
            }
        )
    scenes[-1]["beats"][-1]["textBn"] = (
        "জানালা খুলতেই যা দেখলাম তাতে আমার পায়ের নিচ থেকে মাটি সরে গেলো—আগামী পর্বে কী হবে জানতে এখনই সাবস্ক্রাইব করুন!"
    )
    return {
        "episode_title_bn": "পর্ব ২: মধ্যরাতের জানালার ছায়া",
        "youtube_title_bn": "বড় চাচার মধ্যরাতের ফোন... জানালায় কে এলো?! | পর্ব ২ | বাংলা গল্প",
        "youtube_description_bn": "১ম পর্বের ঠিক পর থেকে শুরু হলো নতুন রহস্য।",
        "tags": ["বাংলা গল্প", "Bangla Story", "পর্ব ২"],
        "ending_twist_bn": "জানালার বাইরে বড় চাচা নন—দাঁড়িয়ে ছিলেন বড় চাচী নিজেই, হাতে আব্বার আসল ডায়েরি!",
        "scenes": scenes,
    }


def test_next_episode_context_increments_from_db(tmp_path: Path):
    db_path = tmp_path / "studio.db"
    ensure_studio_db(db_path)
    ctx = get_next_episode_context(db_path)
    assert ctx["next_number"] >= 2
    assert ctx["episode_id"].startswith(f"ep_{ctx['next_number']:04d}_")


def test_sanitize_and_validate_script_auto_adds_missing_on_screen_speaker():
    script = _make_sample_script()
    # Notice 'amma' spoke in scenes without being listed in `characters` -> sanitizer must auto-add her on screen!
    cleaned = sanitize_and_validate_script(script)
    assert cleaned["story_qa_checks"]["strong_cold_hook"] is True
    assert cleaned["story_qa_checks"]["unexpected_ending_twist"] is True
    for sc in cleaned["scenes"]:
        ids = {c["characterId"] for c in sc["characters"]}
        assert "amma" in ids and "rafi" in ids


def test_pcm16_to_wav_creates_valid_24khz_wav(tmp_path: Path):
    out_wav = tmp_path / "sample.wav"
    pcm16_to_wav(b"\x00\x00" * 2400, out_wav, sample_rate=24000, channels=1)
    with wave.open(str(out_wav), "rb") as wf:
        assert wf.getframerate() == 24000
        assert wf.getnchannels() == 1
        assert wf.getnframes() == 2400


def test_private_review_draft_upload_hardcoded_private_and_issue_md(tmp_path: Path):
    db_path = tmp_path / "studio.db"
    ensure_studio_db(db_path)

    ep_id = "ep_0002_test"
    v_path = tmp_path / f"{ep_id}.mp4"
    t_path = tmp_path / f"{ep_id}.png"
    m_path = tmp_path / f"{ep_id}_metadata.json"
    v_path.write_bytes(b"FAKE_EP2_MP4")
    t_path.write_bytes(b"FAKE_EP2_PNG")
    m_path.write_text(
        json.dumps({"title_bn": "পর্ব ২", "description_bn": "টেস্ট", "tags": ["বাংলা গল্প"]}, ensure_ascii=False),
        encoding="utf-8",
    )

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO episodes
            (episode_id, series_name, episode_number, title_bn, theme, status,
             target_duration_sec, actual_duration_sec, final_video_path, final_video_sha256,
             thumbnail_path, thumbnail_sha256, metadata_sha256)
            VALUES (?, 'Test', 2, 'পর্ব ২', 'Drama', 'AWAITING_APPROVAL', 480, 510.0, ?, ?, ?, ?, ?)
            """,
            (ep_id, str(v_path), sha256_file(v_path), str(t_path), sha256_file(t_path), sha256_file(m_path)),
        )
        conn.commit()

    captured_privacy = {}

    class _FakeReq:
        def next_chunk(self):
            return None, {"id": "PRIV_VID_777"}

    class _FakeYT:
        def videos(self):
            class _V:
                @staticmethod
                def insert(part, body, media_body):
                    captured_privacy["status"] = body["status"]["privacyStatus"]
                    return _FakeReq()

            return _V()

        def thumbnails(self):
            class _T:
                @staticmethod
                def set(videoId, media_body):
                    class _E:
                        @staticmethod
                        def execute():
                            return {}

                    return _E()

            return _T()

    res = upload_private_review_draft(db_path, ep_id, metadata_path=m_path, youtube_service=_FakeYT())
    assert captured_privacy["status"] == "private"
    assert res["youtube_private_url"] == "https://youtu.be/PRIV_VID_777"
    assert res["incremental_cost_usd"] == 0.0

    issue_md = tmp_path / "issue.md"
    emit_private_review_issue_markdown(
        ep_id, "পর্ব ২", 510.0, sha256_file(v_path), sha256_file(t_path), res, issue_md
    )
    text = issue_md.read_text(encoding="utf-8")
    assert "https://youtu.be/PRIV_VID_777" in text
    assert "PRIVATE" in text
