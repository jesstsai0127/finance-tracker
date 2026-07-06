from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models import AccountType, Market


class AccountBase(BaseModel):
    name: str
    institution: str
    type: AccountType
    balance: float = 0
    currency: str = "TWD"


class AccountCreate(AccountBase):
    pass


class AccountUpdate(BaseModel):
    name: str | None = None
    institution: str | None = None
    type: AccountType | None = None
    balance: float | None = None
    currency: str | None = None


class AccountOut(AccountBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    updated_at: datetime


class HoldingBase(BaseModel):
    symbol: str
    market: Market
    quantity: float = 0


class HoldingCreate(HoldingBase):
    pass


class HoldingUpdate(BaseModel):
    symbol: str | None = None
    market: Market | None = None
    quantity: float | None = None


class HoldingOut(HoldingBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    updated_at: datetime


class NetworthOut(BaseModel):
    total_by_currency: dict[str, float]
    accounts_total: dict[str, float]
    holdings_value: dict[str, float]
