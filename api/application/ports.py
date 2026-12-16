"""Output ports: interfaces the application needs, implemented by adapters."""

from abc import ABC, abstractmethod

from api.domain.models import Transaction


class TransactionRepository(ABC):
    @abstractmethod
    async def save(self, transaction: Transaction) -> None:
        """Persist a new transaction.

        Raises DuplicateTransactionError if the merchant already has a
        transaction for the same order_id.
        """

    @abstractmethod
    async def get_by_id(self, transaction_id: str) -> Transaction | None:
        """Return the transaction, or None if it does not exist."""
