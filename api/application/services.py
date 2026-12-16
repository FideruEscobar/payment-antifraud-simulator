"""Use cases. Depend only on the domain and on ports, never on adapters."""

from api.application.ports import TransactionRepository
from api.domain.exceptions import TransactionNotFoundError
from api.domain.models import Transaction


class TransactionService:
    def __init__(self, repository: TransactionRepository) -> None:
        self._repository = repository

    async def create_transaction(self, transaction: Transaction) -> Transaction:
        """Step 1 of the flow: register the transaction with status CREATED."""
        await self._repository.save(transaction)
        return transaction

    async def get_transaction(self, transaction_id: str) -> Transaction:
        transaction = await self._repository.get_by_id(transaction_id)
        if transaction is None:
            raise TransactionNotFoundError(transaction_id)
        return transaction
