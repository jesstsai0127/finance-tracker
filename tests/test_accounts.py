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


def test_legacy_loan_and_credit_card_types_default_to_liability(client):
    loan = client.post(
        "/v1/accounts",
        json={"name": "房貸", "institution": "永豐", "type": "loan", "balance": 1000},
    ).json()
    assert loan["is_liability"] is True

    credit_card = client.post(
        "/v1/accounts",
        json={"name": "信用卡", "institution": "玉山", "type": "credit_card", "balance": 1000},
    ).json()
    assert credit_card["is_liability"] is True


def test_legacy_deposit_and_cash_types_default_to_asset(client):
    resp = client.post(
        "/v1/accounts",
        json={"name": "永豐銀行", "institution": "永豐", "type": "deposit", "balance": 1000},
    )
    assert resp.json()["is_liability"] is False


def test_free_text_type_requires_explicit_is_liability(client):
    resp = client.post(
        "/v1/accounts",
        json={"name": "台北的房子", "institution": "不動產", "type": "房地產", "balance": 15000000},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["type"] == "房地產"
    assert body["is_liability"] is False


def test_free_text_type_can_be_explicitly_marked_liability(client):
    resp = client.post(
        "/v1/accounts",
        json={
            "name": "信貸",
            "institution": "永豐",
            "type": "信用貸款",
            "balance": 200000,
            "is_liability": True,
        },
    )
    assert resp.json()["is_liability"] is True
