"""Edge cases for every amount-related operation."""
import json

from tests.conftest import login


def invoice(**overrides):
    body = {
        "name": "Customer",
        "date": "2025-06-01T00:00:00.000Z",
        "products": [{"item": "x", "quantity": 1, "price": 100}],
        "currentTotal": 100,
        "previousAmount": 0,
        "grandTotal": 100,
        "paidAmount": 0,
        "paidAmountDate": "2025-06-01T00:00:00.000Z",
        "remainingAmount": 100,
    }
    body.update(overrides)
    return body


async def create(client, headers, **overrides):
    return await client.post("/api/invoices", headers=headers, json=invoice(**overrides))


async def detail(client, headers, invoice_id):
    resp = await client.get(f"/api/invoices/{invoice_id}", headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()["data"]["invoice"]


# ---------- floating point from the browser ----------

async def test_float_noise_from_browser_is_accepted(client):
    """JS sends 0.1 * 3 = 0.30000000000000004 and 1.1 * 3 = 3.3000000000000003 in totals."""
    h = await login(client, "a@example.com")
    r = await create(
        client, h,
        products=[{"item": "a", "quantity": 3, "price": 0.1}, {"item": "b", "quantity": 3, "price": 1.1}],
        currentTotal=0.30000000000000004 + 3.3000000000000003,
        grandTotal=0.30000000000000004 + 3.3000000000000003,
        paidAmount=0.30000000000000004,
    )
    assert r.status_code == 201, r.text
    d = await detail(client, h, r.json()["data"]["id"])
    assert [p["total"] for p in d["products"]] == [0.3, 3.3]
    assert d["currentTotal"] == 3.6 and d["grandTotal"] == 3.6
    assert d["paidAmount"] == 0.3 and d["remainingAmount"] == 3.3


async def test_prices_round_half_up_to_paisa(client):
    h = await login(client, "a@example.com")
    r = await create(
        client, h,
        products=[
            {"item": "a", "quantity": 1, "price": 1.005},   # -> 1.01
            {"item": "b", "quantity": 1, "price": 2.675},   # -> 2.68 (float repr is 2.675)
            {"item": "c", "quantity": 3, "price": 33.333},  # rate 33.33 -> amount 99.99
            {"item": "d", "quantity": 1, "price": 0.004},   # -> 0.00
        ],
    )
    assert r.status_code == 201, r.text
    d = await detail(client, h, r.json()["data"]["id"])
    assert [(p["price"], p["total"]) for p in d["products"]] == [(1.01, 1.01), (2.68, 2.68), (33.33, 99.99), (0.0, 0.0)]
    assert d["currentTotal"] == 103.68  # 1.01 + 2.68 + 99.99 + 0
    assert d["grandTotal"] == 103.68


# ---------- server is the source of truth for totals ----------

async def test_server_recomputes_totals_ignoring_client(client):
    h = await login(client, "a@example.com")
    r = await create(
        client, h,
        products=[{"item": "a", "quantity": 2, "price": 250}, {"item": "b", "quantity": 1, "price": 99.5}],
        previousAmount=400,
        currentTotal=1,        # wrong on purpose
        grandTotal=5,          # wrong on purpose
        remainingAmount=12345, # wrong on purpose
        paidAmount=200,
    )
    assert r.status_code == 201, r.text
    d = await detail(client, h, r.json()["data"]["id"])
    assert d["currentTotal"] == 599.5
    assert d["grandTotal"] == 999.5
    assert d["remainingAmount"] == 799.5


async def test_paid_more_than_recomputed_total_rejected(client):
    """Client claims grandTotal 1000 but items only add up to 100: paying 500 must be refused."""
    h = await login(client, "a@example.com")
    r = await create(client, h, grandTotal=1000, currentTotal=1000, paidAmount=500)
    assert r.status_code == 400


async def test_exact_full_payment_and_previous_balance_only(client):
    h = await login(client, "a@example.com")
    full = await create(client, h, paidAmount=100)
    assert full.status_code == 201
    assert (await detail(client, h, full.json()["data"]["id"]))["remainingAmount"] == 0

    # no items, only a carried-forward balance
    only_prev = await create(client, h, products=[], previousAmount=750.25, paidAmount=0.25)
    assert only_prev.status_code == 201, only_prev.text
    d = await detail(client, h, only_prev.json()["data"]["id"])
    assert (d["currentTotal"], d["grandTotal"], d["remainingAmount"]) == (0, 750.25, 750.0)


async def test_zero_quantity_and_zero_price_items(client):
    h = await login(client, "a@example.com")
    r = await create(client, h, products=[{"item": "free", "quantity": 5, "price": 0}, {"item": "none", "quantity": 0, "price": 80}])
    assert r.status_code == 201, r.text
    d = await detail(client, h, r.json()["data"]["id"])
    assert d["grandTotal"] == 0 and [p["total"] for p in d["products"]] == [0, 0]


# ---------- invalid amounts are rejected cleanly (never a 500) ----------

async def test_negative_amounts_rejected(client):
    h = await login(client, "a@example.com")
    for bad in (
        {"products": [{"item": "a", "quantity": 1, "price": -1}]},
        {"products": [{"item": "a", "quantity": -2, "price": 10}]},
        {"previousAmount": -5},
        {"paidAmount": -0.01},
    ):
        r = await create(client, h, **bad)
        assert r.status_code == 422, (bad, r.status_code, r.text)


async def test_fractional_quantity_rejected(client):
    h = await login(client, "a@example.com")
    r = await create(client, h, products=[{"item": "a", "quantity": 1.5, "price": 10}])
    assert r.status_code == 422


async def test_nan_and_infinity_rejected(client):
    h = await login(client, "a@example.com")
    for value in ("NaN", "Infinity", "-Infinity"):
        body = json.dumps(invoice()).replace('"price": 100', f'"price": {value}')
        r = await client.post("/api/invoices", headers={**h, "Content-Type": "application/json"}, content=body)
        assert r.status_code in (400, 422), (value, r.status_code, r.text)


async def test_huge_amounts_rejected_not_500(client):
    h = await login(client, "a@example.com")
    for bad in (
        {"products": [{"item": "a", "quantity": 1, "price": 1e30}]},
        {"products": [{"item": "a", "quantity": 10**9, "price": 10**9}]},
        {"previousAmount": 10**20},
        {"products": [{"item": "a", "quantity": 999999, "price": 999999999}] * 50},
    ):
        r = await create(client, h, **bad)
        assert r.status_code in (400, 422), (bad, r.status_code, r.text[:200])


async def test_blank_names_rejected(client):
    h = await login(client, "a@example.com")
    assert (await create(client, h, name="   ")).status_code == 422
    r = await client.put("/api/settings", headers=h, json={"name": "  "})
    assert r.status_code == 422
    r = await client.post("/api/items", headers=h, json={"name": "\t", "price": 1})
    assert r.status_code == 422


# ---------- payments ----------

async def test_payment_updates(client):
    h = await login(client, "a@example.com")
    inv = (await create(client, h, products=[{"item": "a", "quantity": 3, "price": 33.33}])).json()["data"]["id"]  # 99.99

    async def pay(amount, date="2025-07-01"):
        return await client.put("/api/invoices", headers=h, json={"id": inv, "paidAmount": amount, "paidAmountDate": date})

    assert (await pay(99.99)).status_code == 200
    assert (await detail(client, h, inv))["remainingAmount"] == 0
    assert (await pay(100)).status_code == 400            # over by 0.01
    assert (await pay(99.994)).status_code == 200          # rounds to 99.99
    assert (await pay(0)).status_code == 200               # payment removed
    d = await detail(client, h, inv)
    assert (d["paidAmount"], d["remainingAmount"]) == (0, 99.99)
    assert (await pay(33.3 + 33.3)).status_code == 200     # 66.6 with float noise
    d = await detail(client, h, inv)
    assert (d["paidAmount"], d["remainingAmount"]) == (66.6, 33.39)
    assert (await pay(-1)).status_code == 422
    assert (await pay(10, "not-a-date")).status_code == 422
    assert d["paidAmountDate"].startswith("2025-07-01")
    missing = await client.put("/api/invoices", headers=h, json={"id": 999999, "paidAmount": 1, "paidAmountDate": "2025-07-01"})
    assert missing.status_code == 404


# ---------- search, lists, settings, PDF ----------

async def test_search_treats_wildcards_literally(client):
    h = await login(client, "a@example.com")
    await create(client, h, name="Ali 50% off")
    await create(client, h, name="Ali 500 shop")
    await create(client, h, name="A_B traders")
    await create(client, h, name="AxB traders")
    names = lambda r: sorted(i["name"] for i in r.json()["data"]["invoices"])  # noqa: E731
    assert names(await client.get("/api/invoices?name=50%25", headers=h)) == ["Ali 50% off"]
    assert names(await client.get("/api/invoices?name=A_B", headers=h)) == ["A_B traders"]

    await client.post("/api/items", headers=h, json={"name": "Rice 100%", "price": 1})
    await client.post("/api/items", headers=h, json={"name": "Rice 1000", "price": 1})
    items = (await client.get("/api/items?q=100%25", headers=h)).json()["data"]["items"]
    assert [i["name"] for i in items] == ["Rice 100%"]


async def test_list_pages_beyond_end(client):
    h = await login(client, "a@example.com")
    for _ in range(3):
        await create(client, h)
    data = (await client.get("/api/invoices?page=5&limit=2", headers=h)).json()["data"]
    assert data["invoices"] == [] and data["totalPages"] == 2 and data["total"] == 3
    assert (await client.get("/api/invoices?page=0", headers=h)).status_code == 422
    assert (await client.get("/api/invoices?limit=1000", headers=h)).status_code == 422


async def test_logo_size_limited(client):
    h = await login(client, "a@example.com")
    huge = "data:image/png;base64," + "A" * 5_000_000
    assert (await client.put("/api/settings", headers=h, json={"logo": huge})).status_code == 422


async def test_pdf_edge_cases(client):
    h = await login(client, "a@example.com")
    # broken logo must not break the PDF
    await client.put("/api/settings", headers=h, json={"logo": "data:image/png;base64,bm90IGFuIGltYWdl", "contacts": []})
    many = [{"item": f"آئٹم نمبر {i} " + "طویل نام " * (i % 5), "quantity": i % 7, "price": (i * 37) % 500 + 0.5} for i in range(150)]
    inv = (await create(client, h, name="بہت لمبا نام " * 10, products=many, previousAmount=12345.67, paidAmount=1)).json()["data"]["id"]
    pdf = await client.get(f"/api/pdf?id={inv}", headers=h)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert pdf.content.count(b"/Type /Page\n") + pdf.content.count(b"/Type /Page ") >= 2 or b"/Count " in pdf.content

    empty = (await create(client, h, products=[], previousAmount=10)).json()["data"]["id"]
    assert (await client.get(f"/api/pdf?id={empty}", headers=h)).status_code == 200
    assert (await client.get("/api/pdf?id=999999", headers=h)).status_code == 404
    assert (await client.get("/api/pdf?id=0", headers=h)).status_code == 422
    assert (await client.get("/api/pdf?id=abc", headers=h)).status_code == 422


async def test_item_prices_round(client):
    h = await login(client, "a@example.com")
    r = await client.post("/api/items", headers=h, json={"name": "Oil", "price": 559.995})
    assert r.status_code == 201, r.text
    assert r.json()["data"]["price"] == 560.0
    assert (await client.post("/api/items", headers=h, json={"name": "Big", "price": 1e30})).status_code == 422


def test_parse_money_boundaries():
    from decimal import Decimal

    import pytest

    from app.schemas.base import parse_money

    assert parse_money(9999999999.994) == Decimal("9999999999.99")  # rounds onto the limit
    assert parse_money(-0.004) == Decimal("0.00") and str(parse_money(-0.004)) == "0.00"
    assert parse_money("1e3") == Decimal("1000.00")
    for bad in ("abc", "", True, float("nan"), float("inf"), "1e30", 9999999999.995, "1e999999"):
        with pytest.raises(ValueError):
            parse_money(bad)


async def test_amount_limit_boundary(client):
    h = await login(client, "a@example.com")
    ok = await create(client, h, products=[], previousAmount=9999999999.99)
    assert ok.status_code == 201, ok.text
    over = await create(client, h, products=[{"item": "a", "quantity": 1, "price": 0.01}], previousAmount=9999999999.99)
    assert over.status_code == 400  # each amount is valid, but the total exceeds the limit
    assert "must not be more than" in over.json()["message"]


async def test_validation_errors_are_readable(client):
    h = await login(client, "a@example.com")
    r = await create(client, h, products=[{"item": "a", "quantity": 1, "price": -5}])
    body = r.json()
    assert r.status_code == 422 and body["success"] == 0
    assert body["message"].startswith("products.0.price:")
