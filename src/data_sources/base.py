"""Abstract base class for all data sources."""
from __future__ import annotations
from abc import ABC, abstractmethod
import pandas as pd


class DataSource(ABC):
    def __init__(self, config: dict):
        self.config = config

    @abstractmethod
    def fetch(self, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """Fetch data and return as a DataFrame."""
        pass

    @property
    def name(self) -> str:
        return self.config.get("name", self.__class__.__name__)
