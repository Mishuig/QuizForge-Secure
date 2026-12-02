"""
Database schema for QuizForge Security Mod.
New tables only — does not modify existing.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path


SCHEMA = """
-- Головна конфігурація (один запис)
CREATE TABLE IF NOT EXISTS master_config (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    master_hash TEXT NOT NULL,
    admin_email TEXT NOT NULL UNIQUE,
    admin_password_hash TEXT NOT NULL,
    smtp_host TEXT NOT NULL,
    smtp_port INTEGER NOT NULL DEFAULT 587,
    smtp_user TEXT,
    smtp_password_encrypted TEXT NOT NULL,
    created_at TEXT,
    updated_at TEXT
);

-- Коди відновлення
CREATE TABLE IF NOT EXISTS recovery_codes (
    id INTEGER PRIMARY KEY,
    code_hash TEXT NOT NULL UNIQUE,
    used INTEGER DEFAULT 0,
    created_at TEXT
);

-- Користувачі (створені адміном)
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT,
    role TEXT DEFAULT 'user' CHECK(role IN ('user', 'admin')),
    created_by TEXT,
    created_at TEXT
);

-- OTP коди для користувачів
CREATE TABLE IF NOT EXISTS otp_codes (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL,
    code_hash TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used INTEGER DEFAULT 0
);

-- Індекси для оптимізації запитів
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_otp_email ON otp_codes(email);
CREATE INDEX IF NOT EXISTS idx_otp_email_used ON otp_codes(email, used);
CREATE INDEX IF NOT EXISTS idx_otp_expires ON otp_codes(expires_at);
CREATE INDEX IF NOT EXISTS idx_recovery_hash ON recovery_codes(code_hash);
CREATE INDEX IF NOT EXISTS idx_recovery_used ON recovery_codes(used);
"""


def init_db(db_path: Path) -> None:
    """Initialize database with schema."""
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def get_connection(db_path: Path) -> sqlite3.Connection:
    """Get database connection with row factory."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn
