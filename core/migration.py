"""
Migration from v1 to v2 schema.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)


def migrate_v1_to_v2(db_path: Path) -> bool:
    """
    Migrate from v1 (master_config) to v2 (normalized) schema.
    Returns True if migration performed.
    """
    import sqlite3
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    try:
        # Check if v1 exists
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='master_config'"
        ).fetchone()
        
        if not row:
            logger.info("No v1 schema found, skipping migration")
            return False
        
        # Check if already migrated
        row = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='auth_config'"
        ).fetchone()
        
        if row:
            logger.info("Already migrated to v2")
            return False
        
        # Get v1 data
        config = conn.execute("SELECT * FROM master_config WHERE id = 1").fetchone()
        if not config:
            logger.warning("No master_config data")
            return False
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Backup and drop conflicting tables
        conn.execute("DROP TABLE IF EXISTS otp_codes")
        conn.execute("DROP TABLE IF EXISTS recovery_codes")
        conn.execute("DROP TABLE IF EXISTS users")
        from core.schema_v2 import SCHEMA_V2
        conn.executescript(SCHEMA_V2)
        
        # Migrate admin user
        conn.execute(
            """INSERT INTO users (email, password_hash, role, created_at)
               VALUES (?, ?, 'master_admin', ?)""",
            (config["admin_email"], config["admin_password_hash"], now),
        )
        admin_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        
        # Migrate auth config
        conn.execute(
            """INSERT INTO auth_config (id, master_hash, admin_user_id, created_at)
               VALUES (1, ?, ?, ?)""",
            (config["master_hash"], admin_id, now),
        )
        
        # Migrate SMTP settings
        conn.execute(
            "INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)",
            ("smtp_host", config["smtp_host"], now),
        )
        conn.execute(
            "INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)",
            ("smtp_port", str(config["smtp_port"]), now),
        )
        conn.execute(
            "INSERT INTO settings (key, value, encrypted, updated_at) VALUES (?, ?, 1, ?)",
            ("smtp_password", config["smtp_password_encrypted"], now),
        )
        
        # Migrate recovery codes
        codes = conn.execute("SELECT * FROM recovery_codes").fetchall()
        for code in codes:
            conn.execute(
                "INSERT OR IGNORE INTO recovery_codes (code_hash, used, created_at) VALUES (?, ?, ?)",
                (code["code_hash"], code["used"], code["created_at"]),
            )
        
        # Audit log
        conn.execute(
            "INSERT INTO audit_log (action, details, created_at) VALUES (?, ?, ?)",
            ("migration", "Migrated from v1 to v2", now),
        )
        
        conn.commit()
        logger.info("Migration v1 -> v2 completed")
        return True
        
    except Exception as e:
        logger.error("Migration failed: %s", e)
        conn.rollback()
        raise
    finally:
        conn.close()
