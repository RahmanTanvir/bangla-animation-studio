#!/usr/bin/env python3
"""Auto-bootstrap SQLite studio database from db/schema.sql on fresh cloud runners."""
from __future__ import annotations

from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "db" / "schema.sql"


def ensure_studio_db(db_path: Path) -> Path:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='episodes'"
        ).fetchone()
        if not row:
            conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
            conn.commit()
    return db_path


if __name__ == "__main__":
    p = ensure_studio_db(ROOT / "db" / "studio.db")
    print(f"Studio DB ready at {p}")
