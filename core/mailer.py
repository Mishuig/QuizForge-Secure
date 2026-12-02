"""
Email sender for QuizForge Security Mod.
"""

from __future__ import annotations

import logging
import smtplib
import socket
import ssl
from email.mime.text import MIMEText
from email.utils import formataddr
from typing import Any

logger = logging.getLogger(__name__)


class MailerError(Exception):
    """Email sending error."""
    pass


def send_email(
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    to_address: str,
    subject: str,
    body: str,
    from_name: str = "QuizForge",
) -> None:
    """
    Send email via SMTP.
    Raises MailerError on failure.
    """
    if not smtp_host:
        raise MailerError("SMTP host не вказано")
    if not smtp_password:
        raise MailerError("SMTP пароль не вказано")

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = formataddr((from_name, smtp_user))
    msg["To"] = to_address

    try:
        context = ssl.create_default_context()
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_host, smtp_port, context=context, timeout=30)
        else:
            server = smtplib.SMTP(smtp_host, smtp_port, timeout=30)
            server.starttls(context=context)

        try:
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, [to_address], msg.as_string())
            logger.info("Email sent to %s", to_address)
        finally:
            try:
                server.quit()
            except Exception:
                pass

    except socket.timeout:
        logger.error("SMTP timeout")
        raise MailerError("Час очікування вичерпано (30с). Перевірте з'єднання.")
    except smtplib.SMTPAuthenticationError as e:
        logger.error("SMTP auth failed")
        raise MailerError("Помилка автентифікації SMTP. Перевірте пароль.") from e
    except smtplib.SMTPException as e:
        logger.error("SMTP error: %s", type(e).__name__)
        raise MailerError(f"Помилка SMTP: {e}") from e
    except OSError as e:
        logger.error("Network error: %s", type(e).__name__)
        raise MailerError(f"Не вдалося з'єднатися: {e}") from e


def send_test_email(
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    to_address: str,
) -> None:
    """Send test email to verify SMTP settings."""
    subject = "[QuizForge] Тестове повідомлення"
    body = (
        "Це тестове повідомлення від QuizForge.\n\n"
        "Якщо ви отримали цей лист — налаштування SMTP працюють коректно.\n\n"
        "— QuizForge Security"
    )
    send_email(smtp_host, smtp_port, smtp_user, smtp_password, to_address, subject, body)
