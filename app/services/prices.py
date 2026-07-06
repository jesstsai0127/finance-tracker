import httpx

from app.models import Market

TWSE_STOCK_DAY_ALL_URL = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"

_YAHOO_HEADERS = {"User-Agent": "Mozilla/5.0"}


class PriceNotFoundError(Exception):
    pass


def _get_tw_price(symbol: str, client: httpx.Client) -> float:
    code = symbol.removesuffix(".TW")
    resp = client.get(TWSE_STOCK_DAY_ALL_URL)
    resp.raise_for_status()
    for row in resp.json():
        if row.get("Code") == code:
            return float(row["ClosingPrice"])
    raise PriceNotFoundError(f"no TWSE closing price found for {symbol}")


def _get_us_price(symbol: str, client: httpx.Client) -> float:
    url = YAHOO_CHART_URL.format(symbol=symbol)
    resp = client.get(url, headers=_YAHOO_HEADERS, params={"range": "1d", "interval": "1d"})
    resp.raise_for_status()
    data = resp.json()
    try:
        return float(data["chart"]["result"][0]["meta"]["regularMarketPrice"])
    except (KeyError, IndexError, TypeError) as exc:
        raise PriceNotFoundError(f"no Yahoo Finance price found for {symbol}") from exc


def get_price(symbol: str, market: Market, client: httpx.Client | None = None) -> float:
    owns_client = client is None
    client = client or httpx.Client(timeout=10)
    try:
        if market == Market.TW:
            return _get_tw_price(symbol, client)
        if market == Market.US:
            return _get_us_price(symbol, client)
        raise ValueError(f"unsupported market: {market}")
    finally:
        if owns_client:
            client.close()
