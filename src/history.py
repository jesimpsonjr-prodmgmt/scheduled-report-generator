"""SQLite-backed report run history."""
from __future__ import annotations
import sqlite3
from pathlib import Path


class ReportHistory:
    def __init__(self, db_path: str = "report_history.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS report_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    report_name TEXT NOT NULL,
                    run_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT NOT NULL,
                    output_path TEXT,
                    emailed BOOLEAN DEFAULT FALSE,
                    recipients TEXT,
                    error_message TEXT
                )
            """)

    def log_run(
        self,
        report_name: str,
        status: str,
        output_path: str = None,
        emailed: bool = False,
        recipients: list = None,
        error_message: str = None,
    ):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO report_runs
                    (report_name, status, output_path, emailed, recipients, error_message)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    report_name,
                    status,
                    output_path,
                    emailed,
                    ",".join(recipients) if recipients else None,
                    error_message,
                ),
            )

    def get_recent(self, limit: int = 10) -> list[dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM report_runs ORDER BY run_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]

    def clear(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM report_runs")
