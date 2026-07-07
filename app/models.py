import enum
from datetime import datetime, timezone

from sqlalchemy import Boolean, Enum, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

# 舊版固定 4 選項留著給推斷 is_liability 預設值用（沒有明確指定時，這兩個字串視為負債）；
# type 欄位本身已經改成自由文字，不再限制只能是這幾個值。
LEGACY_LIABILITY_TYPES = {"loan", "credit_card", "貸款", "信用卡"}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Market(str, enum.Enum):
    TW = "TW"
    US = "US"


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    institution: Mapped[str] = mapped_column(String, nullable=False)
    type: Mapped[str] = mapped_column(String, nullable=False)
    is_liability: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    balance: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String, nullable=False, default="TWD")
    updated_at: Mapped[datetime] = mapped_column(
        default=_utcnow, onupdate=_utcnow, nullable=False
    )
    notion_page_id: Mapped[str | None] = mapped_column(String, nullable=True)


class Holding(Base):
    __tablename__ = "holdings"

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String, nullable=False)
    market: Mapped[Market] = mapped_column(Enum(Market), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        default=_utcnow, onupdate=_utcnow, nullable=False
    )
    notion_page_id: Mapped[str | None] = mapped_column(String, nullable=True)
