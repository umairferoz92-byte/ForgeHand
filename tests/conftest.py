"""Pytest fixtures for forgehand_growth tests."""

import shutil
import sqlite3
import tempfile
from pathlib import Path

import pytest

from forgehand_warden.db import Database, DatabaseConfig

SCHEMA_PATH = Path(__file__).resolve().parents[1] / ".." / ".." / "SQLITE_SCHEMA.sql"


@pytest.fixture
def db_path(tmp_path):
    """Create a temp file database with the full Forgehand schema applied."""
    path = tmp_path / "test.db"
    # Use local growth.db which has the full schema
    import os
    local_db = Path(__file__).resolve().parents[1] / "growth.db"
    if local_db.exists():
        shutil.copyfile(local_db, path)
    else:
        # Fallback: create from schema
        import sqlite3
        conn = sqlite3.connect(path)
        schema_sql = SCHEMA_PATH.read_text()
        conn.executescript(schema_sql)
        conn.close()
    return str(path)


@pytest.fixture
def db(db_path):
    return Database(DatabaseConfig(path=db_path))


@pytest.fixture
def engine(db):
    from forgehand_growth import GrowthEngine
    return GrowthEngine(db)
