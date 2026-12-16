"""Input adapter: HTTP endpoints. Translate HTTP <-> use cases, no business logic."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse

from api.adapters.http.dependencies import get_transaction_service
from api.adapters.http.schemas import CreateTransactionRequest, ErrorResponse, TransactionResponse
from api.application.services import TransactionService

ServiceDep = Annotated[TransactionService, Depends(get_transaction_service)]

transactions_router = APIRouter(prefix="/api/v1/transactions", tags=["Transactions"])
health_router = APIRouter(tags=["Health"])


@transactions_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=TransactionResponse,
    summary="Create a payment transaction",
    description="Step 1 of the flow: registers an e-commerce transaction with status CREATED.",
    responses={409: {"model": ErrorResponse, "description": "Order already registered"}},
)
async def create_transaction(body: CreateTransactionRequest, service: ServiceDep) -> TransactionResponse:
    transaction = await service.create_transaction(body.to_domain())
    return TransactionResponse.from_domain(transaction)


@transactions_router.get(
    "/{transaction_id}",
    response_model=TransactionResponse,
    summary="Get a transaction by id",
    responses={404: {"model": ErrorResponse, "description": "Transaction not found"}},
)
async def get_transaction(transaction_id: UUID, service: ServiceDep) -> TransactionResponse:
    transaction = await service.get_transaction(str(transaction_id))
    return TransactionResponse.from_domain(transaction)


@health_router.get("/health", summary="Service and database status")
async def health(request: Request) -> JSONResponse:
    try:
        await request.app.state.mongo_client.admin.command("ping")
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unavailable", "database": "down"},
        )
    return JSONResponse(content={"status": "ok", "database": "up"})
