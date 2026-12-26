from tests.conftest import login


async def test_item_crud(client):
    h = await login(client, "a@example.com")

    r = await client.post("/api/items", headers=h, json={"name": "  چینی   1kg ", "price": 150.5})
    assert r.status_code == 201, r.text
    sugar = r.json()["data"]
    assert sugar["name"] == "چینی 1kg" and sugar["price"] == 150.5

    await client.post("/api/items", headers=h, json={"name": "Basmati Rice", "price": 320})
    await client.post("/api/items", headers=h, json={"name": "aata", "price": 95})

    listing = (await client.get("/api/items", headers=h)).json()["data"]
    assert [i["name"] for i in listing["items"]] == ["aata", "Basmati Rice", "چینی 1kg"]  # sorted by name
    assert listing["total"] == 3

    found = (await client.get("/api/items?q=RICE", headers=h)).json()["data"]["items"]
    assert [i["name"] for i in found] == ["Basmati Rice"]
    found = (await client.get("/api/items?q=چینی", headers=h)).json()["data"]["items"]
    assert [i["id"] for i in found] == [sugar["id"]]

    r = await client.put(f"/api/items/{sugar['id']}", headers=h, json={"name": "چینی 1kg", "price": 160})
    assert r.status_code == 200 and r.json()["data"]["price"] == 160.0

    assert (await client.delete(f"/api/items/{sugar['id']}", headers=h)).status_code == 200
    assert (await client.get("/api/items", headers=h)).json()["data"]["total"] == 2


async def test_item_names_unique_per_company(client):
    a = await login(client, "a@example.com")
    b = await login(client, "b@example.com")

    first = (await client.post("/api/items", headers=a, json={"name": "Basmati Rice", "price": 1})).json()["data"]
    dup = await client.post("/api/items", headers=a, json={"name": "basmati  rice", "price": 2})
    assert dup.status_code == 409

    other = (await client.post("/api/items", headers=a, json={"name": "Daal", "price": 1})).json()["data"]
    clash = await client.put(f"/api/items/{other['id']}", headers=a, json={"name": "BASMATI RICE", "price": 1})
    assert clash.status_code == 409
    # renaming an item to itself (different case) is fine
    same = await client.put(f"/api/items/{first['id']}", headers=a, json={"name": "basmati rice", "price": 1})
    assert same.status_code == 200

    # another company can use the same name
    assert (await client.post("/api/items", headers=b, json={"name": "Basmati Rice", "price": 5})).status_code == 201


async def test_items_company_isolation(client):
    a = await login(client, "a@example.com")
    b = await login(client, "b@example.com")
    item = (await client.post("/api/items", headers=a, json={"name": "Ghee", "price": 500})).json()["data"]

    assert (await client.get("/api/items", headers=b)).json()["data"]["items"] == []
    assert (await client.put(f"/api/items/{item['id']}", headers=b, json={"name": "x", "price": 1})).status_code == 404
    assert (await client.delete(f"/api/items/{item['id']}", headers=b)).status_code == 404
    assert (await client.get("/api/items")).status_code == 401


async def test_item_validation(client):
    h = await login(client, "a@example.com")
    assert (await client.post("/api/items", headers=h, json={"name": "   ", "price": 1})).status_code == 422
    assert (await client.post("/api/items", headers=h, json={"name": "x", "price": -1})).status_code == 422
