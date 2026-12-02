"""Tests for adapter module."""

import pytest
from pathlib import Path
from core.adapter import QuizForgeAdapter


@pytest.fixture
def adapter(tmp_path):
    return QuizForgeAdapter(tmp_path / "test.db")


def test_not_secure_mode(adapter):
    assert adapter.is_secure_mode() is False
    assert adapter.is_password_set() is False


def test_secure_mode_after_init(adapter):
    auth = adapter.get_auth()
    auth.initialize("master", "admin@test.com", "pass", "smtp.test.com", 587, "smtppass")
    assert adapter.is_secure_mode() is True
    assert adapter.is_password_set() is True


def test_verify_password(adapter):
    auth = adapter.get_auth()
    auth.initialize("master", "admin@test.com", "adminpass", "smtp.test.com", 587, "smtppass")
    assert adapter.verify_password("adminpass") is True
    assert adapter.verify_password("wrong") is False


def test_verify_password_not_initialized(adapter):
    assert adapter.verify_password("any") is False


def test_get_admin_email(adapter):
    auth = adapter.get_auth()
    auth.initialize("master", "admin@test.com", "pass", "smtp.test.com", 587, "smtppass")
    assert adapter.get_admin_email() == "admin@test.com"


def test_lookup_role(adapter):
    auth = adapter.get_auth()
    auth.initialize("master", "admin@test.com", "pass", "smtp.test.com", 587, "smtppass")
    assert adapter.lookup_role("admin@test.com") == "admin"
    assert adapter.lookup_role("unknown@test.com") is None


def test_export_config(adapter):
    auth = adapter.get_auth()
    auth.initialize("master", "admin@test.com", "pass", "smtp.test.com", 587, "smtppass")
    config = adapter.export_config()
    assert config["admin_email"] == "admin@test.com"
    assert config["smtp_host"] == "smtp.test.com"
    assert config["secure_mode"] is True


def test_export_config_not_initialized(adapter):
    assert adapter.export_config() == {}


def test_migrate_already_secure(adapter):
    auth = adapter.get_auth()
    auth.initialize("master", "admin@test.com", "pass", "smtp.test.com", 587, "smtppass")
    result = adapter.migrate_from_config({"admin_password_hash": "old"}, "newmaster")
    assert result is True


def test_migrate_no_hash(adapter):
    result = adapter.migrate_from_config({}, "master")
    assert result is False
