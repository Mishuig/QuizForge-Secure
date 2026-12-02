"""Tests for mailer module with mocks."""

from unittest.mock import MagicMock, patch
import smtplib
import pytest
from core.mailer import send_email, send_test_email, MailerError


@patch("core.mailer.smtplib.SMTP")
def test_send_email_success(mock_smtp_class):
    mock_server = MagicMock()
    mock_smtp_class.return_value = mock_server
    
    send_email(
        smtp_host="smtp.test.com",
        smtp_port=587,
        smtp_user="user@test.com",
        smtp_password="pass",
        to_address="to@test.com",
        subject="Test",
        body="Body",
    )
    
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("user@test.com", "pass")
    mock_server.sendmail.assert_called_once()
    mock_server.quit.assert_called_once()


@patch("core.mailer.smtplib.SMTP_SSL")
def test_send_email_ssl(mock_smtp_class):
    mock_server = MagicMock()
    mock_smtp_class.return_value = mock_server
    
    send_email(
        smtp_host="smtp.test.com",
        smtp_port=465,
        smtp_user="user@test.com",
        smtp_password="pass",
        to_address="to@test.com",
        subject="Test",
        body="Body",
    )
    
    mock_smtp_class.assert_called_once()
    mock_server.login.assert_called_once()


def test_send_email_no_host():
    with pytest.raises(MailerError, match="host"):
        send_email("", 587, "user", "pass", "to@test.com", "Sub", "Body")


def test_send_email_no_password():
    with pytest.raises(MailerError, match="пароль"):
        send_email("smtp.test.com", 587, "user", "", "to@test.com", "Sub", "Body")


@patch("core.mailer.smtplib.SMTP")
def test_send_email_auth_error(mock_smtp_class):
    mock_server = MagicMock()
    mock_server.login.side_effect = smtplib.SMTPAuthenticationError(535, b"Auth failed")
    mock_smtp_class.return_value = mock_server
    
    with pytest.raises(MailerError, match="автентифікації"):
        send_email("smtp.test.com", 587, "user", "wrong", "to@test.com", "Sub", "Body")


@patch("core.mailer.smtplib.SMTP")
def test_send_email_smtp_error(mock_smtp_class):
    mock_server = MagicMock()
    mock_server.sendmail.side_effect = smtplib.SMTPException("Send failed")
    mock_smtp_class.return_value = mock_server
    
    with pytest.raises(MailerError, match="SMTP"):
        send_email("smtp.test.com", 587, "user", "pass", "to@test.com", "Sub", "Body")


@patch("core.mailer.smtplib.SMTP")
def test_send_email_timeout(mock_smtp_class):
    import socket
    mock_smtp_class.side_effect = socket.timeout()
    
    with pytest.raises(MailerError, match="очікування"):
        send_email("smtp.test.com", 587, "user", "pass", "to@test.com", "Sub", "Body")


@patch("core.mailer.smtplib.SMTP")
def test_send_email_network_error(mock_smtp_class):
    mock_smtp_class.side_effect = OSError("Network unreachable")
    
    with pytest.raises(MailerError, match="з'єднатися"):
        send_email("smtp.test.com", 587, "user", "pass", "to@test.com", "Sub", "Body")


@patch("core.mailer.send_email")
def test_send_test_email(mock_send):
    send_test_email("smtp.test.com", 587, "user", "pass", "admin@test.com")
    mock_send.assert_called_once()
    args = mock_send.call_args
    assert "Тестове" in args[0][5] or "Test" in str(args)
