"""Test configuration and shared fixtures.

The suite runs against a dedicated PostGIS database (``ridescapes_test``) and
creates the schema directly from SQLAlchemy metadata. It never touches the demo
database. Every test starts from empty application tables.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator

os.environ["RS_ENVIRONMENT"] = "test"
os.environ["RS_DATABASE_URL"] = os.environ.get(
    "RS_TEST_DATABASE_URL",
    "postgresql+asyncpg://ridescapes:ridescapes@127.0.0.1:5432/ridescapes_test",
)
os.environ["RS_SYNC_DATABASE_URL"] = os.environ["RS_DATABASE_URL"].replace("+asyncpg", "+psycopg")
os.environ["RS_REDIS_URL"] = "redis://127.0.0.1:6379/9"
os.environ["RS_SECRET_KEY"] = "test-secret-key-with-at-least-32-characters"
os.environ["RS_RATE_LIMIT_ENABLED"] = "false"
os.environ["RS_WEATHER_ENABLED"] = "false"
os.environ["RS_ONEMAP_ENABLED"] = "false"
os.environ["RS_ELEVATION_PROVIDER"] = "disabled"
os.environ["RS_FALLBACK_ROUTER_ENABLED"] = "false"
os.environ["RS_MEDIA_DIR"] = "/tmp/ridescapes-test-media"
os.environ["RS_DEMO_MODE"] = "true"
os.environ["RS_LOG_JSON"] = "false"
# Tests run over plain http and no ClamAV daemon: do not inherit the deployment
# .env's production cookie/scan settings.
os.environ["RS_COOKIE_SECURE"] = "false"
os.environ["RS_MEDIA_SKIP_SCAN"] = "true"
# Never inherit real sign-in credentials from the deployment .env.
os.environ["RS_GOOGLE_CLIENT_ID"] = ""
os.environ["RS_GOOGLE_CLIENT_SECRET"] = ""
os.environ["RS_OIDC_PROVIDERS"] = ""

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
import sqlalchemy as sa  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402

import app.models  # noqa: F401,E402  (register every table)
from app.db.base import Base  # noqa: E402
from app.db.session import AsyncSessionLocal  # noqa: E402
from app.db.session import engine as app_engine
from app.main import app  # noqa: E402

TEST_DATABASE_URL = os.environ["RS_DATABASE_URL"]


@pytest_asyncio.fixture(scope="session", autouse=True)
async def _schema() -> AsyncIterator[None]:
    setup_engine = create_async_engine(TEST_DATABASE_URL, pool_pre_ping=True)
    async with setup_engine.begin() as conn:
        await conn.execute(sa.text("CREATE EXTENSION IF NOT EXISTS postgis"))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with setup_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await setup_engine.dispose()
    await app_engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def _clean_tables(_schema: None) -> AsyncIterator[None]:
    yield
    table_names = ", ".join(f'"{table.name}"' for table in reversed(Base.metadata.sorted_tables))
    async with app_engine.begin() as conn:
        await conn.execute(sa.text(f"TRUNCATE TABLE {table_names} RESTART IDENTITY CASCADE"))


@pytest_asyncio.fixture
async def db() -> AsyncIterator[AsyncSession]:
    session = AsyncSessionLocal()
    try:
        yield session
    finally:
        await session.close()


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client


@pytest.fixture
def session_factory() -> async_sessionmaker[AsyncSession]:
    return AsyncSessionLocal
