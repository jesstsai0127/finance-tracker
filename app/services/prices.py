import time

import httpx

from app.models import Market

TWSE_STOCK_DAY_ALL_URL = "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL"
YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"

_YAHOO_HEADERS = {"User-Agent": "Mozilla/5.0"}

# TWSE 沒有查單一股票的 API，只有整批的股價清單，一次網worth計算裡有多檔台股持股時
# 不該每檔都重新下載一次整份清單（好幾 MB）；短 TTL 快取換取同一次請求內只抓一次，
# 又不會讓價格資料放到隔天還在用。
_TW_CACHE_TTL_SECONDS = 60
_tw_price_cache: dict[str, float] | None = None
_tw_price_cache_at: float = 0.0


class PriceNotFoundError(Exception):
    pass


def _fetch_tw_prices(client: httpx.Client) -> dict[str, float]:
    global _tw_price_cache, _tw_price_cache_at
    now = time.monotonic()
    if _tw_price_cache is not None and now - _tw_price_cache_at < _TW_CACHE_TTL_SECONDS:
        return _tw_price_cache

    resp = client.get(TWSE_STOCK_DAY_ALL_URL)
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, list):
        raise PriceNotFoundError(f"unexpected TWSE response shape: {type(data).__name__}")

    _tw_price_cache = {
        row["Code"]: float(row["ClosingPrice"])
        for row in data
        if isinstance(row, dict) and "Code" in row and "ClosingPrice" in row
    }
    _tw_price_cache_at = now
    return _tw_price_cache


def _get_tw_price(symbol: str, client: httpx.Client) -> float:
    code = symbol.removesuffix(".TW").removesuffix(".tw")
    prices = _fetch_tw_prices(client)
    if code not in prices:
        raise PriceNotFoundError(f"no TWSE closing price found for {symbol}")
    return prices[code]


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
