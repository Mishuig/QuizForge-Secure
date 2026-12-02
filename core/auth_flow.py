"""
Authentication flow for QuizForge Security Mod.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from core.db_schema import get_connection, init_db

# Encryption for SMTP password (reversible)
try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    import base64
    _CRYPTO_AVAILABLE = True
except ImportError:
    _CRYPTO_AVAILABLE = False


def _derive_key(password: str, salt: bytes) -> bytes:
    """Derive Fernet key from password."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100_000,
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))


def _encrypt_smtp(password: str, master_password: str) -> str:
    """Encrypt SMTP password. Returns salt:encrypted."""
    if not _CRYPTO_AVAILABLE:
        return password  # fallback
    salt = secrets.token_bytes(16)
    key = _derive_key(master_password, salt)
    f = Fernet(key)
    encrypted = f.encrypt(password.encode())
    return salt.hex() + ":" + encrypted.decode()


def _decrypt_smtp(stored: str, master_password: str) -> str | None:
    """Decrypt SMTP password."""
    if not _CRYPTO_AVAILABLE or ":" not in stored:
        return stored
    try:
        salt_hex, encrypted = stored.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        key = _derive_key(master_password, salt)
        f = Fernet(key)
        return f.decrypt(encrypted.encode()).decode()
    except Exception:
        return None

logger = logging.getLogger(__name__)

_ITERATIONS = 200_000
_SALT_LEN = 16
_RECOVERY_COUNT = 8
_OTP_TTL_MINUTES = 10
_OTP_MAX_PER_HOUR = 5
_LOGIN_MAX_ATTEMPTS = 10


def _hash_password(password: str, salt: bytes) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return salt.hex() + ":" + dk.hex()


def _verify_hash(password: str, stored: str) -> bool:
    if not stored or ":" not in stored:
        return False
    salt_hex, _ = stored.split(":", 1)
    try:
        salt = bytes.fromhex(salt_hex)
    except ValueError:
        return False
    expected = _hash_password(password, salt)
    return hmac.compare_digest(expected, stored)


def _hash_code(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


class AuthFlow:
    """Main authentication flow."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        init_db(db_path)

    def is_initialized(self) -> bool:
        """Check if master admin exists."""
        with get_connection(self.db_path) as conn:
            row = conn.execute("SELECT id FROM master_config WHERE id = 1").fetchone()
            return row is not None

    def initialize(
        self,
        master_password: str,
        admin_email: str,
        admin_password: str,
        smtp_host: str,
        smtp_port: int,
        smtp_password: str,
        smtp_user: str | None = None,
    ) -> list[str]:
        """
        First-time setup. Returns recovery codes.
        """
        if self.is_initialized():
            raise ValueError("Already initialized")

        now = datetime.now(timezone.utc).isoformat()
        master_hash = _hash_password(master_password, secrets.token_bytes(_SALT_LEN))
        admin_hash = _hash_password(admin_password, secrets.token_bytes(_SALT_LEN))
        smtp_enc = _encrypt_smtp(smtp_password, master_password)

        codes = [secrets.token_hex(4).upper() for _ in range(_RECOVERY_COUNT)]

        with get_connection(self.db_path) as conn:
            conn.execute(
                """INSERT INTO master_config 
                   (id, master_hash, admin_email, admin_password_hash, 
                    smtp_host, smtp_port, smtp_user, smtp_password_encrypted, 
                    created_at, updated_at)
                   VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (master_hash, admin_email.lower(), admin_hash,
                 smtp_host, smtp_port, smtp_user or admin_email,
                 smtp_enc, now, now),
            )
            for code in codes:
                conn.execute(
                    "INSERT INTO recovery_codes (code_hash, created_at) VALUES (?, ?)",
                    (_hash_code(code), now),
                )

        logger.info("Initialized with admin: %s", admin_email)
        return codes

    def get_admin_email(self) -> str | None:
        """Get admin email."""
        with get_connection(self.db_path) as conn:
            row = conn.execute("SELECT admin_email FROM master_config WHERE id = 1").fetchone()
            return row["admin_email"] if row else None

    def lookup_email(self, email: str) -> str | None:
        """
        Lookup email role.
        Returns: 'admin', 'user', or None.
        """
        email = email.lower().strip()
        with get_connection(self.db_path) as conn:
            # Check admin
            row = conn.execute(
                "SELECT admin_email FROM master_config WHERE admin_email = ?",
                (email,),
            ).fetchone()
            if row:
                return "admin"
            # Check users
            row = conn.execute(
                "SELECT role FROM users WHERE email = ?",
                (email,),
            ).fetchone()
            if row:
                return row["role"]
        return None

    def verify_admin(self, password: str) -> bool:
        """Verify admin password."""
        with get_connection(self.db_path) as conn:
            row = conn.execute("SELECT admin_password_hash, admin_email FROM master_config WHERE id = 1").fetchone()
            if not row:
                logger.warning("Admin login attempt: no admin configured")
                return False
            result = _verify_hash(password, row["admin_password_hash"])
            if result:
                logger.info("Admin login success: %s", row["admin_email"])
            else:
                logger.warning("Admin login failed: %s", row["admin_email"])
            return result

    def verify_master(self, password: str) -> bool:
        """Verify master password."""
        with get_connection(self.db_path) as conn:
            row = conn.execute("SELECT master_hash FROM master_config WHERE id = 1").fetchone()
            if not row:
                return False
            return _verify_hash(password, row["master_hash"])

    def use_recovery_code(self, code: str) -> bool:
        """Use recovery code (one-time)."""
        code_hash = _hash_code(code.strip().upper())
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT id FROM recovery_codes WHERE code_hash = ? AND used = 0",
                (code_hash,),
            ).fetchone()
            if not row:
                return False
            conn.execute("UPDATE recovery_codes SET used = 1 WHERE id = ?", (row["id"],))
            return True

    def change_admin_password(self, new_password: str) -> None:
        """Change admin password."""
        now = datetime.now(timezone.utc).isoformat()
        pwd_hash = _hash_password(new_password, secrets.token_bytes(_SALT_LEN))
        with get_connection(self.db_path) as conn:
            conn.execute(
                "UPDATE master_config SET admin_password_hash = ?, updated_at = ? WHERE id = 1",
                (pwd_hash, now),
            )

    def change_admin_email(self, new_email: str) -> None:
        """Change admin email."""
        now = datetime.now(timezone.utc).isoformat()
        with get_connection(self.db_path) as conn:
            conn.execute(
                "UPDATE master_config SET admin_email = ?, updated_at = ? WHERE id = 1",
                (new_email.lower(), now),
            )

    def reset_all(self) -> None:
        """Delete admin and reset to first-run state."""
        with get_connection(self.db_path) as conn:
            conn.execute("DELETE FROM master_config")
            conn.execute("DELETE FROM recovery_codes")
        logger.info("Reset to uninitialized state")

    def send_test_email(self, master_password: str) -> bool:
        """Send test email to admin. Returns True on success."""
        from core.mailer import send_test_email, MailerError
        
        config = self.get_smtp_config()
        if not config:
            raise ValueError("SMTP не налаштовано")
        
        smtp_password = self.get_smtp_password(master_password)
        if not smtp_password:
            raise ValueError("Не вдалося розшифрувати SMTP пароль")
        
        admin_email = self.get_admin_email()
        try:
            send_test_email(
                smtp_host=config["host"],
                smtp_port=config["port"],
                smtp_user=config["user"],
                smtp_password=smtp_password,
                to_address=admin_email,
            )
            return True
        except MailerError as e:
            logger.error("Test email failed: %s", e)
            raise

    def get_smtp_config(self) -> dict[str, Any] | None:
        """Get SMTP configuration."""
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT smtp_host, smtp_port, smtp_user FROM master_config WHERE id = 1"
            ).fetchone()
            if not row:
                return None
            return {
                "host": row["smtp_host"],
                "port": row["smtp_port"],
                "user": row["smtp_user"],
            }

    def get_smtp_password(self, master_password: str) -> str | None:
        """Decrypt and return SMTP password (requires master password)."""
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT smtp_password_encrypted FROM master_config WHERE id = 1"
            ).fetchone()
            if not row:
                return None
            return _decrypt_smtp(row["smtp_password_encrypted"], master_password)

    def create_user(self, email: str, full_name: str = "", created_by: str = "") -> int:
        """Create a user (for tests)."""
        now = datetime.now(timezone.utc).isoformat()
        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                "INSERT INTO users (email, full_name, role, created_by, created_at) VALUES (?, ?, 'user', ?, ?)",
                (email.lower(), full_name, created_by, now),
            )
            return cursor.lastrowid

    def _count_recent_otp(self, email: str, hours: int = 1) -> int:
        """Count OTP requests in the last N hours."""
        from datetime import timedelta
        since = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT COUNT(*) as c FROM otp_codes WHERE email = ? AND expires_at > ?",
                (email.lower(), since),
            ).fetchone()
            return row["c"] if row else 0

    def send_otp(self, email: str) -> str:
        """Generate and store OTP. Returns the code (for sending)."""
        # Rate limiting
        count = self._count_recent_otp(email)
        if count >= _OTP_MAX_PER_HOUR:
            logger.warning("OTP rate limit exceeded for %s", email)
            raise ValueError(f"Забагато запитів. Спробуйте через годину. (ліміт: {_OTP_MAX_PER_HOUR}/год)")
        
        code = f"{secrets.randbelow(1000000):06d}"
        code_hash = _hash_code(code)
        expires = (datetime.now(timezone.utc) + timedelta(minutes=_OTP_TTL_MINUTES)).isoformat()
        with get_connection(self.db_path) as conn:
            conn.execute(
                "INSERT INTO otp_codes (email, code_hash, expires_at) VALUES (?, ?, ?)",
                (email.lower(), code_hash, expires),
            )
        return code

    def verify_otp(self, email: str, code: str) -> bool:
        """Verify OTP code."""
        code_hash = _hash_code(code.strip())
        now = datetime.now(timezone.utc).isoformat()
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                """SELECT id FROM otp_codes 
                   WHERE email = ? AND code_hash = ? AND used = 0 AND expires_at > ?""",
                (email.lower(), code_hash, now),
            ).fetchone()
            if not row:
                return False
            conn.execute("UPDATE otp_codes SET used = 1 WHERE id = ?", (row["id"],))
            return True
