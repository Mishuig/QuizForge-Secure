"""Tests for async auth flow."""

import asyncio
import pytest
from pathlib import Path
from core.async_auth import AsyncAuthFlow


@pytest.fixture
def async_auth(tmp_path):
    return AsyncAuthFlow(tmp_path / "test.db")


def test_async_initialize(async_auth):
    """Test async initialization."""
    async def run():
        assert await async_auth.is_initialized() is False
        codes = await async_auth.initialize(
            "master123", "admin@test.com", "admin456",
            "smtp.test.com", 587, "pass"
        )
        assert len(codes) == 8
        assert await async_auth.is_initialized() is True
    asyncio.run(run())


def test_async_verify(async_auth):
    """Test async verification."""
    async def run():
        await async_auth.initialize(
            "master123", "admin@test.com", "admin456",
            "smtp.test.com", 587, "pass"
        )
        assert await async_auth.verify_admin("admin456") is True
        assert await async_auth.verify_admin("wrong") is False
        assert await async_auth.verify_master("master123") is True
    asyncio.run(run())


def test_async_otp(async_auth):
    """Test async OTP."""
    async def run():
        await async_auth.initialize(
            "master123", "admin@test.com", "admin456",
            "smtp.test.com", 587, "pass"
        )
        code = await async_auth.send_otp("user@test.com")
        assert len(code) == 6
        assert await async_auth.verify_otp("user@test.com", code) is True
    asyncio.run(run())


def test_async_lookup(async_auth):
    """Test async email lookup."""
    async def run():
        await async_auth.initialize(
            "master123", "admin@test.com", "admin456",
            "smtp.test.com", 587, "pass"
        )
        assert await async_auth.lookup_email("admin@test.com") == "admin"
        assert await async_auth.lookup_email("unknown@test.com") is None
    asyncio.run(run())
