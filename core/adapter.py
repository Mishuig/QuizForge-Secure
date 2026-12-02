"""
Adapter for integrating with main QuizForge project.
Provides compatibility layer for gradual migration.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from core.auth_flow import AuthFlow

logger = logging.getLogger(__name__)


class QuizForgeAdapter:
    """
    Adapter for main QuizForge project.
    
    Usage in QuizForge:
        from quizforge_secure.core.adapter import QuizForgeAdapter
        
        adapter = QuizForgeAdapter(db_path)
        if adapter.is_secure_mode():
            # Use new auth
            ...
        else:
            # Fallback to old config.json auth
            ...
    """

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._auth = AuthFlow(db_path)

    def is_secure_mode(self) -> bool:
        """Check if secure auth is initialized."""
        return self._auth.is_initialized()

    def get_auth(self) -> AuthFlow:
        """Get underlying AuthFlow instance."""
        return self._auth

    # Compatibility methods for gradual migration

    def verify_password(self, password: str) -> bool:
        """
        Verify admin password.
        Compatible with old admin_auth.verify_password().
        """
        if not self.is_secure_mode():
            logger.warning("Secure mode not initialized, falling back")
            return False
        return self._auth.verify_admin(password)

    def is_password_set(self) -> bool:
        """
        Check if admin password is set.
        Compatible with old admin_auth.is_password_set().
        """
        return self.is_secure_mode()

    def get_admin_email(self) -> str | None:
        """Get admin email."""
        return self._auth.get_admin_email()

    def lookup_role(self, email: str) -> str | None:
        """
        Determine role by email.
        Returns: 'admin', 'user', or None.
        """
        return self._auth.lookup_email(email)

    # Migration helpers

    def migrate_from_config(self, config: dict[str, Any], master_password: str) -> bool:
        """
        Migrate from old config.json to secure auth.
        
        Args:
            config: Old config dict with admin_password_hash
            master_password: New master password to set
            
        Returns:
            True if migration successful
        """
        if self.is_secure_mode():
            logger.info("Already in secure mode, skipping migration")
            return True

        # Extract old settings
        old_hash = config.get("admin_password_hash")
        smtp = config.get("smtp", {})
        
        if not old_hash:
            logger.warning("No old password hash found")
            return False

        # Note: We can't recover the old password from hash
        # User must set a new password during migration
        logger.info("Migration requires new password setup")
        return False  # Caller should show migration wizard

    def export_config(self) -> dict[str, Any]:
        """
        Export settings for compatibility.
        Does NOT include passwords.
        """
        if not self.is_secure_mode():
            return {}

        smtp = self._auth.get_smtp_config() or {}
        return {
            "admin_email": self._auth.get_admin_email(),
            "smtp_host": smtp.get("host"),
            "smtp_port": smtp.get("port"),
            "secure_mode": True,
        }
