"""Request/response contracts of the HTTP API (Pydantic). Validate format only;
business rules (e.g. expired card) belong to the pre-validation step."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, IPvAnyAddress

from api.domain.models import Card, CardBrand, Customer, Transaction, TransactionStatus

NonEmptyId = Annotated[str, Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_\-]+$")]

_EXAMPLE_REQUEST = {
    "merchant_id": "merchant_001",
    "order_id": "order-2026-0001",
    "amount": "1499.90",
    "currency": "MXN",
    "description": "Wireless headphones",
    "customer": {
        "customer_id": "cust_123",
        "email": "jane.doe@example.com",
        "full_name": "Jane Doe",
        "ip_address": "201.141.10.25",
        "country": "MX",
    },
    "card": {
        "holder_name": "JANE DOE",
        "bin": "411111",
        "last_four": "1111",
        "brand": "VISA",
        "expiration_month": 12,
        "expiration_year": 2028,
    },
}


class CustomerSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    customer_id: NonEmptyId = Field(description="Customer identifier in the merchant's system")
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=120)
    ip_address: IPvAnyAddress = Field(description="IP address the purchase was made from")
    country: str = Field(pattern=r"^[A-Z]{2}$", description="ISO 3166-1 alpha-2 code, e.g. MX")


class CardSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    holder_name: str = Field(min_length=1, max_length=120)
    bin: str = Field(pattern=r"^\d{6,8}$", description="First 6-8 digits of the card")
    last_four: str = Field(pattern=r"^\d{4}$", description="Last 4 digits of the card")
    brand: CardBrand
    expiration_month: int = Field(ge=1, le=12)
    expiration_year: int = Field(ge=2000, le=2100)


class CreateTransactionRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        json_schema_extra={"examples": [_EXAMPLE_REQUEST]},
    )

    merchant_id: NonEmptyId
    order_id: NonEmptyId = Field(description="Unique per merchant; a repeated order is rejected")
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2, description="Amount to charge")
    currency: str = Field(pattern=r"^[A-Z]{3}$", description="ISO 4217 code, e.g. MXN")
    description: str | None = Field(default=None, max_length=255)
    customer: CustomerSchema
    card: CardSchema

    def to_domain(self) -> Transaction:
        return Transaction(
            merchant_id=self.merchant_id,
            order_id=self.order_id,
            amount=self.amount,
            currency=self.currency,
            description=self.description,
            customer=Customer(**{**self.customer.model_dump(), "ip_address": str(self.customer.ip_address)}),
            card=Card(**self.card.model_dump()),
        )


class TransactionResponse(BaseModel):
    transaction_id: str
    status: TransactionStatus
    merchant_id: str
    order_id: str
    amount: Decimal = Field(description="Serialized as a string to keep exact decimals")
    currency: str
    description: str | None
    customer: CustomerSchema
    card: CardSchema
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, transaction: Transaction) -> "TransactionResponse":
        return cls(
            transaction_id=transaction.transaction_id,
            status=transaction.status,
            merchant_id=transaction.merchant_id,
            order_id=transaction.order_id,
            amount=transaction.amount,
            currency=transaction.currency,
            description=transaction.description,
            customer=CustomerSchema(**vars(transaction.customer)),
            card=CardSchema(**vars(transaction.card)),
            created_at=transaction.created_at,
            updated_at=transaction.updated_at,
        )


class ErrorResponse(BaseModel):
    detail: str
