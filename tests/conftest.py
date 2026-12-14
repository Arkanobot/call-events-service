import os

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

TEST_DB = "calls_test"
ADMIN_URL = "postgresql://calls:calls@localhost:5433/calls"
TEST_URL = f"postgresql+psycopg://calls:calls@localhost:5433/{TEST_DB}"

# Must happen before anything imports `app`, because Settings() reads the env at import time.
# Hard assignment (not setdefault) so tests can never touch the dev database.
os.environ["DATABASE_URL"] = TEST_URL


@pytest.fixture(scope="session")
def _test_database():
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        exists = conn.execute(
            "select 1 from pg_database where datname = %s", (TEST_DB,)
        ).fetchone()
        if not exists:
            conn.execute(f'create database "{TEST_DB}"')


@pytest.fixture(scope="session")
def _app_client(_test_database):
    from app.main import app

    # entering the context runs the lifespan, which runs create_all
    with TestClient(app) as c:
        yield c


@pytest.fixture
def client(_app_client):
    from app.db import engine

    with engine.begin() as conn:
        conn.execute(text("truncate table events, calls"))
    return _app_client