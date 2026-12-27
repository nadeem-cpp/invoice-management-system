"""First-run setup: creates the first company only, never a second one."""
import asyncio

import httpx
import pytest

from app.db.base import Base
from app.db.db import engine, init_db
from app.main import app


@pytest.fixture
async def empty_client():
    await init_db()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


BODY = {"name": "  Alpha Traders ", "address": "Shop 1", "email": "Owner@Example.com", "password": "secret123"}


async def test_setup_creates_first_company_then_closes(empty_client):
    assert (await empty_client.get("/api/setup")).json()["data"] == {"needsSetup": True}

    resp = await empty_client.post("/api/setup", json=BODY)
    assert resp.status_code == 201, resp.text
    token = resp.json()["data"]["access_token"]

    settings = await empty_client.get("/api/settings", headers={"Authorization": f"Bearer {token}"})
    assert settings.json()["data"]["name"] == "Alpha Traders"
    assert settings.json()["data"]["email"] == "owner@example.com"
    assert settings.json()["data"]["contacts"] == ["", ""]  # no phone given: two empty slots

    login = await empty_client.post("/api/auth/signin", json={"email": "owner@example.com", "password": "secret123"})
    assert login.status_code == 200

    assert (await empty_client.get("/api/setup")).json()["data"] == {"needsSetup": False}
    again = await empty_client.post("/api/setup", json={**BODY, "email": "intruder@example.com"})
    assert again.status_code == 409


async def test_setup_concurrent_requests_create_one_company(empty_client):
    results = await asyncio.gather(
        *[empty_client.post("/api/setup", json={**BODY, "email": f"u{i}@example.com"}) for i in range(5)]
    )
    assert sorted(r.status_code for r in results) == [201, 409, 409, 409, 409]


@pytest.mark.parametrize(
    "change",
    [{"password": "short"}, {"name": "   "}, {"email": "not-an-email"}, {"address": "x" * 501}],
)
async def test_setup_validation(empty_client, change):
    resp = await empty_client.post("/api/setup", json={**BODY, **change})
    assert resp.status_code == 422
    assert (await empty_client.get("/api/setup")).json()["data"] == {"needsSetup": True}


async def test_setup_not_needed_when_company_exists(client):
    assert (await client.get("/api/setup")).json()["data"] == {"needsSetup": False}
    assert (await client.post("/api/setup", json=BODY)).status_code == 409


async def test_setup_phone_number_is_saved_for_bills(empty_client):
    resp = await empty_client.post("/api/setup", json={**BODY, "phone": " 0300-1234567 "})
    token = resp.json()["data"]["access_token"]
    settings = await empty_client.get("/api/settings", headers={"Authorization": f"Bearer {token}"})
    assert settings.json()["data"]["contacts"] == ["0300-1234567", ""]
