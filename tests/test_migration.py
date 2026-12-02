"""Tests for schema migration."""

import sqlite3
import pytest
from pathlib import Path
from core.auth_flow import AuthFlow
from core.migration import migrate_v1_to_v2


@pytest.fixture
def v1_db(tmp_path):
    """Create v1 database with data."""
    db_path = tmp_path / "test.db"
    auth = AuthFlow(db_path)
    auth.initialize(
        "master123", "admin@test.com", "admin456",
        "smtp.test.com", 587, "smtppass"
    )
    return db_path


def test_migrate_v1_to_v2(v1_db):
    """Test migration from v1 to v2."""
    result = migrate_v1_to_v2(v1_db)
    assert result is True
    
    # Verify v2 tables
    conn = sqlite3.connect(v1_db)
    conn.row_factory = sqlite3.Row
    
    # Check auth_config
    row = conn.execute("SELECT * FROM auth_config WHERE id = 1").fetchone()
    assert row is not None
    assert row["master_hash"] is not None
    
    # Check users
    row = conn.execute("SELECT * FROM users WHERE role = 'master_admin'").fetchone()
    assert row is not None
    assert row["email"] == "admin@test.com"
    
    # Check settings
    row = conn.execute("SELECT value FROM settings WHERE key = 'smtp_host'").fetchone()
    assert row["value"] == "smtp.test.com"
    
    # Check audit log
    row = conn.execute("SELECT * FROM audit_log WHERE action = 'migration'").fetchone()
    assert row is not None
    
    conn.close()


def test_migrate_already_v2(v1_db):
    """Test migration skips if already v2."""
    migrate_v1_to_v2(v1_db)
    result = migrate_v1_to_v2(v1_db)
    assert result is False


def test_migrate_empty_db(tmp_path):
    """Test migration on empty db."""
    db_path = tmp_path / "empty.db"
    sqlite3.connect(db_path).close()
    result = migrate_v1_to_v2(db_path)
    assert result is False
