from datetime import timedelta

from app.utils.jwt_token import create_access_token
from tests.conftest import PASSWORD, login


async def test_login_email_case_insensitive_and_no_enumeration(client):
    ok = await client.post("/api/auth/signin", json={"email": "A@Example.COM", "password": PASSWORD})
    assert ok.status_code == 200
    unknown = await client.post("/api/auth/signin", json={"email": "nobody@example.com", "password": PASSWORD})
    wrong = await client.post("/api/auth/signin", json={"email": "a@example.com", "password": "wrong-password"})
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json()["message"] == wrong.json()["message"]  # same answer: emails can't be probed
    assert (await client.post("/api/auth/signin", json={"email": "not-an-email", "password": "x"})).status_code == 422


async def test_bad_tokens_rejected(client, companies):
    expired = await create_access_token({"id": str(companies[0])}, expires_delta=timedelta(seconds=-5))
    ghost = await create_access_token({"id": "999999"})
    for token in (expired, ghost, "garbage.token.value", ""):
        r = await client.get("/api/invoices", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 401, token
    r = await client.get("/api/invoices", headers={"Authorization": f"Bearer {expired}"})
    assert r.json()["detail"] == "Token has expired."


async def test_settings_contacts_limit(client):
    h = await login(client, "a@example.com")
    assert (await client.put("/api/settings", headers=h, json={"contacts": ["1"] * 6})).status_code == 422
    assert (await client.put("/api/settings", headers=h, json={})).status_code == 400  # nothing to update
