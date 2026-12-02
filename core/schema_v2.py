"""
Normalized database schema (v2) for QuizForge Security Mod.
3NF compliant, ready for web deployment.
"""

from __future__ import annotations

SCHEMA_V2 = """
-- Користувачі (включаючи адмінів)
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT,
    full_name TEXT,
    role TEXT DEFAULT 'user' CHECK(role IN ('master_admin', 'admin', 'user')),
    created_by INTEGER REFERENCES users(id),
    created_at TEXT,
    updated_at TEXT
);

-- Автентифікація (окремо від settings)
CREATE TABLE IF NOT EXISTS auth_config (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    master_hash TEXT NOT NULL,
    admin_user_id INTEGER REFERENCES users(id),
    created_at TEXT,
    updated_at TEXT
);

-- Налаштування (key-value)
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT,
    encrypted INTEGER DEFAULT 0,
    updated_at TEXT
);

-- OTP коди (з FK на users)
CREATE TABLE IF NOT EXISTS otp_codes (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    code_hash TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used INTEGER DEFAULT 0,
    created_at TEXT
);

-- Коди відновлення
CREATE TABLE IF NOT EXISTS recovery_codes (
    id INTEGER PRIMARY KEY,
    code_hash TEXT NOT NULL UNIQUE,
    used INTEGER DEFAULT 0,
    created_at TEXT
);

-- Audit log
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    action TEXT NOT NULL,
    details TEXT,
    ip_address TEXT,
    created_at TEXT
);

-- Індекси
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);
CREATE INDEX IF NOT EXISTS idx_otp_user ON otp_codes(user_id);
CREATE INDEX IF NOT EXISTS idx_otp_expires ON otp_codes(expires_at);
CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(user_id);
CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_log(action);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at);
"""


async def init_schema_v2(db) -> None:
    """Initialize v2 schema."""
    await db.executescript(SCHEMA_V2)
