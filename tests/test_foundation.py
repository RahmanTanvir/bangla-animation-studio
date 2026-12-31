import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

from pipelines.approval_gate import sha256_file, verify_publish_approval
from scripts.init_db import init_db

ROOT = Path(__file__).resolve().parent.parent


class TestStudioFoundation(unittest.TestCase):
    def test_required_base_binaries_present(self):
        for binary in ("git", "node", "npm", "python3", "ffmpeg", "ffprobe", "whisper", "chromium"):
            with self.subTest(binary=binary):
                self.assertIsNotNone(shutil.which(binary), f"Missing binary: {binary}")

    def test_manifest_schema_is_valid_json(self):
        schema_path = ROOT / "schemas" / "episode_manifest.schema.json"
        data = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(data["properties"]["language"]["const"], "bn-BD")
        self.assertTrue(data["properties"]["compliance"]["properties"]["human_approval_required"]["const"])

    def test_db_schema_and_exact_hash_approval_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            db_path = init_db(tmp_dir / "test_studio.db")

            video = tmp_dir / "final.mp4"
            thumb = tmp_dir / "thumb.png"
            meta = tmp_dir / "meta.json"
            video.write_bytes(b"fake-mp4-v1")
            thumb.write_bytes(b"fake-png-v1")
            meta.write_text('{"title": "Test"}', encoding="utf-8")

            with sqlite3.connect(db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO episodes (episode_id, title_bn, theme, status)
                    VALUES ('ep_0001_pilot', 'প্রথম গল্প', 'family', 'AWAITING_APPROVAL')
                    """
                )
                conn.commit()

            # 1. Must block before approval
            status = verify_publish_approval(db_path, "ep_0001_pilot", video, thumb, meta)
            self.assertFalse(status.approved)

            # 2. Record explicit approval for exact v1 hashes
            with sqlite3.connect(db_path) as conn:
                conn.execute(
                    """
                    INSERT INTO approvals (episode_id, video_sha256, thumbnail_sha256, metadata_sha256, decision, decided_at)
                    VALUES (?, ?, ?, ?, 'APPROVED', datetime('now'))
                    """,
                    ("ep_0001_pilot", sha256_file(video), sha256_file(thumb), sha256_file(meta)),
                )
                conn.commit()

            status = verify_publish_approval(db_path, "ep_0001_pilot", video, thumb, meta)
            self.assertTrue(status.approved)

            # 3. Modifying even 1 byte of the video must immediately invalidate approval
            video.write_bytes(b"fake-mp4-v2")
            status = verify_publish_approval(db_path, "ep_0001_pilot", video, thumb, meta)
            self.assertFalse(status.approved)
            self.assertIn("mismatch", status.reason.lower())


if __name__ == "__main__":
    unittest.main()
