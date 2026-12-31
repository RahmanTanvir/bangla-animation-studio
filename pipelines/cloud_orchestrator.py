#!/usr/bin/env python3
"""Cloud production orchestrator with stage checkpointing, retries, and approval-package generation.

Designed for stateless GitHub Actions runners:
  - Persists completed stage checkpoints to `qa/checkpoints/<episode_id>.json` so
    re-runs after transient failures resume from the last completed stage.
  - Enforces hard $0.00 budget guardrails and exact-hash approval lock.
  - Never uploads to YouTube; always halts at `AWAITING_APPROVAL` and emits
    a structured approval request Markdown payload.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys
import time
from typing import Callable

from config.secrets_loader import load_settings
from pipelines.approval_gate import sha256_file, verify_publish_approval

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "db" / "studio.db"
CHECKPOINT_DIR = ROOT / "qa" / "checkpoints"


@dataclass
class StageResult:
    stage: str
    status: str
    attempts: int
    duration_sec: float
    detail: str = ""


class CheckpointStore:
    def __init__(self, episode_id: str, checkpoint_dir: Path = CHECKPOINT_DIR) -> None:
        self.checkpoint_dir = checkpoint_dir
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.checkpoint_dir / f"{episode_id}.json"
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        else:
            self.data = {
                "episode_id": episode_id,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "completed_stages": {},
            }

    def is_done(self, stage: str) -> bool:
        return stage in self.data["completed_stages"]

    def mark_done(self, result: StageResult) -> None:
        self.data["completed_stages"][result.stage] = {
            "status": result.status,
            "attempts": result.attempts,
            "duration_sec": round(result.duration_sec, 3),
            "detail": result.detail,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
        self.data["updated_at"] = datetime.now(timezone.utc).isoformat()
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")


def run_stage_with_retry(
    store: CheckpointStore,
    stage: str,
    fn: Callable[[], str],
    max_retries: int = 3,
    backoff_sec: float = 1.0,
) -> StageResult:
    if store.is_done(stage):
        return StageResult(stage=stage, status="SKIPPED_CHECKPOINT", attempts=0, duration_sec=0.0, detail="Resumed from checkpoint")

    last_exc: Exception | None = None
    t0 = time.monotonic()
    for attempt in range(1, max_retries + 1):
        try:
            detail = fn()
            res = StageResult(
                stage=stage,
                status="COMPLETED",
                attempts=attempt,
                duration_sec=time.monotonic() - t0,
                detail=detail or "OK",
            )
            store.mark_done(res)
            return res
        except Exception as exc:
            last_exc = exc
            if attempt < max_retries:
                time.sleep(backoff_sec * attempt)

    raise RuntimeError(f"Stage '{stage}' failed after {max_retries} attempts: {last_exc}") from last_exc


def generate_approval_request_markdown(
    db_path: Path,
    episode_id: str,
    output_md: Path,
    metadata_path: Path | None = None,
) -> dict:
    """Create the human-review notification card with exact SHA-256 hashes."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        ep = conn.execute("SELECT * FROM episodes WHERE episode_id = ?", (episode_id,)).fetchone()
    if not ep:
        raise KeyError(f"Episode not found: {episode_id}")

    v_path = Path(ep["final_video_path"])
    t_path = Path(ep["thumbnail_path"])
    m_path = metadata_path or (ROOT / "qa" / f"{episode_id}_metadata.json")

    v_sha = sha256_file(v_path)
    t_sha = sha256_file(t_path)
    m_sha = sha256_file(m_path)
    gate = verify_publish_approval(db_path, episode_id, v_path, t_path, m_path)

    dur = float(ep["actual_duration_sec"] or 0.0)
    mm_ss = f"{int(dur // 60)}m {int(dur % 60):02d}s"

    md = f"""# Approval Required: `{episode_id}`

- **Title (Bangla):** {ep['title_bn']}
- **Duration:** {mm_ss} ({dur:.1f}s)
- **Current Status:** `{ep['status']}`
- **Publish Gate Blocked:** `{not gate.approved}` ({gate.reason})
- **Incremental Cost:** `$0.00`

## Cryptographic Hashes (Exact-Version Lock)
- **Video SHA-256:** `{v_sha}`
- **Thumbnail SHA-256:** `{t_sha}`
- **Metadata SHA-256:** `{m_sha}`

## How to Approve & Publish
1. Download and watch the preview video artifact (`{v_path.name}`) and inspect `{t_path.name}`.
2. **Local CLI approval:**
   ```bash
   PYTHONPATH=. .venv/bin/python pipelines/approval_cli.py approve {episode_id} --video-sha {v_sha[:16]}
   PYTHONPATH=. .venv/bin/python pipelines/youtube_publisher.py {episode_id} --privacy private
   ```
3. **GitHub Actions cloud publish:**
   Run workflow **Publish Approved Episode** with:
   - `episode_id`: `{episode_id}`
   - `video_sha256`: `{v_sha[:16]}`
   - `privacy_status`: `private` (or `public`)
"""
    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_md.write_text(md, encoding="utf-8")
    return {
        "episode_id": episode_id,
        "video_sha256": v_sha,
        "thumbnail_sha256": t_sha,
        "metadata_sha256": m_sha,
        "approval_markdown": str(output_md),
        "publish_gate_blocked": not gate.approved,
    }


def run_preflight_checks(db_path: Path) -> dict:
    settings = load_settings()
    if settings.allow_paid_billing or settings.max_daily_spend_usd > 0.0:
        raise RuntimeError("BUDGET GUARDRAIL: Autonomous cloud run requires $0.00 paid spend limit.")
    if not settings.require_exact_hash_approval:
        raise RuntimeError("SECURITY GUARDRAIL: Exact-hash approval must be enabled.")
    if not db_path.exists():
        raise FileNotFoundError(f"Missing studio database: {db_path}")
    return {
        "allow_paid_billing": settings.allow_paid_billing,
        "max_daily_spend_usd": settings.max_daily_spend_usd,
        "require_exact_hash_approval": settings.require_exact_hash_approval,
        "db_ready": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cloud production orchestrator & approval packager")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--episode-id", default="ep_0001_v3_purono_trunk_ep1")
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--emit-approval-request", type=Path, default=None)
    args = parser.parse_args(argv)

    store = CheckpointStore(args.episode_id)
    pre = run_stage_with_retry(store, "preflight_guardrails", lambda: json.dumps(run_preflight_checks(args.db)))

    out: dict = {"preflight": pre.__dict__}
    if not args.preflight_only and args.emit_approval_request:
        res = generate_approval_request_markdown(args.db, args.episode_id, args.emit_approval_request)
        out["approval_request"] = res

    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
