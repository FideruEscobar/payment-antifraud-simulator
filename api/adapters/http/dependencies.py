from fastapi import Request

from api.application.services import TransactionService


def get_transaction_service(request: Request) -> TransactionService:
    """The repository is created once at startup (see api.main.lifespan)."""
    return TransactionService(request.app.state.transaction_repository)
