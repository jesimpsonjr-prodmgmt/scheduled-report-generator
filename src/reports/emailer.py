"""Email report delivery via smtplib."""
from __future__ import annotations
import os
import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path


class ReportEmailer:
    def __init__(self):
        self.smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("SMTP_PORT", 587))
        self.smtp_user = os.getenv("SMTP_USER")
        self.smtp_password = os.getenv("SMTP_PASSWORD")
        self.from_address = os.getenv("EMAIL_FROM", self.smtp_user)

    def is_configured(self) -> bool:
        return bool(self.smtp_user and self.smtp_password)

    def send_report(
        self,
        recipients: list[str],
        subject: str,
        body_html: str,
        attachments: list[Path] = None,
    ) -> bool:
        if not self.is_configured():
            raise ValueError(
                "Email not configured. Set SMTP_USER and SMTP_PASSWORD in your .env file."
            )

        msg = MIMEMultipart("mixed")
        msg["Subject"] = subject
        msg["From"] = self.from_address
        msg["To"] = ", ".join(recipients)

        msg.attach(MIMEText(body_html, "html"))

        if attachments:
            for filepath in attachments:
                with open(filepath, "rb") as f:
                    attachment = MIMEApplication(f.read(), _subtype="pdf")
                    attachment.add_header(
                        "Content-Disposition", "attachment", filename=filepath.name
                    )
                    msg.attach(attachment)

        with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
            server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            server.send_message(msg)

        return True
