import smtplib
import re
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from datetime import datetime

from daily.config.settings import settings
from daily.tools.base_tool import BaseTool, ToolResult
from daily.utils.logger import get_logger

logger = get_logger(__name__)

class EmailSender(BaseTool):
    """
    Send HTML newsletters via Gmail SMTP to multiple recipients.
    Supports PDF attachments for high-end newspaper delivery.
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
        return "email_sender"

    @property
    def description(self) -> str:
        return "Sends Washington Post style HTML newsletters with PDF attachments"

    def execute(
        self,
        html_content: str,
        recipients: list[str],
        subject: str | None = None,
        attachment_path: str | None = None
    ) -> ToolResult:
        """
        Send HTML email via Gmail to multiple recipients.

        Args:
            html_content: Washington Style HTML content
            recipients: List of validated emails
            subject: Professional subject line
            attachment_path: Path to the generated PDF file
        """
        try:
            # Convert single string to list if necessary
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
                        recipient=recipient,
                        attachment_path=attachment_path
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
                "attachment_included": bool(attachment_path)
            }

            if success_count > 0:
                return ToolResult(success=True, data=result_data, error=None)
            else:
                return ToolResult(
                    success=False,
                    data=result_data,
                    error=f"All {len(failed_emails)} emails failed"
                )

        except Exception as e:
            logger.error(f"Critical email system failure: {e}")
            return ToolResult(success=False, data=None, error=str(e))

    def _validate_emails(self, emails: list[str]) -> list[str]:
        """Validate and clean email list."""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        valid = []
        for email in emails:
            if isinstance(email, str) and re.match(email_pattern, email.strip()):
                valid.append(email.strip().lower())
        return valid

    def _generate_subject(self) -> str:
        """Generate authoritative Washington-style subject."""
        today = datetime.now().strftime("%B %d, %Y")
        return f"Investment Daily Briefing: {today}"

    def _create_message(
        self,
        html_content: str,
        subject: str,
        recipient: str,
        attachment_path: str | None = None
    ) -> MIMEMultipart:
        """
        Create a mixed-mode MIME message.
        Structure:
        - MIMEMultipart (mixed)
            - MIMEText (html)
            - MIMEApplication (pdf attachment)
        """
        # 'mixed' allows for attachments alongside the body
        message = MIMEMultipart("mixed")
        message["Subject"] = subject
        message["From"] = self.sender_email
        message["To"] = recipient

        # Attach the HTML body
        html_part = MIMEText(html_content, "html")
        message.attach(html_part)

        # Handle PDF Attachment if it exists
        if attachment_path and os.path.exists(attachment_path):
            try:
                with open(attachment_path, "rb") as f:
                    file_data = f.read()
                    file_name = os.path.basename(attachment_path)

                    attachment = MIMEApplication(file_data, _subtype="pdf")
                    attachment.add_header(
                        "Content-Disposition",
                        "attachment",
                        filename=file_name
                    )
                    message.attach(attachment)
                    logger.debug(f"📎 Attached PDF: {file_name}")
            except Exception as e:
                logger.error(f"📎 Attachment error: {e}")

        return message

    def _send_smtp(self, message: MIMEMultipart, recipient: str) -> None:
        """Connect to Gmail and deliver."""
        with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
            server.starttls()
            server.login(self.sender_email, self.sender_password)
            server.sendmail(self.sender_email, recipient, message.as_string())
