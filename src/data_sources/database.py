"""SQLite (and optionally PostgreSQL) data source."""
from __future__ import annotations
import os
import sqlite3
import pandas as pd
from src.data_sources.base import DataSource


class DatabaseSource(DataSource):
    def fetch(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        query = self.config.get("query", "")
        db_path = self.config.get("db_path") or os.getenv("DB_PATH", "data/demo.db")

        # Substitute date placeholders if provided
        if start_date:
            query = query.replace("{start_date}", start_date)
        if end_date:
            query = query.replace("{end_date}", end_date)

        with sqlite3.connect(db_path) as conn:
            df = pd.read_sql_query(query, conn)
        return df
