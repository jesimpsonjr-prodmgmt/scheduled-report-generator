# Scheduled Report Generator

A Python tool for generating and distributing automated reports. Pulls data from multiple sources, renders HTML/PDF reports using templates, and optionally emails them on a schedule.

## Why I Built This

Every organization needs automated reporting, but building it from scratch is tedious. I wanted a flexible, configuration-driven tool that could handle multiple report types, data sources, and delivery methods.

This demonstrates practical automation skills that translate directly to business operations. The same patterns apply whether you're reporting on payment transactions, user metrics, or any other business data.

## Features

- Multiple data sources: database (SQLite), REST API, CSV, mock data
- Configurable reports via YAML — no code changes needed to add a new report
- HTML and PDF output
- Email delivery with PDF attachments
- Built-in scheduler or cron integration
- SQLite run history tracking

## Installation

```bash
git clone https://github.com/jesimpsonjr-prodmgmt/scheduled-report-generator.git
cd scheduled-report-generator
pip install -r requirements.txt
```

## Quick Start

```bash
# Generate a report immediately (uses mock data out of the box)
python -m src.cli run --report weekly_summary

# Generate and email
python -m src.cli run --report weekly_summary --email

# List available reports
python -m src.cli list-reports

# View run history
python -m src.cli history --last 10
```

## Configuration

Copy and edit the environment file:

```bash
cp .env.example .env
```

Reports are defined in `config/reports.yaml`. Schedules are in `config/schedule.yaml`.

## Adding a New Report

1. Create an HTML template in `templates/`
2. Add a report definition to `config/reports.yaml`
3. Run: `python -m src.cli run --report your_report_name`

## Scheduling

### Built-in scheduler

```bash
python -m src.cli start-scheduler
```

### System cron

```bash
# Print ready-to-paste crontab entries
python -m src.cli export-cron

# Add to crontab (crontab -e)
0 8 * * MON  cd /path/to/project && python -m src.cli run --report weekly_summary --email
```

## Data Sources

| Type | Config Key | Description |
|------|-----------|-------------|
| Mock | `mock` | Built-in demo data — works out of the box |
| SQLite | `database` | SQL query against a local or remote database |
| CSV | `csv` | Read from a local CSV file |
| REST API | `api` | GET/POST from any JSON API |

## Report Templates

| Report | Template | Description |
|--------|----------|-------------|
| `weekly_summary` | `weekly_summary.html` | Transaction volume, daily breakdown, top merchants |
| `daily_metrics` | `daily_metrics.html` | KPI table for daily ops review |
| `executive_brief` | `executive_brief.html` | High-level summary for leadership |

## Running Tests

```bash
pytest tests/
```

## Tech Stack

- Python 3.10+
- pandas, jinja2, weasyprint
- schedule, smtplib
- SQLite, PyYAML, click, rich

## License

MIT
