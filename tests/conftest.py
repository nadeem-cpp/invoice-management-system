import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp())
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["AUTH_SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"
os.environ["ENVIRONMENT"] = "test"

import httpx  # noqa: E402
import pytest  # noqa: E402

from app.core.security import pwd_context  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.db import SessionLocal, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Company  # noqa: E402

PASSWORD = "secret123"


@pytest.fixture
async def companies():
    await init_db()
    async with SessionLocal() as session:
        a = Company(email="a@example.com", name="alpha traders", password=pwd_context.hash(PASSWORD))
        b = Company(email="b@example.com", name="beta", password=pwd_context.hash(PASSWORD))
        session.add_all([a, b])
        await session.commit()
        ids = (a.id, b.id)
    yield ids
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(companies):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def login(client: httpx.AsyncClient, email: str) -> dict:
    resp = await client.post("/api/auth/signin", json={"email": email, "password": PASSWORD})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['data']['access_token']}"}
