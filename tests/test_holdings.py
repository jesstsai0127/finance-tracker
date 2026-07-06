def test_create_and_list_holding(client):
    payload = {"symbol": "2330", "market": "TW", "quantity": 100}
    resp = client.post("/v1/holdings", json=payload)
    assert resp.status_code == 201
    body = resp.json()
    assert body["symbol"] == "2330"
    assert body["quantity"] == 100

    listed = client.get("/v1/holdings").json()
    assert len(listed) == 1
    assert listed[0]["id"] == body["id"]


def test_patch_holding_quantity(client):
    created = client.post(
        "/v1/holdings", json={"symbol": "AAPL", "market": "US", "quantity": 10}
    ).json()

    resp = client.patch(f"/v1/holdings/{created['id']}", json={"quantity": 15})
    assert resp.status_code == 200
    assert resp.json()["quantity"] == 15


def test_patch_missing_holding_returns_404(client):
    resp = client.patch("/v1/holdings/999", json={"quantity": 1})
    assert resp.status_code == 404


def test_create_holding_without_quantity_defaults_to_zero(client):
    resp = client.post("/v1/holdings", json={"symbol": "0050", "market": "TW"})
    assert resp.status_code == 201
    assert resp.json()["quantity"] == 0


def test_delete_holding_removes_it(client):
    created = client.post(
        "/v1/holdings", json={"symbol": "2317", "market": "TW", "quantity": 20}
    ).json()

    resp = client.delete(f"/v1/holdings/{created['id']}")
    assert resp.status_code == 204
    assert client.get("/v1/holdings").json() == []


def test_delete_missing_holding_returns_404(client):
    resp = client.delete("/v1/holdings/999")
    assert resp.status_code == 404
