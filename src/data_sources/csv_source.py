"""CSV file data source."""
from __future__ import annotations
import pandas as pd
from src.data_sources.base import DataSource


class CSVSource(DataSource):
    def fetch(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        path = self.config.get("path")
        if not path:
            raise ValueError(f"CSV source '{self.name}' requires a 'path' field.")
        df = pd.read_csv(path)
        return df
