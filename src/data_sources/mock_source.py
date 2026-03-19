"""Mock data source for demos and testing."""
from __future__ import annotations
import random
from datetime import date, timedelta
import pandas as pd
from src.data_sources.base import DataSource

MERCHANTS = [
    "Whole Foods", "Amazon", "Apple Store", "Netflix", "Uber", "Lyft",
    "Starbucks", "Target", "Walmart", "Best Buy", "Costco", "Home Depot",
]


class MockSource(DataSource):
    def fetch(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        dataset = self.config.get("dataset", "transactions")
        return _generators.get(dataset, _gen_transactions)(start_date, end_date)


def _gen_transactions(start_date=None, end_date=None) -> pd.DataFrame:
    end = date.fromisoformat(end_date) if end_date else date.today()
    start = date.fromisoformat(start_date) if start_date else end - timedelta(days=6)

    rows = []
    current = start
    while current <= end:
        count = random.randint(800, 2000)
        volume = round(random.uniform(50_000, 200_000), 2)
        rows.append({"date": str(current), "count": count, "volume": volume})
        current += timedelta(days=1)
    return pd.DataFrame(rows)


def _gen_top_merchants(start_date=None, end_date=None) -> pd.DataFrame:
    rows = []
    for merchant in random.sample(MERCHANTS, 10):
        rows.append({"merchant_name": merchant, "volume": round(random.uniform(5_000, 50_000), 2)})
    return pd.DataFrame(sorted(rows, key=lambda x: x["volume"], reverse=True))


def _gen_kpis(start_date=None, end_date=None) -> pd.DataFrame:
    return pd.DataFrame([{
        "metric": "auth_rate", "value": round(random.uniform(95.0, 99.5), 2), "unit": "%",
    }, {
        "metric": "avg_ticket", "value": round(random.uniform(45.0, 120.0), 2), "unit": "$",
    }, {
        "metric": "decline_rate", "value": round(random.uniform(0.5, 4.0), 2), "unit": "%",
    }, {
        "metric": "chargeback_rate", "value": round(random.uniform(0.01, 0.15), 2), "unit": "%",
    }])


def _gen_summary(start_date=None, end_date=None) -> pd.DataFrame:
    return pd.DataFrame([{
        "total_volume": round(random.uniform(800_000, 1_500_000), 2),
        "total_transactions": random.randint(8_000, 20_000),
        "auth_rate": round(random.uniform(97.0, 99.5), 2),
        "new_merchants": random.randint(10, 50),
        "active_merchants": random.randint(400, 600),
    }])


_generators = {
    "transactions": _gen_transactions,
    "top_merchants": _gen_top_merchants,
    "kpis": _gen_kpis,
    "summary": _gen_summary,
}


def get_source(source_type: str):
    """Return the appropriate DataSource class for a given type string."""
    from src.data_sources.csv_source import CSVSource
    from src.data_sources.database import DatabaseSource
    from src.data_sources.api_source import APISource

    return {
        "csv": CSVSource,
        "database": DatabaseSource,
        "api": APISource,
        "mock": MockSource,
    }.get(source_type)
