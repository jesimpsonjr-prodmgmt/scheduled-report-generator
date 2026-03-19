"""Tests for Scheduled Report Generator."""
import pytest
import sqlite3
from pathlib import Path
from unittest.mock import patch, MagicMock
import pandas as pd

from src.data_sources.mock_source import MockSource, _gen_transactions, _gen_top_merchants, _gen_kpis, _gen_summary
from src.data_sources.csv_source import CSVSource
from src.history import ReportHistory
from src.reports.renderer import render_html, save_html
from src.scheduler import export_cron, load_schedule


# --- Mock data source tests ---

def test_mock_transactions_returns_dataframe():
    source = MockSource({"name": "tx", "dataset": "transactions"})
    df = source.fetch()
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert "count" in df.columns
    assert "volume" in df.columns


def test_mock_top_merchants_returns_10_rows():
    source = MockSource({"name": "merchants", "dataset": "top_merchants"})
    df = source.fetch()
    assert len(df) == 10
    assert "merchant_name" in df.columns


def test_mock_kpis_returns_metrics():
    source = MockSource({"name": "kpis", "dataset": "kpis"})
    df = source.fetch()
    assert "metric" in df.columns
    assert "value" in df.columns
    metrics = df["metric"].tolist()
    assert "auth_rate" in metrics


def test_mock_summary_returns_single_row():
    source = MockSource({"name": "summary", "dataset": "summary"})
    df = source.fetch()
    assert len(df) == 1
    assert "total_volume" in df.columns


def test_mock_date_range():
    df = _gen_transactions("2025-01-01", "2025-01-07")
    assert len(df) == 7
    assert df["date"].iloc[0] == "2025-01-01"
    assert df["date"].iloc[-1] == "2025-01-07"


def test_mock_unknown_dataset_falls_back_to_transactions():
    source = MockSource({"name": "x", "dataset": "unknown_dataset"})
    df = source.fetch()
    assert isinstance(df, pd.DataFrame)


# --- CSV source tests ---

def test_csv_source_requires_path():
    source = CSVSource({"name": "test"})
    with pytest.raises(ValueError, match="path"):
        source.fetch()


def test_csv_source_reads_file(tmp_path):
    csv_file = tmp_path / "test.csv"
    csv_file.write_text("a,b\n1,2\n3,4\n")
    source = CSVSource({"name": "test", "path": str(csv_file)})
    df = source.fetch()
    assert len(df) == 2
    assert list(df.columns) == ["a", "b"]


# --- History tests ---

def test_history_log_and_retrieve(tmp_path):
    db = str(tmp_path / "test_history.db")
    hist = ReportHistory(db_path=db)
    hist.log_run("weekly_summary", "success", output_path="/output/test.html")
    runs = hist.get_recent(10)
    assert len(runs) == 1
    assert runs[0]["report_name"] == "weekly_summary"
    assert runs[0]["status"] == "success"


def test_history_multiple_runs(tmp_path):
    db = str(tmp_path / "hist.db")
    hist = ReportHistory(db_path=db)
    for i in range(5):
        hist.log_run(f"report_{i}", "success")
    runs = hist.get_recent(3)
    assert len(runs) == 3


def test_history_error_run(tmp_path):
    db = str(tmp_path / "hist.db")
    hist = ReportHistory(db_path=db)
    hist.log_run("daily_metrics", "error", error_message="Connection refused")
    runs = hist.get_recent(1)
    assert runs[0]["status"] == "error"
    assert "Connection refused" in runs[0]["error_message"]


def test_history_clear(tmp_path):
    db = str(tmp_path / "hist.db")
    hist = ReportHistory(db_path=db)
    hist.log_run("report", "success")
    hist.clear()
    assert hist.get_recent(10) == []


# --- Renderer tests ---

def test_render_html_weekly_summary():
    context = {
        "report_date": "2025-03-14",
        "week_start": "2025-03-08",
        "week_end": "2025-03-14",
        "generated_at": "2025-03-14 08:00:00",
        "total_transactions": 9876,
        "total_volume": 450000.0,
        "tx_change": 5.2,
        "vol_change": 8.7,
        "auth_rate": 98.3,
        "auth_change": 0.2,
        "daily_data": [{"date": "2025-03-08", "count": 1200, "volume": 55000.0}],
        "top_merchants": [{"merchant_name": "Amazon", "volume": 12000.0}],
    }
    html = render_html("weekly_summary.html", context)
    assert "Weekly Business Summary" in html
    assert "9,876" in html
    assert "Amazon" in html


def test_render_html_daily_metrics():
    context = {
        "report_date": "2025-03-14",
        "generated_at": "2025-03-14 07:00:00",
        "kpis": [{"metric": "auth_rate", "value": 98.5, "unit": "%"}],
    }
    html = render_html("daily_metrics.html", context)
    assert "Daily Metrics" in html
    assert "Auth Rate" in html


def test_save_html_creates_file(tmp_path):
    html = "<html><body>Test</body></html>"
    path = save_html(html, str(tmp_path / "test.html"))
    assert path.exists()
    assert path.read_text() == html


# --- Scheduler tests ---

def test_export_cron_returns_lines():
    lines = export_cron()
    assert isinstance(lines, list)
    assert len(lines) > 0
    for line in lines:
        assert "python -m src.cli run" in line


def test_load_schedule_returns_list():
    schedules = load_schedule()
    assert isinstance(schedules, list)
    for entry in schedules:
        assert "report" in entry
        assert "cron" in entry
