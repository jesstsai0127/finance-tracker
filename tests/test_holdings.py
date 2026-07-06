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
