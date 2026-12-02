import sqlite3
from pathlib import Path
from datetime import datetime


# Store the database in the project root
DB_PATH = Path(__file__).resolve().parent.parent / "cache_analytics.db"


def initialize_cache_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cache_analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                planner_status TEXT,
                responder_status TEXT
            )
        """)


def record_cache_analytics(planner_status, responder_status):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO cache_analytics (
                timestamp,
                planner_status,
                responder_status
            )
            VALUES (?, ?, ?)
        """, (
            datetime.now().isoformat(timespec="seconds"),
            (planner_status or "UNKNOWN").upper(),
            (responder_status or "UNKNOWN").upper()
        ))


def get_cache_records():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT timestamp, planner_status, responder_status
            FROM cache_analytics
            ORDER BY timestamp DESC
        """).fetchall()

    return [dict(row) for row in rows]


initialize_cache_db()
