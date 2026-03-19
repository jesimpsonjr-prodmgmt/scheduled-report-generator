"""Scheduled Report Generator — CLI entry point."""
from __future__ import annotations

import os
import sys
import time
from datetime import date
from pathlib import Path

import click
import yaml
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

load_dotenv()

console = Console()

CONFIG_PATH = Path(__file__).parent.parent / "config" / "reports.yaml"
OUTPUT_DIR = Path(__file__).parent.parent / "output"


def _load_reports() -> dict:
    if not CONFIG_PATH.exists():
        console.print(f"[red]Error:[/red] config/reports.yaml not found.")
        sys.exit(1)
    with open(CONFIG_PATH) as f:
        data = yaml.safe_load(f)
    return data.get("reports", {})


def _progress(msg: str, status: str = ""):
    if status == "ok":
        console.print(f"      [green]✓[/green] {msg}")
    elif status == "warn":
        console.print(f"      [yellow]⚠[/yellow] {msg}")
    elif status == "error":
        console.print(f"      [red]✗[/red] {msg}")
    else:
        console.print(f"  {msg}")


def _run_report(report: str, send_email: bool = False, start: str = None, end: str = None):
    """Core report generation logic, callable from CLI and scheduler."""
    from src.reports.builder import ReportBuilder
    from src.reports.renderer import render_html, save_html, save_pdf
    from src.history import ReportHistory

    reports = _load_reports()
    if report not in reports:
        console.print(f"[red]Error:[/red] Report '{report}' not found in config/reports.yaml.")
        sys.exit(1)

    cfg = reports[report]
    history = ReportHistory()
    t_start = time.time()
    sources = cfg.get("data_sources", [])
    output_cfg = cfg.get("output", {})
    formats = output_cfg.get("formats", ["html"])
    filename_tpl = output_cfg.get("filename", f"{report}_{{date}}")
    today = end or str(date.today())
    filename = filename_tpl.replace("{date}", today)

    total_steps = len(sources) + 2  # data steps + render + (email)
    if send_email:
        total_steps += 1

    console.print()
    console.print(Panel.fit("[bold cyan]Scheduled Report Generator[/bold cyan]", border_style="cyan"))
    console.print(f"\n[bold]Report:[/bold] {cfg.get('name', report)}")
    console.print(f"[bold]Period:[/bold] {start or 'default'} to {today}\n")

    builder = ReportBuilder(cfg, progress_cb=_progress)
    try:
        context = builder.build(start_date=start, end_date=end)
    except Exception as e:
        history.log_run(report, "error", error_message=str(e))
        console.print(f"\n[red]Error fetching data:[/red] {e}")
        sys.exit(1)

    # Render
    step = len(sources) + 1
    console.print(f"\n[{step}/{total_steps}] Generating report")
    template_name = cfg.get("template", "weekly_summary.html")

    saved_paths = []
    html_content = None
    try:
        from src.reports.renderer import render_html, save_html, save_pdf
        html_content = render_html(template_name, context)

        if "html" in formats:
            html_path = save_html(html_content, str(OUTPUT_DIR / f"{filename}.html"))
            console.print(f"      [green]✓[/green] HTML saved: {html_path.relative_to(Path.cwd()) if html_path.is_relative_to(Path.cwd()) else html_path}")
            saved_paths.append(html_path)

        if "pdf" in formats:
            try:
                pdf_path = save_pdf(html_content, str(OUTPUT_DIR / f"{filename}.pdf"))
                console.print(f"      [green]✓[/green] PDF saved: {pdf_path.relative_to(Path.cwd()) if pdf_path.is_relative_to(Path.cwd()) else pdf_path}")
                saved_paths.append(pdf_path)
            except SystemExit:
                console.print("      [yellow]⚠[/yellow] PDF skipped (weasyprint not installed)")

    except Exception as e:
        history.log_run(report, "error", error_message=str(e))
        console.print(f"\n[red]Error rendering report:[/red] {e}")
        sys.exit(1)

    # Email
    emailed = False
    recipients = []
    if send_email and html_content:
        step += 1
        console.print(f"\n[{step}/{total_steps}] Sending email")
        email_cfg = cfg.get("email", {})
        recipients = email_cfg.get("recipients", [])
        subject = email_cfg.get("subject", cfg.get("name", report)).replace("{date}", today)
        pdf_attachments = [p for p in saved_paths if p.suffix == ".pdf"]

        if not recipients:
            console.print("      [yellow]⚠[/yellow] No recipients configured — skipping email.")
        else:
            from src.reports.emailer import ReportEmailer
            emailer = ReportEmailer()
            if not emailer.is_configured():
                console.print("      [yellow]⚠[/yellow] Email not configured (set SMTP_USER/SMTP_PASSWORD in .env)")
            else:
                try:
                    emailer.send_report(recipients, subject, html_content, pdf_attachments)
                    console.print(f"      [green]✓[/green] Sent to: {', '.join(recipients)}")
                    emailed = True
                except Exception as e:
                    console.print(f"      [red]✗[/red] Email failed: {e}")

    elapsed = round(time.time() - t_start, 1)
    output_path = str(saved_paths[0]) if saved_paths else None
    history.log_run(report, "success", output_path=output_path, emailed=emailed, recipients=recipients)

    console.print(f"\n[green]Report completed successfully in {elapsed} seconds.[/green]\n")


@click.group()
def cli():
    """Scheduled Report Generator — automated HTML/PDF reports from any data source."""


@cli.command()
@click.option("--report", "-r", required=True, help="Report name from config/reports.yaml")
@click.option("--email", "send_email", is_flag=True, help="Send email after generating")
@click.option("--start", default=None, help="Start date (YYYY-MM-DD)")
@click.option("--end", default=None, help="End date (YYYY-MM-DD)")
def run(report, send_email, start, end):
    """Generate a report immediately."""
    _run_report(report, send_email=send_email, start=start, end=end)


@cli.command("list-reports")
def list_reports():
    """List all configured reports."""
    reports = _load_reports()
    if not reports:
        console.print("[yellow]No reports configured in config/reports.yaml.[/yellow]")
        return

    table = Table(show_header=True, header_style="bold", box=box.ROUNDED)
    table.add_column("Name", style="cyan")
    table.add_column("Display Name")
    table.add_column("Template")
    table.add_column("Formats")
    table.add_column("Sources", justify="right")

    for key, cfg in reports.items():
        formats = ", ".join(cfg.get("output", {}).get("formats", ["html"]))
        sources = len(cfg.get("data_sources", []))
        table.add_row(key, cfg.get("name", key), cfg.get("template", ""), formats, str(sources))

    console.print()
    console.print(table)
    console.print()


@cli.command()
@click.option("--last", "-n", default=10, show_default=True, help="Number of recent runs to show")
def history(last):
    """Show recent report run history."""
    from src.history import ReportHistory

    hist = ReportHistory()
    runs = hist.get_recent(last)

    if not runs:
        console.print("[dim]No report history found.[/dim]")
        return

    table = Table(show_header=True, header_style="bold", box=box.ROUNDED)
    table.add_column("ID", justify="right")
    table.add_column("Report", style="cyan")
    table.add_column("Run At")
    table.add_column("Status")
    table.add_column("Emailed")
    table.add_column("Output")

    for row in runs:
        status_color = "green" if row["status"] == "success" else "red"
        emailed = "[green]yes[/green]" if row["emailed"] else "[dim]no[/dim]"
        output = Path(row["output_path"]).name if row["output_path"] else "[dim]—[/dim]"
        table.add_row(
            str(row["id"]),
            row["report_name"],
            row["run_at"],
            f"[{status_color}]{row['status']}[/{status_color}]",
            emailed,
            output,
        )

    console.print()
    console.print(table)
    console.print()


@cli.command("start-scheduler")
def start_scheduler():
    """Start the built-in scheduler daemon."""
    from src.scheduler import start
    console.print(Panel.fit("[bold cyan]Scheduled Report Generator — Scheduler[/bold cyan]", border_style="cyan"))
    console.print("\nLoaded schedules:\n")
    start(lambda report, send_email: _run_report(report, send_email=send_email))


@cli.command("export-cron")
def export_cron():
    """Print crontab entries for all scheduled reports."""
    from src.scheduler import export_cron as _export
    lines = _export()
    if not lines:
        console.print("[yellow]No schedules configured.[/yellow]")
        return
    console.print("\n[bold]Add these lines to your crontab (crontab -e):[/bold]\n")
    for line in lines:
        console.print(f"  [dim]{line}[/dim]")
    console.print()


if __name__ == "__main__":
    cli()
