"""Output adapter: implements TransactionRepository with MongoDB (PyMongo async API)."""

from typing import Any

from bson.decimal128 import Decimal128
from pymongo import ASCENDING
from pymongo.asynchronous.collection import AsyncCollection
from pymongo.errors import DuplicateKeyError

from api.application.ports import TransactionRepository
from api.domain.exceptions import DuplicateTransactionError
from api.domain.models import Card, CardBrand, Customer, Transaction, TransactionStatus

COLLECTION_NAME = "transactions"


class MongoTransactionRepository(TransactionRepository):
    def __init__(self, collection: AsyncCollection) -> None:
        self._collection = collection

    async def ensure_indexes(self) -> None:
        # One transaction per (merchant, order): protects against double charges.
        await self._collection.create_index(
            [("merchant_id", ASCENDING), ("order_id", ASCENDING)],
            unique=True,
            name="uniq_merchant_order",
        )

    async def save(self, transaction: Transaction) -> None:
        try:
            await self._collection.insert_one(_to_document(transaction))
        except DuplicateKeyError as exc:
            raise DuplicateTransactionError(transaction.merchant_id, transaction.order_id) from exc

    async def get_by_id(self, transaction_id: str) -> Transaction | None:
        document = await self._collection.find_one({"_id": transaction_id})
        return _to_entity(document) if document else None


def _to_document(transaction: Transaction) -> dict[str, Any]:
    customer = transaction.customer
    card = transaction.card
    return {
        "_id": transaction.transaction_id,
        "merchant_id": transaction.merchant_id,
        "order_id": transaction.order_id,
        # Decimal128 keeps exact money values (no float rounding).
        "amount": Decimal128(transaction.amount),
        "currency": transaction.currency,
        "description": transaction.description,
        "status": transaction.status.value,
        "customer": {
            "customer_id": customer.customer_id,
            "email": customer.email,
            "full_name": customer.full_name,
            "ip_address": customer.ip_address,
            "country": customer.country,
        },
        "card": {
            "holder_name": card.holder_name,
            "bin": card.bin,
            "last_four": card.last_four,
            "brand": card.brand.value,
            "expiration_month": card.expiration_month,
            "expiration_year": card.expiration_year,
        },
        "created_at": transaction.created_at,
        "updated_at": transaction.updated_at,
    }


def _to_entity(document: dict[str, Any]) -> Transaction:
    card = document["card"]
    return Transaction(
        transaction_id=document["_id"],
        merchant_id=document["merchant_id"],
        order_id=document["order_id"],
        amount=document["amount"].to_decimal(),
        currency=document["currency"],
        description=document.get("description"),
        status=TransactionStatus(document["status"]),
        customer=Customer(**document["customer"]),
        card=Card(**{**card, "brand": CardBrand(card["brand"])}),
        created_at=document["created_at"],
        updated_at=document["updated_at"],
    )
