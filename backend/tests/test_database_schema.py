# -*- coding: utf-8 -*-
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

import pytest


@pytest.mark.asyncio
async def test_sqlite_schema_sync_adds_missing_statement_period_columns():
    from app.database import ensure_sqlite_schema
    from app.models.base import Base

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.execute(
            text(
                """
                CREATE TABLE statements (
                    id INTEGER NOT NULL PRIMARY KEY,
                    statement_no VARCHAR(50) NOT NULL,
                    customer_id INTEGER NOT NULL,
                    period_start DATETIME NOT NULL,
                    period_end DATETIME NOT NULL
                )
                """
            )
        )

        await ensure_sqlite_schema(conn, Base.metadata)

        columns = (await conn.execute(text("PRAGMA table_info(statements)"))).mappings().all()
        names = {column["name"] for column in columns}

    assert {"year", "month"}.issubset(names)
    await engine.dispose()
