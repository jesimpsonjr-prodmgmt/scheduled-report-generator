"""HTML and PDF rendering via Jinja2 and WeasyPrint."""
from __future__ import annotations
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATES_DIR = Path(__file__).parent.parent.parent / "templates"


def _jinja_env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
    )


def render_html(template_name: str, context: dict) -> str:
    env = _jinja_env()
    template = env.get_template(template_name)
    return template.render(**context)


def save_html(html: str, output_path: str) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return path


def save_pdf(html: str, output_path: str) -> Path:
    try:
        from weasyprint import HTML
    except ImportError:
        raise SystemExit(
            "weasyprint is required for PDF output. Install it with: pip install weasyprint"
        )
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html).write_pdf(str(path))
    return path
