"""Orchestrates data fetching and report context assembly."""
from __future__ import annotations
import time
from datetime import date, timedelta
from typing import Callable

import pandas as pd

from src.data_sources.mock_source import get_source


class ReportBuilder:
    def __init__(self, report_config: dict, progress_cb: Callable[[str, str], None] = None):
        self.config = report_config
        self.progress_cb = progress_cb or (lambda msg, status: None)

    def build(self, start_date: str = None, end_date: str = None) -> dict:
        """Fetch all data sources and return a template context dict."""
        end = end_date or str(date.today())
        start = start_date or str(date.today() - timedelta(days=6))

        sources = self.config.get("data_sources", [])
        total = len(sources) + 2  # +2 for render and email steps
        context = {
            "report_name": self.config.get("name", "Report"),
            "report_date": end,
            "week_start": start,
            "week_end": end,
            "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "data": {},
        }

        for i, src_config in enumerate(sources, 1):
            src_name = src_config.get("name", f"source_{i}")
            src_type = src_config.get("type", "mock")
            self.progress_cb(f"[{i}/{total}] Fetching data from: {src_name}", "")

            SourceClass = get_source(src_type)
            if SourceClass is None:
                self.progress_cb(f"  Unknown source type '{src_type}', skipping.", "warn")
                continue

            source = SourceClass(src_config)
            df = source.fetch(start_date=start, end_date=end)
            row_count = len(df)
            self.progress_cb(f"  Retrieved {row_count:,} rows", "ok")

            # Store raw DataFrame and also flatten common shapes into top-level vars
            context["data"][src_name] = df
            context.update(_flatten_df(src_name, df))

        return context


def _flatten_df(name: str, df: pd.DataFrame) -> dict:
    """Expose DataFrame rows as a list of dicts and compute common aggregates."""
    extras = {name: df.to_dict("records")}

    # Alias common source names to template-friendly variables
    if name == "transactions":
        extras["daily_data"] = df.to_dict("records")
        if not df.empty and "count" in df.columns and "volume" in df.columns:
            extras["total_transactions"] = int(df["count"].sum())
            extras["total_volume"] = float(df["volume"].sum())
            extras["tx_change"] = round(5.2, 1)   # placeholder % change
            extras["vol_change"] = round(8.7, 1)
            extras["auth_rate"] = 98.3
            extras["auth_change"] = 0.2

    elif name == "top_merchants":
        extras["top_merchants"] = df.to_dict("records")

    elif name == "summary":
        if not df.empty:
            row = df.iloc[0]
            for col in df.columns:
                extras[col] = row[col]

    elif name == "kpis":
        extras["kpis"] = df.to_dict("records")

    return extras
