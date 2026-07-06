from app.models import Market


def test_networth_sums_accounts_and_priced_holdings(client, monkeypatch):
    client.post(
        "/v1/accounts",
        json={
            "name": "永豐銀行",
            "institution": "永豐",
            "type": "deposit",
            "balance": 10000,
            "currency": "TWD",
        },
    )
    client.post(
        "/v1/accounts",
        json={
            "name": "美元帳戶",
            "institution": "花旗",
            "type": "deposit",
            "balance": 500,
            "currency": "USD",
        },
    )
    client.post("/v1/holdings", json={"symbol": "2330", "market": "TW", "quantity": 10})
    client.post("/v1/holdings", json={"symbol": "AAPL", "market": "US", "quantity": 2})

    def fake_get_price(symbol, market, client=None):
        return {"2330": 1000.0, "AAPL": 200.0}[symbol]

    monkeypatch.setattr("app.routers.networth.get_price", fake_get_price)

    resp = client.get("/v1/networth")
    assert resp.status_code == 200
    body = resp.json()
    assert body["accounts_total"] == {"TWD": 10000, "USD": 500}
    assert body["holdings_value"] == {"TWD": 10000.0, "USD": 400.0}
    assert body["total_by_currency"] == {"TWD": 20000.0, "USD": 900.0}


def test_networth_subtracts_loan_and_credit_card_balances(client):
    client.post(
        "/v1/accounts",
        json={"name": "永豐銀行", "institution": "永豐", "type": "deposit", "balance": 100000, "currency": "TWD"},
    )
    client.post(
        "/v1/accounts",
        json={"name": "房貸", "institution": "永豐", "type": "loan", "balance": 30000, "currency": "TWD"},
    )
    client.post(
        "/v1/accounts",
        json={"name": "信用卡", "institution": "玉山", "type": "credit_card", "balance": 5000, "currency": "TWD"},
    )

    resp = client.get("/v1/networth")
    body = resp.json()
    assert body["accounts_total"] == {"TWD": 100000 - 30000 - 5000}
    assert body["total_by_currency"] == {"TWD": 65000}


def test_networth_skips_holdings_with_unknown_price(client, monkeypatch):
    client.post("/v1/holdings", json={"symbol": "0000", "market": "TW", "quantity": 5})

    from app.services.prices import PriceNotFoundError

    def fake_get_price(symbol, market, client=None):
        raise PriceNotFoundError("not found")

    monkeypatch.setattr("app.routers.networth.get_price", fake_get_price)

    resp = client.get("/v1/networth")
    assert resp.status_code == 200
    assert resp.json()["holdings_value"] == {}
