"""Tests for async database layer."""

import pytest
from pathlib import Path
from core.async_db import AsyncDB


@pytest.fixture
async def db(tmp_path):
    async with AsyncDB(tmp_path / "test.db") as database:
        yield database


@pytest.mark.asyncio
async def test_connect_and_schema(tmp_path):
    db = AsyncDB(tmp_path / "test.db")
    await db.connect()
    # Schema should be created
    row = await db.fetchone("SELECT name FROM sqlite_master WHERE type='table' AND name='master_config'")
    assert row is not None
    await db.close()


@pytest.mark.asyncio
async def test_execute_and_fetch(db):
    await db.execute(
        "INSERT INTO users (email, full_name, role) VALUES (?, ?, ?)",
        ("test@example.com", "Test User", "user"),
    )
    row = await db.fetchone("SELECT * FROM users WHERE email = ?", ("test@example.com",))
    assert row is not None
    assert row["full_name"] == "Test User"


@pytest.mark.asyncio
async def test_fetchall(db):
    await db.execute("INSERT INTO users (email, role) VALUES (?, ?)", ("a@test.com", "user"))
    await db.execute("INSERT INTO users (email, role) VALUES (?, ?)", ("b@test.com", "user"))
    rows = await db.fetchall("SELECT * FROM users")
    assert len(rows) == 2


@pytest.mark.asyncio
async def test_context_manager(tmp_path):
    async with AsyncDB(tmp_path / "test.db") as db:
        await db.execute("INSERT INTO users (email, role) VALUES (?, ?)", ("ctx@test.com", "user"))
        row = await db.fetchone("SELECT * FROM users WHERE email = ?", ("ctx@test.com",))
        assert row is not None


@pytest.mark.asyncio
async def test_indexes_created(tmp_path):
    """Verify indexes are created."""
    db = AsyncDB(tmp_path / "test.db")
    await db.connect()
    rows = await db.fetchall(
        "SELECT name FROM sqlite_master WHERE type='index' AND name LIKE 'idx_%'"
    )
    index_names = [r["name"] for r in rows]
    assert "idx_users_email" in index_names
    assert "idx_otp_email" in index_names
    assert "idx_recovery_hash" in index_names
    await db.close()
