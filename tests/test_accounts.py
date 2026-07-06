def test_create_and_list_account(client):
    payload = {
        "name": "永豐銀行",
        "institution": "永豐",
        "type": "deposit",
        "balance": 10000,
        "currency": "TWD",
    }
    resp = client.post("/v1/accounts", json=payload)
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "永豐銀行"
    assert body["balance"] == 10000

    listed = client.get("/v1/accounts").json()
    assert len(listed) == 1
    assert listed[0]["id"] == body["id"]


def test_patch_account_updates_only_given_fields(client):
    created = client.post(
        "/v1/accounts",
        json={
            "name": "玉山銀行",
            "institution": "玉山",
            "type": "deposit",
            "balance": 5000,
            "currency": "TWD",
        },
    ).json()

    resp = client.patch(f"/v1/accounts/{created['id']}", json={"balance": 7000})
    assert resp.status_code == 200
    body = resp.json()
    assert body["balance"] == 7000
    assert body["name"] == "玉山銀行"


def test_patch_missing_account_returns_404(client):
    resp = client.patch("/v1/accounts/999", json={"balance": 1})
    assert resp.status_code == 404


def test_create_account_without_balance_defaults_to_zero(client):
    resp = client.post(
        "/v1/accounts",
        json={"name": "現金", "institution": "自己", "type": "cash"},
    )
    assert resp.status_code == 201
    assert resp.json()["balance"] == 0


def test_delete_account_removes_it(client):
    created = client.post(
        "/v1/accounts",
        json={
            "name": "台新銀行",
            "institution": "台新",
            "type": "deposit",
            "balance": 1000,
            "currency": "TWD",
        },
    ).json()

    resp = client.delete(f"/v1/accounts/{created['id']}")
    assert resp.status_code == 204
    assert client.get("/v1/accounts").json() == []


def test_delete_missing_account_returns_404(client):
    resp = client.delete("/v1/accounts/999")
    assert resp.status_code == 404
