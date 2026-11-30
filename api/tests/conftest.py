"""Shared test setup.

Every test runs against a database called helpdesk_test, never the real one.
The schema is built once per test run; the seed data is rebuilt before every
single test, so no test can be affected by one that ran before it.
"""
import os
import pathlib

import pytest

# Point the app at the test database BEFORE anything imports app.db.
# db.py reads these on every connection, so setting them here is enough.
os.environ["DB_NAME"] = "helpdesk_test"

import psycopg
from fastapi.testclient import TestClient

from app.main import app

# db/ sits next to tests/, both one level under the working directory
SQL_DIR = pathlib.Path(__file__).resolve().parent.parent / "db"
SCHEMA = SQL_DIR / "01_schema.sql"
SEED = SQL_DIR / "02_seed.sql"

TABLES = "comments, tickets, devices, people"


def _connect(dbname):
    """A connection to a named database, using the same env vars as the app."""
    return psycopg.connect(
        host=os.environ.get("DB_HOST", "db"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=dbname,
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ["DB_PASSWORD"],
        autocommit=True,          # CREATE DATABASE cannot run inside a transaction
    )


@pytest.fixture(scope="session", autouse=True)
def test_database():
    """Creates helpdesk_test and its tables once, then drops it at the end."""
    with _connect("postgres") as conn, conn.cursor() as cur:
        cur.execute("DROP DATABASE IF EXISTS helpdesk_test")
        cur.execute("CREATE DATABASE helpdesk_test")

    with _connect("helpdesk_test") as conn, conn.cursor() as cur:
        cur.execute(SCHEMA.read_text())

    yield                         # every test in the run happens here

    with _connect("postgres") as conn, conn.cursor() as cur:
        cur.execute("DROP DATABASE IF EXISTS helpdesk_test")


@pytest.fixture(autouse=True)
def fresh_data():
    """Empties every table and reloads the seed before each test.

    RESTART IDENTITY resets the id sequences, so ticket ids start at 1 in every
    test. CASCADE lets us truncate tables that foreign keys point at.
    """
    with _connect("helpdesk_test") as conn, conn.cursor() as cur:
        cur.execute(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE")
        cur.execute(SEED.read_text())
    yield


@pytest.fixture
def client():
    return TestClient(app)