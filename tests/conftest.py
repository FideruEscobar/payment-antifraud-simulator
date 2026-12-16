import copy

import pytest
from fastapi.testclient import TestClient

from api.adapters.http.dependencies import get_transaction_service
from api.application.ports import TransactionRepository
from api.application.services import TransactionService
from api.config import Settings
from api.domain.exceptions import DuplicateTransactionError
from api.domain.models import Transaction
from api.main import create_app

VALID_PAYLOAD = {
    "merchant_id": "merchant_001",
    "order_id": "order-0001",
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


class InMemoryTransactionRepository(TransactionRepository):
    """Fake adapter: shows the application does not depend on MongoDB."""

    def __init__(self) -> None:
        self.items: dict[str, Transaction] = {}

    async def save(self, transaction: Transaction) -> None:
        for existing in self.items.values():
            if (existing.merchant_id, existing.order_id) == (transaction.merchant_id, transaction.order_id):
                raise DuplicateTransactionError(transaction.merchant_id, transaction.order_id)
        self.items[transaction.transaction_id] = transaction

    async def get_by_id(self, transaction_id: str) -> Transaction | None:
        return self.items.get(transaction_id)


@pytest.fixture
def payload() -> dict:
    return copy.deepcopy(VALID_PAYLOAD)


@pytest.fixture
def repository() -> InMemoryTransactionRepository:
    return InMemoryTransactionRepository()


@pytest.fixture
def client(repository: InMemoryTransactionRepository) -> TestClient:
    # No `with` block: the lifespan (MongoDB connection) is not started.
    app = create_app(Settings())
    app.dependency_overrides[get_transaction_service] = lambda: TransactionService(repository)
    return TestClient(app)
