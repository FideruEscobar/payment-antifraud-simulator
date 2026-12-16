# CLAUDE.md – payment-antifraud-simulator

Rules for working on this project with Claude Code. See `README.md` for the business flow and setup.

## Stack

- Python 3.13, FastAPI, Pydantic v2, pydantic-settings
- MongoDB (local, `mongodb://localhost:27017`) via **PyMongo async API** (`AsyncMongoClient`). Do not use `motor` (deprecated).
- Tests: pytest + pytest-asyncio (`asyncio_mode = auto`), FastAPI `TestClient` (needs `httpx2`).
- Virtualenv in `.venv/`; dependencies pinned in `requirements.txt` / `requirements-dev.txt`.

## Architecture (simple hexagonal)

Dependencies point inwards only: `adapters → application → domain`.

- `api/domain/` – entities (dataclasses) and business errors. **Pure Python**: never import FastAPI, Pydantic, PyMongo or bson here.
- `api/application/` – use cases (services) and ports (ABC interfaces such as `TransactionRepository`). Depends only on the domain.
- `api/adapters/http/` – input adapter: FastAPI routes, Pydantic request/response schemas, dependencies. No business logic in routes.
- `api/adapters/persistence/` – output adapters: port implementations (MongoDB). Map entity ↔ document here.
- `api/main.py` – composition root: app factory (`create_app`), lifespan (Mongo client, indexes), exception handlers.

When adding a feature: domain first, then port/use case, then adapters, then wire it in `main.py`.

## API conventions

- All requests, responses, field names, error messages and Swagger texts in **English**, `snake_case` fields.
- Routes under `/api/v1/...`, grouped with tags; every endpoint has `summary`, `response_model` and documented error `responses` so Swagger (`/docs`) stays complete.
- Request schemas use `extra="forbid"` and validate **format** with Pydantic. Business rules (e.g. expired card, limits) belong to use cases / the pre-validation step, not to schemas.
- Domain errors are raised in the application layer and mapped to HTTP codes in `main.py` (404 not found, 409 duplicate, 422 validation).
- Money: `Decimal` with 2 decimals in the domain, `Decimal128` in MongoDB, serialized as a string in JSON. Never use `float` for amounts.
- Card data: only BIN, last four digits, brand, expiration and holder name. Never accept or store full card numbers (PAN) or CVV.
- Timestamps in UTC and timezone-aware (`AsyncMongoClient(..., tz_aware=True)`).

## Database

- App database: `payment_antifraud`. Test database: `payment_antifraud_test` (dropped by the tests).
- The local MongoDB also holds unrelated databases: **never read, modify or drop databases other than these two.**
- Indexes are created at startup in the repository's `ensure_indexes()`.

## Testing

- Run `.venv/bin/python -m pytest -q` before every commit; all tests must pass.
- `tests/unit/` – API and use cases with the in-memory repository from `tests/conftest.py` (no MongoDB).
- `tests/integration/` – adapters against local MongoDB; skipped automatically if it is not running.
- Every new endpoint or rule gets tests for the happy path and its error cases.

## Commands

```bash
source .venv/bin/activate
uvicorn api.main:app --reload        # http://localhost:8000/docs
pytest -q
```

## Git workflow

- `main` – stable. `develop` – integration. Work in `feature/<short-name>` branches created from `develop`, merged back into `develop`.
- Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.
- Commit author must be the personal identity (Luis Escobar); the repo lives under `~/Documentos/personal_workspace/` so the personal git config applies.
- Claude may commit when asked; the user pushes.

## Roadmap (README transaction flow)

1. Create transaction – **done** (`POST /api/v1/transactions`, status `CREATED`)
2. Pre-validation – next
3. Antifraud evaluation
4. Risk score
5. Approve / reject decision
6. Bank settlement
