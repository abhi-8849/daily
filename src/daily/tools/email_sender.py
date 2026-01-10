"""
Email Sender Tool - Python 3.12 Native Types
Simple pipeline-ready HTML + PDF email sender

Path: src/daily/tools/email_sender.py
"""

import smtplib
import re
import os
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from datetime import datetime
from pathlib import Path

from daily.config.settings import settings
from daily.tools.base_tool import BaseTool, ToolResult
from daily.utils.logger import get_logger

logger = get_logger(__name__)


class EmailSender(BaseTool):
    """
    Simple email sender for HTML newsletters + PDF attachments.
    Reads HTML files directly, auto-attaches PDF, sends via Gmail SMTP.
    """

    def __init__(self):
        """
        Initialize SMTP connection using settings.
        Uses: smtp_server, smtp_port, gmail_email, gmail_app_password
        """
        self.smtp_server = settings.smtp_server
        self.smtp_port = settings.smtp_port
        self.sender_email = settings.gmail_email
        self.sender_password = settings.gmail_app_password
        logger.info(f"EmailSender ready: {self.sender_email}")

    @property
    def name(self) -> str:
        return "email_sender"

    @property
    def description(self) -> str:
        return "Send HTML newsletter with optional PDF attachment"

    def execute(
        self,
        html_content: str | None = None,
        html_file: str | Path | None = None,
        recipients: str | list[str] | None = None,
        subject: str | None = None,
        attachment_path: str | Path | None = None
    ) -> ToolResult:
        """
        Send HTML newsletter email to recipients.

        Args:
            html_content: Raw HTML string (or use html_file)
            html_file: Path to HTML file (reads automatically)
            recipients: Single email str or list[str]
            subject: Email subject (auto-generates if None)
            attachment_path: PDF file path to attach

        Returns:
            ToolResult(success, data, error) matching BaseTool format
        """
        try:
            # Step 1: Read HTML from file if provided
            if html_file:
                html_content = self._read_html(html_file)

            # Step 2: Validate HTML content exists
            if not html_content:
                return ToolResult(success=False, data=None, error="No HTML content")

            # Step 3: Populate recipients from settings if None
            if recipients is None:
                recipients = settings.email_recipients

            # Step 4: Handle single string recipient
            if isinstance(recipients, str):
                recipients = [recipients.strip()]

            # Step 5: Filter valid emails only
            valid_emails = self._validate_emails(recipients)
            if not valid_emails:
                return ToolResult(success=False, data=None, error="No valid emails")

            # Step 6: Default subject
            subject = subject or f"Investment Daily - {datetime.now().strftime('%Y-%m-%d')}"

            # Step 7: Send emails
            sent_count = 0
            for email in valid_emails:
                message = self._create_message(html_content, subject, email, attachment_path)
                self._send_smtp(message, email)
                sent_count += 1
                time.sleep(0.5)

            result_data = {
                "sent": sent_count,
                "total": len(valid_emails),
                "attachment": bool(attachment_path and os.path.exists(attachment_path))
            }
            return ToolResult(success=True, data=result_data, error=None)

        except Exception as e:
            logger.error(f"Email error: {e}")
            return ToolResult(success=False, data=None, error=str(e))

    def send_newsletter(
        self,
        html_file: str | Path,
        recipients: str | list[str] | None = None,
        pdf_file: str | Path | None = None,
        subject: str | None = None
    ) -> ToolResult:
        """
        Pipeline shortcut: Send newsletter from HTML file + optional PDF.

        Args:
            html_file: Path to generated HTML newsletter
            recipients: Single str or list[str] email addresses
            pdf_file: Path to PDF attachment (optional)
            subject: Custom subject (uses date if None)
        """
        return self.execute(
            html_file=html_file,
            recipients=recipients,
            subject=subject,
            attachment_path=pdf_file
        )

    def _read_html(self, html_file: str | Path) -> str:
        """Read and return HTML content from file."""
        path = Path(html_file)
        if not path.exists():
            raise FileNotFoundError(f"HTML file not found: {path}")
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        logger.debug(f"Read {len(content)} chars from {path}")
        return content

    def _validate_emails(self, emails: list[str]) -> list[str]:
        """Validate emails using regex, return only valid ones."""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        valid = []
        for email in emails:
            if re.match(pattern, email.strip()):
                valid.append(email.strip().lower())
        return valid

    def _create_message(self, html_content: str, subject: str, recipient: str,
                       attachment_path: str | Path | None = None) -> MIMEMultipart:
        """Build MIME message: HTML body + optional PDF attachment."""
        # Create mixed message (HTML + attachments)
        msg = MIMEMultipart("mixed")
        msg["Subject"] = subject
        msg["From"] = self.sender_email
        msg["To"] = recipient

        # Add HTML body part
        html_part = MIMEText(html_content, "html")
        msg.attach(html_part)

        # Add PDF attachment if exists
        if attachment_path and os.path.exists(attachment_path):
            filename = os.path.basename(attachment_path)
            with open(attachment_path, "rb") as f:
                pdf_data = f.read()
                attachment = MIMEApplication(pdf_data, _subtype="pdf")
                attachment.add_header("Content-Disposition", "attachment", filename=filename)
                msg.attach(attachment)
                logger.debug(f"Attached PDF: {filename}")

        return msg

    def _send_smtp(self, message: MIMEMultipart, recipient: str) -> None:
        """Connect to SMTP server and send message."""
        with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
            server.starttls()  # Enable encryption
            server.login(self.sender_email, self.sender_password)
            server.sendmail(self.sender_email, recipient, message.as_string())
