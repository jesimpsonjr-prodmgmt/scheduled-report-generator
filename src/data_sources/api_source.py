"""REST API data source."""
from __future__ import annotations
import os
import pandas as pd
import requests
from src.data_sources.base import DataSource


class APISource(DataSource):
    def fetch(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        url = self.config.get("url", "")
        method = self.config.get("method", "GET").upper()
        headers = self.config.get("headers", {})
        params = self.config.get("params", {})

        # Substitute env vars in header values (e.g. "Bearer {API_TOKEN}")
        resolved_headers = {}
        for key, value in headers.items():
            if "{" in value:
                env_key = value.strip("Bearer {").strip("}")
                token = os.getenv(env_key, "")
                resolved_headers[key] = value.replace(f"{{{env_key}}}", token)
            else:
                resolved_headers[key] = value

        if start_date:
            params["start_date"] = start_date
        if end_date:
            params["end_date"] = end_date

        response = requests.request(method, url, headers=resolved_headers, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        if isinstance(data, list):
            return pd.DataFrame(data)
        elif isinstance(data, dict):
            # Try common envelope keys
            for key in ("data", "results", "items", "records"):
                if key in data and isinstance(data[key], list):
                    return pd.DataFrame(data[key])
            return pd.DataFrame([data])
        return pd.DataFrame()
