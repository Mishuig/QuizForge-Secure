"""
Async database layer using aiosqlite.
For future web/server deployment.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import aiosqlite

from core.db_schema import SCHEMA

logger = logging.getLogger(__name__)


class AsyncDB:
    """Async database connection manager."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        """Open connection and initialize schema."""
        self._conn = await aiosqlite.connect(self.db_path)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.executescript(SCHEMA)
        await self._conn.commit()

    async def close(self) -> None:
        """Close connection."""
        if self._conn:
            await self._conn.close()
            self._conn = None

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def fetchone(self, query: str, params: tuple = ()) -> dict | None:
        """Fetch single row."""
        async with self._conn.execute(query, params) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def fetchall(self, query: str, params: tuple = ()) -> list[dict]:
        """Fetch all rows."""
        async with self._conn.execute(query, params) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

    async def execute(self, query: str, params: tuple = ()) -> int:
        """Execute query, return lastrowid."""
        cursor = await self._conn.execute(query, params)
        await self._conn.commit()
        return cursor.lastrowid

    async def executescript(self, script: str) -> None:
        """Execute multiple statements."""
        await self._conn.executescript(script)
        await self._conn.commit()
