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
