"""
Async authentication flow for future web/server deployment.
Wraps sync AuthFlow with async interface.
"""

from __future__ import annotations

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from core.auth_flow import AuthFlow

logger = logging.getLogger(__name__)

# Thread pool for sync operations
_executor = ThreadPoolExecutor(max_workers=4)


class AsyncAuthFlow:
    """
    Async wrapper for AuthFlow.
    Uses thread pool for sync DB operations.
    """

    def __init__(self, db_path: Path):
        self._auth = AuthFlow(db_path)
        self._loop = None

    def _get_loop(self):
        if self._loop is None:
            self._loop = asyncio.get_event_loop()
        return self._loop

    async def _run_sync(self, func, *args, **kwargs):
        """Run sync function in thread pool."""
        loop = self._get_loop()
        return await loop.run_in_executor(
            _executor,
            lambda: func(*args, **kwargs)
        )

    async def is_initialized(self) -> bool:
        """Check if admin exists."""
        return await self._run_sync(self._auth.is_initialized)

    async def initialize(
        self,
        master_password: str,
        admin_email: str,
        admin_password: str,
        smtp_host: str,
        smtp_port: int,
        smtp_password: str,
        smtp_user: str | None = None,
    ) -> list[str]:
        """First-time setup. Returns recovery codes."""
        return await self._run_sync(
            self._auth.initialize,
            master_password, admin_email, admin_password,
            smtp_host, smtp_port, smtp_password, smtp_user,
        )

    async def lookup_email(self, email: str) -> str | None:
        """Lookup email role."""
        return await self._run_sync(self._auth.lookup_email, email)

    async def verify_admin(self, password: str) -> bool:
        """Verify admin password."""
        return await self._run_sync(self._auth.verify_admin, password)

    async def verify_master(self, password: str) -> bool:
        """Verify master password."""
        return await self._run_sync(self._auth.verify_master, password)

    async def send_otp(self, email: str) -> str:
        """Generate OTP code."""
        return await self._run_sync(self._auth.send_otp, email)

    async def verify_otp(self, email: str, code: str) -> bool:
        """Verify OTP code."""
        return await self._run_sync(self._auth.verify_otp, email, code)

    async def send_test_email(self, master_password: str) -> bool:
        """Send test email."""
        return await self._run_sync(self._auth.send_test_email, master_password)

    async def change_admin_password(self, new_password: str) -> None:
        """Change admin password."""
        return await self._run_sync(self._auth.change_admin_password, new_password)

    async def reset_all(self) -> None:
        """Reset to uninitialized state."""
        return await self._run_sync(self._auth.reset_all)


# Async mailer
async def send_email_async(
    smtp_host: str,
    smtp_port: int,
    smtp_user: str,
    smtp_password: str,
    to_address: str,
    subject: str,
    body: str,
) -> None:
    """
    Async email sending.
    Uses aiosmtplib if available, falls back to thread pool.
    """
    try:
        import aiosmtplib
        from email.mime.text import MIMEText

        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = smtp_user
        msg["To"] = to_address

        await aiosmtplib.send(
            msg,
            hostname=smtp_host,
            port=smtp_port,
            username=smtp_user,
            password=smtp_password,
            start_tls=smtp_port != 465,
            timeout=30,
        )
        logger.info("Async email sent to %s", to_address)

    except ImportError:
        # Fallback to sync in thread pool
        from core.mailer import send_email
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            _executor,
            lambda: send_email(
                smtp_host, smtp_port, smtp_user, smtp_password,
                to_address, subject, body,
            )
        )
