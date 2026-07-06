import httpx
import pytest

from app.models import Market
from app.services.prices import PriceNotFoundError, get_price


def _client_with_response(json_body, status_code=200):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=json_body)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_get_tw_price_parses_stock_day_all():
    fake_response = [
        {"Code": "2317", "ClosingPrice": "150.00"},
        {"Code": "2330", "ClosingPrice": "1000.50"},
    ]
    client = _client_with_response(fake_response)
    price = get_price("2330", Market.TW, client=client)
    assert price == 1000.50


def test_get_tw_price_strips_tw_suffix():
    fake_response = [{"Code": "2330", "ClosingPrice": "999.0"}]
    client = _client_with_response(fake_response)
    price = get_price("2330.TW", Market.TW, client=client)
    assert price == 999.0


def test_get_tw_price_raises_when_code_not_found():
    client = _client_with_response([{"Code": "9999", "ClosingPrice": "1.0"}])
    with pytest.raises(PriceNotFoundError):
        get_price("2330", Market.TW, client=client)


def test_get_us_price_parses_yahoo_chart():
    fake_response = {
        "chart": {"result": [{"meta": {"regularMarketPrice": 234.56}}]}
    }
    client = _client_with_response(fake_response)
    price = get_price("AAPL", Market.US, client=client)
    assert price == 234.56


def test_get_us_price_raises_on_malformed_response():
    client = _client_with_response({"chart": {"result": []}})
    with pytest.raises(PriceNotFoundError):
        get_price("AAPL", Market.US, client=client)
