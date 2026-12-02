"""Tests for auth flow."""

import pytest
from pathlib import Path
from core.auth_flow import AuthFlow


@pytest.fixture
def auth(tmp_path):
    return AuthFlow(tmp_path / "test.db")


def test_not_initialized(auth):
    assert auth.is_initialized() is False


def test_initialize(auth):
    codes = auth.initialize(
        master_password="master123",
        admin_email="admin@test.com",
        admin_password="admin456",
        smtp_host="smtp.test.com",
        smtp_port=587,
        smtp_password="smtppass",
    )
    assert len(codes) == 8
    assert auth.is_initialized() is True
    assert auth.get_admin_email() == "admin@test.com"


def test_lookup_email(auth):
    auth.initialize("master123", "admin@test.com", "admin456", "smtp.test.com", 587, "pass")
    assert auth.lookup_email("admin@test.com") == "admin"
    assert auth.lookup_email("unknown@test.com") is None
    
    auth.create_user("user@test.com", "Test User")
    assert auth.lookup_email("user@test.com") == "user"


def test_verify_admin(auth):
    auth.initialize("master123", "admin@test.com", "admin456", "smtp.test.com", 587, "pass")
    assert auth.verify_admin("admin456") is True
    assert auth.verify_admin("wrong") is False


def test_verify_master(auth):
    auth.initialize("master123", "admin@test.com", "admin456", "smtp.test.com", 587, "pass")
    assert auth.verify_master("master123") is True
    assert auth.verify_master("wrong") is False


def test_recovery_code(auth):
    codes = auth.initialize("master123", "admin@test.com", "admin456", "smtp.test.com", 587, "pass")
    assert auth.use_recovery_code(codes[0]) is True
    assert auth.use_recovery_code(codes[0]) is False


def test_change_password(auth):
    auth.initialize("master123", "admin@test.com", "admin456", "smtp.test.com", 587, "pass")
    auth.change_admin_password("newpass")
    assert auth.verify_admin("newpass") is True
    assert auth.verify_admin("admin456") is False


def test_otp(auth):
    auth.initialize("master123", "admin@test.com", "admin456", "smtp.test.com", 587, "pass")
    code = auth.send_otp("user@test.com")
    assert len(code) == 6
    assert auth.verify_otp("user@test.com", code) is True
    assert auth.verify_otp("user@test.com", code) is False


def test_reset(auth):
    auth.initialize("master123", "admin@test.com", "admin456", "smtp.test.com", 587, "pass")
    assert auth.is_initialized() is True
    auth.reset_all()
    assert auth.is_initialized() is False


def test_smtp_encryption(auth):
    """Test SMTP password encryption/decryption."""
    auth.initialize("master123", "admin@test.com", "admin456", "smtp.test.com", 587, "secretpass")
    # Decrypt with correct master password
    decrypted = auth.get_smtp_password("master123")
    assert decrypted == "secretpass"
    # Wrong master password should fail
    wrong = auth.get_smtp_password("wrongmaster")
    assert wrong is None or wrong != "secretpass"


def test_otp_rate_limit(auth):
    """Test OTP rate limiting."""
    auth.initialize("master123", "admin@test.com", "admin456", "smtp.test.com", 587, "pass")
    # Send max allowed
    for i in range(5):
        auth.send_otp("user@test.com")
    # Next should fail
    with pytest.raises(ValueError, match="Забагато"):
        auth.send_otp("user@test.com")
