from collections import defaultdict

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services.prices import PriceNotFoundError, get_price

router = APIRouter(tags=["networth"])

_MARKET_CURRENCY = {models.Market.TW: "TWD", models.Market.US: "USD"}

# loan/credit_card 的 balance 代表「欠多少錢」（負債），要從淨值扣掉；
# deposit/cash 的 balance 代表「有多少錢」（資產），要加進淨值。
_LIABILITY_TYPES = {models.AccountType.loan, models.AccountType.credit_card}


@router.get("/networth", response_model=schemas.NetworthOut)
def get_networth(db: Session = Depends(get_db)):
    accounts_total: dict[str, float] = defaultdict(float)
    for account in db.query(models.Account).all():
        sign = -1 if account.type in _LIABILITY_TYPES else 1
        accounts_total[account.currency] += sign * account.balance

    holdings_value: dict[str, float] = defaultdict(float)
    with httpx.Client(timeout=10) as client:
        for holding in db.query(models.Holding).all():
            try:
                price = get_price(holding.symbol, holding.market, client=client)
            except PriceNotFoundError:
                continue
            currency = _MARKET_CURRENCY[holding.market]
            holdings_value[currency] += price * holding.quantity

    total_by_currency: dict[str, float] = defaultdict(float)
    for currency, amount in accounts_total.items():
        total_by_currency[currency] += amount
    for currency, amount in holdings_value.items():
        total_by_currency[currency] += amount

    return schemas.NetworthOut(
        total_by_currency=dict(total_by_currency),
        accounts_total=dict(accounts_total),
        holdings_value=dict(holdings_value),
    )
