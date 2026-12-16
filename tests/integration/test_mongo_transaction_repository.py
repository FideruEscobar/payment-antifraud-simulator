"""Runs against the local MongoDB, in a separate database that is dropped afterwards."""

from decimal import Decimal

import pytest
from pymongo import AsyncMongoClient
from pymongo.errors import PyMongoError

from api.adapters.persistence.mongo_transaction_repository import MongoTransactionRepository
from api.config import get_settings
from api.domain.exceptions import DuplicateTransactionError
from api.domain.models import Card, CardBrand, Customer, Transaction

TEST_DB = "payment_antifraud_test"


def _transaction(order_id: str = "order-1") -> Transaction:
    return Transaction(
        merchant_id="merchant_001",
        order_id=order_id,
        amount=Decimal("1499.90"),
        currency="MXN",
        description="Wireless headphones",
        customer=Customer("cust_123", "jane.doe@example.com", "Jane Doe", "201.141.10.25", "MX"),
        card=Card("JANE DOE", "411111", "1111", CardBrand.VISA, 12, 2028),
    )


@pytest.fixture
async def repository():
    client = AsyncMongoClient(get_settings().mongo_uri, tz_aware=True, serverSelectionTimeoutMS=2000)
    try:
        await client.admin.command("ping")
    except PyMongoError:
        await client.close()
        pytest.skip("Local MongoDB is not available")
    await client.drop_database(TEST_DB)
    repo = MongoTransactionRepository(client[TEST_DB]["transactions"])
    await repo.ensure_indexes()
    yield repo
    await client.drop_database(TEST_DB)
    await client.close()


async def test_save_and_get_round_trip(repository):
    transaction = _transaction()

    await repository.save(transaction)
    stored = await repository.get_by_id(transaction.transaction_id)

    assert stored is not None
    assert stored.amount == Decimal("1499.90")
    assert stored.customer == transaction.customer
    assert stored.card == transaction.card
    assert stored.status == transaction.status
    assert stored.created_at.tzinfo is not None


async def test_get_unknown_returns_none(repository):
    assert await repository.get_by_id("missing") is None


async def test_duplicate_order_raises(repository):
    await repository.save(_transaction("order-dup"))

    with pytest.raises(DuplicateTransactionError):
        await repository.save(_transaction("order-dup"))
