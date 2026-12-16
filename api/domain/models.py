"""Domain entities. Pure Python: no FastAPI, Pydantic or MongoDB imports."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import uuid4


class TransactionStatus(StrEnum):
    CREATED = "CREATED"


class CardBrand(StrEnum):
    VISA = "VISA"
    MASTERCARD = "MASTERCARD"
    AMEX = "AMEX"


@dataclass(frozen=True)
class Customer:
    customer_id: str
    email: str
    full_name: str
    ip_address: str
    country: str


@dataclass(frozen=True)
class Card:
    """Only non-sensitive card data is kept: never the full card number or CVV."""

    holder_name: str
    bin: str
    last_four: str
    brand: CardBrand
    expiration_month: int
    expiration_year: int


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass
class Transaction:
    merchant_id: str
    order_id: str
    amount: Decimal
    currency: str
    customer: Customer
    card: Card
    description: str | None = None
    transaction_id: str = field(default_factory=lambda: str(uuid4()))
    status: TransactionStatus = TransactionStatus.CREATED
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        # Money always with 2 decimals: 250.5 -> 250.50
        self.amount = self.amount.quantize(Decimal("0.01"))
        if self.updated_at is None:
            self.updated_at = self.created_at
