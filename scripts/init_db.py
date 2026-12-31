#!/usr/bin/env python3
"""Initialize the studio SQLite database from db/schema.sql."""
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "db" / "schema.sql"
DB_PATH = ROOT / "db" / "studio.db"


def init_db(db_path: Path = DB_PATH, schema_path: Path = SCHEMA_PATH) -> Path:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema_sql = schema_path.read_text(encoding="utf-8")
    with sqlite3.connect(db_path) as conn:
        conn.executescript(schema_sql)
        conn.commit()
    return db_path


if __name__ == "__main__":
    path = init_db()
    print(f"Initialized studio database at {path}")
