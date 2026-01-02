"""
Email sending tool using Gmail SMTP.

Path: src/daily/tools/email_sender.py
"""

import smtplib
import re
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

from daily.config.settings import settings
from daily.tools.base_tool import BaseTool, ToolResult
from daily.utils.logger import get_logger

logger = get_logger(__name__)


class EmailSender(BaseTool):
    """
    Send HTML newsletters via Gmail SMTP to multiple recipients.

    Uses Gmail app password for authentication (not regular password).
    Generate app password: https://myaccount.google.com/apppasswords

    Example:
        >>> sender = EmailSender()
        >>> # Single email (auto-converted to list)
        >>> sender.execute(html_content, ["user@gmail.com"])
        >>> # Multiple emails
        >>> sender.execute(html_content, ["user1@gmail.com", "user2@gmail.com"])
    """

    def __init__(self):
        """Initialize email sender with Gmail settings."""
        self.smtp_server = settings.smtp_server
        self.smtp_port = settings.smtp_port
        self.sender_email = settings.gmail_email
        self.sender_password = settings.gmail_app_password

        logger.info(
            f"EmailSender initialized: {self.sender_email} "
            f"-> {self.smtp_server}:{self.smtp_port}"
        )

    @property
    def name(self) -> str:
        """Get tool name."""
        return "email_sender"

    @property
    def description(self) -> str:
        """Get tool description."""
        return "Sends HTML newsletters via Gmail SMTP to multiple recipients"

    def execute(
        self,
        html_content: str,
        recipients: list[str],
        subject: str | None = None
    ) -> ToolResult:
        """
        Send HTML email via Gmail to multiple recipients.

        Args:
            html_content: HTML newsletter content
            recipients: List of emails ["user1@gmail.com", "user2@gmail.com"]
            subject: Email subject (auto-generated if None)

        Returns:
            ToolResult with success status and stats

        Example:
            >>> sender.execute(
            ...     html_content="<h1>Newsletter</h1>",
            ...     recipients=["user@gmail.com"]
            ... )
        """
        try:
            # ✅ Auto-convert single string to list
            if isinstance(recipients, str):
                recipients = [recipients.strip()]

            # Validate emails
            valid_emails = self._validate_emails(recipients)
            if not valid_emails:
                return ToolResult(
                    success=False,
                    data=None,
                    error="No valid email addresses provided"
                )

            # Default subject with date
            if subject is None:
                subject = self._generate_subject()

            success_count = 0
            failed_emails = []

            # Send to each recipient
            for recipient in valid_emails:
                try:
                    message = self._create_message(
                        html_content=html_content,
                        subject=subject,
                        recipient=recipient
                    )
                    self._send_smtp(message, recipient)
                    success_count += 1
                    logger.info(f"✅ Sent to {recipient}")
                except Exception as e:
                    failed_emails.append((recipient, str(e)))
                    logger.error(f"❌ Failed to send to {recipient}: {e}")

            # Result summary
            result_data = {
                "sent_count": success_count,
                "total_recipients": len(valid_emails),
                "failed_emails": failed_emails,
                "valid_recipients": valid_emails
            }

            if success_count > 0:
                logger.info(f"✅ Newsletter sent to {success_count}/{len(valid_emails)} recipients")
                return ToolResult(success=True, data=result_data, error=None)
            else:
                return ToolResult(
                    success=False,
                    data=result_data,
                    error=f"All {len(failed_emails)} emails failed"
                )

        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"SMTP authentication failed: {e}")
            return ToolResult(
                success=False,
                data=None,
                error=(
                    "❌ Gmail authentication failed. Fix:\n"
                    "1. GMAIL_EMAIL correct?\n"
                    "2. GMAIL_APP_PASSWORD (16 chars, not regular password)?\n"
                    "3. Generate: https://myaccount.google.com/apppasswords"
                )
            )

        except smtplib.SMTPException as e:
            logger.error(f"SMTP error: {e}")
            return ToolResult(
                success=False,
                data=None,
                error=f"Email delivery failed: {e}"
            )

        except Exception as e:
            logger.error(f"Email sending failed: {e}")
            return ToolResult(
                success=False,
                data=None,
                error=f"Unexpected error: {e}"
            )

    def _validate_emails(self, emails: list[str]) -> list[str]:
        """Validate and clean email list."""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        valid = []

        for email in emails:
            if isinstance(email, str) and re.match(email_pattern, email.strip()):
                valid.append(email.strip().lower())
            else:
                logger.warning(f"❌ Invalid email skipped: '{email}'")

        logger.info(f"✅ Valid emails: {len(valid)}/{len(emails)}")
        return valid

    def _generate_subject(self) -> str:
        """Generate default email subject with date."""
        today = datetime.now().strftime("%B %d, %Y")
        return f"📰 Daily Newsletter - {today}"

    def _create_message(
        self,
        html_content: str,
        subject: str,
        recipient: str
    ) -> MIMEMultipart:
        """Create MIME email message."""
        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = self.sender_email
        message["To"] = recipient

        # HTML part
        html_part = MIMEText(html_content, "html")
        message.attach(html_part)

        return message

    def _send_smtp(self, message: MIMEMultipart, recipient: str) -> None:
        """Send message via Gmail SMTP."""
        logger.debug(f"📤 Sending to {recipient}")

        with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
            server.starttls()
            server.login(self.sender_email, self.sender_password)
            server.sendmail(self.sender_email, recipient, message.as_string())

        logger.debug(f"✅ SMTP closed for {recipient}")
