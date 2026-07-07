from collections import defaultdict

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services.prices import PriceNotFoundError, get_price

router = APIRouter(tags=["networth"])

_MARKET_CURRENCY = {models.Market.TW: "TWD", models.Market.US: "USD"}


@router.get("/networth", response_model=schemas.NetworthOut)
def get_networth(db: Session = Depends(get_db)):
    # is_liability 是資料本身的欄位（新增時使用者自己講清楚或用舊規則推斷），
    # 淨值計算不用再對 type 字串做任何假設。
    accounts_total: dict[str, float] = defaultdict(float)
    for account in db.query(models.Account).all():
        sign = -1 if account.is_liability else 1
        accounts_total[account.currency] += sign * account.balance

    holdings_value: dict[str, float] = defaultdict(float)
    with httpx.Client(timeout=10) as client:
        for holding in db.query(models.Holding).all():
            try:
                price = get_price(holding.symbol, holding.market, client=client)
            except (PriceNotFoundError, httpx.HTTPError, ValueError, TypeError):
                # 單一持股的報價來源掛掉/資料格式異常，跳過這一筆，不要讓整個
                # /networth 因為一檔股票查不到價就回 500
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
