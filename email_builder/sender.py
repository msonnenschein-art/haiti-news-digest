"""Gmail SMTP sender for news brief."""

import logging
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import config

logger = logging.getLogger(__name__)


class GmailSender:
    """Sends emails via Gmail SMTP."""

    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587

    def __init__(self):
        self.sender_email = config.GMAIL_ADDRESS
        self.app_password = config.GMAIL_APP_PASSWORD
        self.recipient_email = config.RECIPIENT_EMAIL

    def send(
        self,
        html_content: str,
        plain_content: str,
        subject: str = None,
        date: datetime = None,
    ) -> bool:
        """
        Send the news brief email.

        Returns:
            True if sent successfully, False otherwise.
        """
        date = date or datetime.now()
        date_str = date.strftime("%B %d, %Y")
        subject = subject or f"Haiti Daily News Brief - {date_str}"

        # Validate configuration
        if not self.sender_email or not self.app_password:
            logger.error(
                "Gmail credentials not configured. "
                "Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD environment variables."
            )
            return False

        if not self.recipient_email:
            logger.error("Recipient email not configured.")
            return False

        try:
            # Create message
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = self.sender_email
            message["To"] = self.recipient_email

            # Attach plain text and HTML versions
            part1 = MIMEText(plain_content, "plain", "utf-8")
            part2 = MIMEText(html_content, "html", "utf-8")

            message.attach(part1)
            message.attach(part2)

            # Send via SMTP
            with smtplib.SMTP(self.SMTP_SERVER, self.SMTP_PORT) as server:
                server.starttls()
                server.login(self.sender_email, self.app_password)
                server.sendmail(
                    self.sender_email,
                    self.recipient_email,
                    message.as_string(),
                )

            logger.info(f"Email sent successfully to {self.recipient_email}")
            return True

        except smtplib.SMTPAuthenticationError:
            logger.error(
                "Gmail authentication failed. "
                "Make sure you're using an App Password, not your regular password. "
                "Create one at: https://myaccount.google.com/apppasswords"
            )
            return False

        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    def send_test(self) -> bool:
        """Send a test email to verify configuration."""
        html = """
        <html>
        <body>
            <h1>Haiti Daily News Brief - Test Email</h1>
            <p>If you received this email, your configuration is working correctly!</p>
            <p>The daily brief will be sent at 11:00 AM PST.</p>
        </body>
        </html>
        """

        plain = """
        Haiti Daily News Brief - Test Email

        If you received this email, your configuration is working correctly!
        The daily brief will be sent at 11:00 AM PST.
        """

        return self.send(
            html_content=html,
            plain_content=plain,
            subject="Haiti Daily News Brief - Test Email",
        )
