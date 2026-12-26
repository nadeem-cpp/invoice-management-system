from sqlalchemy import select

from app.db.db import SessionLocal
from app.models import Company
from tests.conftest import login

INVOICE = {
    "id": None,
    "name": "Ahmed Khan",
    "date": "2025-04-13T00:00:00.000Z",
    "products": [
        {"item": "چینی", "quantity": 2, "price": 150.5, "total": 301},
        {"item": "آٹا", "quantity": 3, "price": 100, "total": 300},
    ],
    "currentTotal": 601,
    "previousAmount": 99,
    "grandTotal": 700,
    "paidAmount": 200,
    "paidAmountDate": "2025-04-13T00:00:00.000Z",
    "remainingAmount": 500,
}


async def test_password_is_argon2(companies):
    async with SessionLocal() as session:
        company = await session.scalar(select(Company).where(Company.email == "a@example.com"))
    assert company.password.startswith("$argon2id$")


async def test_signin_rejects_bad_password(client):
    resp = await client.post("/api/auth/signin", json={"email": "a@example.com", "password": "wrong-pass"})
    assert resp.status_code == 401
    assert resp.json()["success"] == 0


async def test_requires_token(client):
    assert (await client.get("/api/invoices")).status_code == 401
    assert (await client.get("/api/settings")).status_code == 401


async def test_signup_disabled(client):
    assert (await client.post("/api/auth/signup", json={})).status_code == 403


async def test_settings_roundtrip(client):
    headers = await login(client, "a@example.com")
    data = (await client.get("/api/settings", headers=headers)).json()["data"]
    assert data == {
        "name": "alpha traders",
        "email": "a@example.com",
        "address": "",
        "contacts": ["03xxxxxxxx", ""],
        "logo": None,
    }
    resp = await client.put(
        "/api/settings",
        headers=headers,
        json={**data, "address": "Lahore", "contacts": ["0300", "0311"], "email": "hack@x.com"},
    )
    assert resp.status_code == 200
    updated = resp.json()["data"]
    assert updated["address"] == "Lahore"
    assert updated["contacts"] == ["0300", "0311"]
    assert updated["email"] == "a@example.com"  # email is not editable


async def test_invoice_flow(client):
    headers = await login(client, "a@example.com")

    resp = await client.post("/api/invoices", headers=headers, json=INVOICE)
    assert resp.status_code == 201, resp.text
    invoice_id = resp.json()["data"]["id"]

    detail = (await client.get(f"/api/invoices/{invoice_id}", headers=headers)).json()["data"]["invoice"]
    assert detail["grandTotal"] == 700.0
    assert detail["remainingAmount"] == 500.0
    assert detail["previousAmount"] == 99.0
    assert [p["total"] for p in detail["products"]] == [301.0, 300.0]  # computed on the server
    assert detail["products"][0]["price"] == 150.5

    # list + case-insensitive search + pagination
    for i in range(3):
        await client.post("/api/invoices", headers=headers, json={**INVOICE, "name": f"Other {i}"})
    listing = (await client.get("/api/invoices?page=1&limit=2", headers=headers)).json()["data"]
    assert listing["totalPages"] == 2 and listing["currentPage"] == 1 and len(listing["invoices"]) == 2
    found = (await client.get("/api/invoices?name=AHMED", headers=headers)).json()["data"]
    assert [i["id"] for i in found["invoices"]] == [invoice_id]

    # payment update recomputes the remaining amount
    resp = await client.put(
        "/api/invoices",
        headers=headers,
        json={"id": invoice_id, "paidAmount": 650, "paidAmountDate": "2025-05-01"},
    )
    assert resp.status_code == 200, resp.text
    detail = (await client.get(f"/api/invoices/{invoice_id}", headers=headers)).json()["data"]["invoice"]
    assert detail["paidAmount"] == 650.0 and detail["remainingAmount"] == 50.0

    over = await client.put(
        "/api/invoices", headers=headers, json={"id": invoice_id, "paidAmount": 701, "paidAmountDate": "2025-05-01"}
    )
    assert over.status_code == 400

    # PDF
    pdf = await client.get(f"/api/pdf?id={invoice_id}", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")


async def test_company_isolation(client):
    a = await login(client, "a@example.com")
    b = await login(client, "b@example.com")
    invoice_id = (await client.post("/api/invoices", headers=a, json=INVOICE)).json()["data"]["id"]

    assert (await client.get(f"/api/invoices/{invoice_id}", headers=b)).status_code == 404
    assert (await client.get(f"/api/pdf?id={invoice_id}", headers=b)).status_code == 404
    put = await client.put(
        "/api/invoices", headers=b, json={"id": invoice_id, "paidAmount": 1, "paidAmountDate": "2025-05-01"}
    )
    assert put.status_code == 404
    listing = (await client.get("/api/invoices", headers=b)).json()["data"]
    assert listing["invoices"] == [] and listing["totalPages"] == 0


async def test_invalid_invoice_payload(client):
    headers = await login(client, "a@example.com")
    resp = await client.post("/api/invoices", headers=headers, json={"name": "", "products": "x"})
    assert resp.status_code == 422
