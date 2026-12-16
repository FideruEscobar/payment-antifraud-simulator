"""Composition root: builds the FastAPI app and wires adapters to the application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from pymongo import AsyncMongoClient

from api.adapters.http.routes import health_router, transactions_router
from api.adapters.persistence.mongo_transaction_repository import (
    COLLECTION_NAME,
    MongoTransactionRepository,
)
from api.config import Settings, get_settings
from api.domain.exceptions import DuplicateTransactionError, TransactionNotFoundError


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        client: AsyncMongoClient = AsyncMongoClient(settings.mongo_uri, tz_aware=True)
        await client.admin.command("ping")  # fail fast if MongoDB is not reachable
        repository = MongoTransactionRepository(client[settings.mongo_db][COLLECTION_NAME])
        await repository.ensure_indexes()
        app.state.mongo_client = client
        app.state.transaction_repository = repository
        try:
            yield
        finally:
            await client.close()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "Simulates an e-commerce payment transaction and its antifraud evaluation.\n\n"
            "Current scope: **step 1 – create transaction**."
        ),
        lifespan=lifespan,
        openapi_tags=[
            {"name": "Transactions", "description": "Payment transaction lifecycle"},
            {"name": "Health", "description": "Service status"},
        ],
    )

    app.include_router(transactions_router)
    app.include_router(health_router)

    @app.exception_handler(TransactionNotFoundError)
    async def _not_found(_: Request, exc: TransactionNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})

    @app.exception_handler(DuplicateTransactionError)
    async def _duplicate(_: Request, exc: DuplicateTransactionError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})

    @app.get("/", include_in_schema=False)
    async def _root() -> RedirectResponse:
        return RedirectResponse(url="/docs")

    return app


app = create_app()
