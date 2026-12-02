"""Tests for secure auth module."""

import pytest
from pathlib import Path
from core.secure_auth import SecureAuth


@pytest.fixture
def auth(tmp_path):
    db = tmp_path / "test.db"
    return SecureAuth(db)


def test_not_initialized(auth):
    assert auth.is_initialized() is False


def test_initialize(auth):
    codes = auth.initialize("admin123", "master456")
    assert len(codes) == 8
    assert auth.is_initialized() is True


def test_verify_password(auth):
    auth.initialize("admin123", "master456")
    assert auth.verify_password("admin123") is True
    assert auth.verify_password("wrong") is False


def test_verify_master(auth):
    auth.initialize("admin123", "master456")
    assert auth.verify_master("master456") is True
    assert auth.verify_master("wrong") is False


def test_recovery_code(auth):
    codes = auth.initialize("admin123", "master456")
    assert auth.use_recovery_code(codes[0]) is True
    assert auth.use_recovery_code(codes[0]) is False  # one-time


def test_reset_password(auth):
    auth.initialize("admin123", "master456")
    auth.reset_password("newpass")
    assert auth.verify_password("newpass") is True
    assert auth.verify_password("admin123") is False


def test_settings(auth):
    auth.set_setting("smtp_host", "smtp.example.com")
    assert auth.get_setting("smtp_host") == "smtp.example.com"
    assert auth.get_setting("missing", "default") == "default"
