"""Built-in scheduler using the 'schedule' library."""
from __future__ import annotations
import time
import yaml
from pathlib import Path

SCHEDULE_CONFIG = Path(__file__).parent.parent / "config" / "schedule.yaml"


def load_schedule() -> list[dict]:
    if not SCHEDULE_CONFIG.exists():
        return []
    with open(SCHEDULE_CONFIG) as f:
        data = yaml.safe_load(f)
    return data.get("schedules", [])


def start(run_report_fn):
    """Start the blocking scheduler loop."""
    try:
        import schedule as sched
    except ImportError:
        raise SystemExit("schedule package is required. Run: pip install schedule")

    schedules = load_schedule()
    if not schedules:
        print("No schedules configured in config/schedule.yaml.")
        return

    for entry in schedules:
        report = entry["report"]
        cron = entry.get("cron", "")
        send_email = entry.get("email", False)
        _register(sched, cron, report, send_email, run_report_fn)
        print(f"  Scheduled: {report}  [{cron}]")

    print("\nScheduler running. Press Ctrl+C to stop.\n")
    try:
        while True:
            sched.run_pending()
            time.sleep(30)
    except KeyboardInterrupt:
        print("\nScheduler stopped.")


def _register(sched, cron: str, report: str, send_email: bool, run_fn):
    """Map a simplified cron string to schedule library calls."""
    parts = cron.strip().split()
    if len(parts) != 5:
        return

    minute, hour, dom, month, dow = parts

    # Daily at HH:MM
    if dow == "*" and dom == "*":
        t = f"{int(hour):02d}:{int(minute):02d}"
        sched.every().day.at(t).do(run_fn, report=report, send_email=send_email)

    # Weekly on a specific day
    elif dow in ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"):
        t = f"{int(hour):02d}:{int(minute):02d}"
        day_map = {
            "MON": sched.every().monday,
            "TUE": sched.every().tuesday,
            "WED": sched.every().wednesday,
            "THU": sched.every().thursday,
            "FRI": sched.every().friday,
            "SAT": sched.every().saturday,
            "SUN": sched.every().sunday,
        }
        day_map[dow].at(t).do(run_fn, report=report, send_email=send_email)


def export_cron(run_command: str = "python -m src.cli run") -> list[str]:
    """Return ready-to-paste crontab lines."""
    schedules = load_schedule()
    lines = []
    for entry in schedules:
        cron = entry.get("cron", "")
        report = entry["report"]
        email_flag = "--email" if entry.get("email") else ""
        lines.append(f'{cron}  {run_command} --report {report} {email_flag}'.strip())
    return lines
