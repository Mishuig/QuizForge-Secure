"""Tests for async auth flow with pytest-asyncio."""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from core.async_auth import AsyncAuthFlow, send_email_async


@pytest.fixture
def async_auth(tmp_path):
    return AsyncAuthFlow(tmp_path / "test.db")


@pytest.fixture
async def initialized_async_auth(async_auth):
    await async_auth.initialize(
        "master123", "admin@test.com", "admin456",
        "smtp.test.com", 587, "pass"
    )
    return async_auth


@pytest.mark.asyncio
async def test_async_initialize(async_auth):
    assert await async_auth.is_initialized() is False
    codes = await async_auth.initialize(
        "master123", "admin@test.com", "admin456",
        "smtp.test.com", 587, "pass"
    )
    assert len(codes) == 8
    assert await async_auth.is_initialized() is True


@pytest.mark.asyncio
async def test_async_verify(initialized_async_auth):
    assert await initialized_async_auth.verify_admin("admin456") is True
    assert await initialized_async_auth.verify_admin("wrong") is False
    assert await initialized_async_auth.verify_master("master123") is True


@pytest.mark.asyncio
async def test_async_otp(initialized_async_auth):
    code = await initialized_async_auth.send_otp("user@test.com")
    assert len(code) == 6
    assert await initialized_async_auth.verify_otp("user@test.com", code) is True
    assert await initialized_async_auth.verify_otp("user@test.com", code) is False


@pytest.mark.asyncio
async def test_async_lookup(initialized_async_auth):
    assert await initialized_async_auth.lookup_email("admin@test.com") == "admin"
    assert await initialized_async_auth.lookup_email("unknown@test.com") is None


@pytest.mark.asyncio
async def test_async_change_password(initialized_async_auth):
    await initialized_async_auth.change_admin_password("newpass")
    assert await initialized_async_auth.verify_admin("newpass") is True
    assert await initialized_async_auth.verify_admin("admin456") is False


@pytest.mark.asyncio
async def test_async_reset(initialized_async_auth):
    assert await initialized_async_auth.is_initialized() is True
    await initialized_async_auth.reset_all()
    assert await initialized_async_auth.is_initialized() is False


@pytest.mark.asyncio
async def test_send_email_async_fallback():
    """Test async email with fallback to sync."""
    with patch("core.mailer.send_email") as mock_send:
        with patch.dict("sys.modules", {"aiosmtplib": None}):
            await send_email_async(
                "smtp.test.com", 587, "user", "pass",
                "to@test.com", "Subject", "Body"
            )
            mock_send.assert_called_once()
