"""Manual verification against the real TWSE/Yahoo Finance endpoints.

Not part of the pytest suite (network calls to third-party services aren't
reliable enough for CI). Run manually after touching app/services/prices.py:

    python scripts/verify_prices.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models import Market
from app.services.prices import PriceNotFoundError, get_price

CHECKS = [
    ("2330", Market.TW, "TSMC"),
    ("2317", Market.TW, "Hon Hai"),
    ("AAPL", Market.US, "Apple"),
    ("MSFT", Market.US, "Microsoft"),
]


def main() -> int:
    failures = 0
    for symbol, market, label in CHECKS:
        try:
            price = get_price(symbol, market)
            print(f"OK   {market.value} {symbol} ({label}): {price}")
        except PriceNotFoundError as exc:
            failures += 1
            print(f"FAIL {market.value} {symbol} ({label}): {exc}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
