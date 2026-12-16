class DomainError(Exception):
    """Base class for business errors."""


class TransactionNotFoundError(DomainError):
    def __init__(self, transaction_id: str) -> None:
        self.transaction_id = transaction_id
        super().__init__(f"Transaction '{transaction_id}' was not found")


class DuplicateTransactionError(DomainError):
    def __init__(self, merchant_id: str, order_id: str) -> None:
        self.merchant_id = merchant_id
        self.order_id = order_id
        super().__init__(
            f"A transaction for order '{order_id}' already exists for merchant '{merchant_id}'"
        )
