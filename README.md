# payment-antifraud-simulator

Simulates the full lifecycle of an e-commerce payment transaction and evaluates it against an antifraud process using sample data.

## Transaction flow

1. **Create** – A customer creates a payment transaction on the e-commerce platform.
2. **Pre-validate** – The transaction data is validated before processing (required fields, formats, amounts).
3. **Antifraud evaluation** – The transaction is sent to the antifraud process for analysis.
4. **Scoring** – The antifraud process returns a risk score.
5. **Decision** – Based on the score, the payment process approves or rejects the transaction.
6. **Settlement** – Approved transactions are sent to the bank so the funds are deposited into the merchant's account.

```mermaid
flowchart LR
    A[E-commerce<br/>transaction] --> B[Pre-validation]
    B -->|invalid| R[Rejected]
    B -->|valid| C[Antifraud<br/>evaluation]
    C --> D[Risk score]
    D --> E{Decision}
    E -->|approve| F[Bank<br/>settlement]
    E -->|reject| R
```

## Architecture

Simple **hexagonal architecture** (ports & adapters). Dependencies always point inwards:
`adapters → application → domain`. The domain and the use cases do not know about FastAPI or MongoDB.

```mermaid
flowchart LR
    Client((HTTP client)) --> HTTP[adapters/http<br/>FastAPI + Pydantic]
    HTTP --> APP[application<br/>use cases + ports]
    APP --> DOM[domain<br/>entities + errors]
    APP -. TransactionRepository port .-> MONGO[adapters/persistence<br/>MongoDB]
    MONGO --> DB[(MongoDB)]
```

| Layer | Folder | Responsibility |
|---|---|---|
| Domain | `api/domain/` | Entities (`Transaction`, `Customer`, `Card`) and business errors. Pure Python. |
| Application | `api/application/` | Use cases (`TransactionService`) and ports (`TransactionRepository`). |
| Input adapter | `api/adapters/http/` | REST endpoints, request/response schemas and validation with Pydantic. |
| Output adapter | `api/adapters/persistence/` | `TransactionRepository` implementation with MongoDB (PyMongo async). |
| Composition root | `api/main.py` | Builds the FastAPI app and wires adapters to the use cases. |

## Project structure

```
payment-antifraud-simulator/
├── api/
│   ├── domain/                 # Entities and business errors
│   ├── application/            # Use cases and ports
│   ├── adapters/
│   │   ├── http/               # FastAPI routes + Pydantic schemas
│   │   └── persistence/        # MongoDB repository
│   ├── config.py               # Settings from env vars / .env
│   └── main.py                 # App factory and wiring
├── tests/
│   ├── unit/                   # API tests with an in-memory repository
│   └── integration/            # Repository tests against local MongoDB
├── requirements.txt
├── requirements-dev.txt
└── .env.example
```

## API

Interactive documentation (Swagger UI): <http://localhost:8000/docs> · OpenAPI spec: `/openapi.json`

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/v1/transactions` | Create a payment transaction (step 1). Returns `201`, or `409` if the order already exists for the merchant. |
| `GET` | `/api/v1/transactions/{transaction_id}` | Get a transaction by id. Returns `404` if it does not exist. |
| `GET` | `/health` | Service and database status. |

Example request:

```bash
curl -X POST http://localhost:8000/api/v1/transactions \
  -H "Content-Type: application/json" \
  -d '{
    "merchant_id": "merchant_001",
    "order_id": "order-2026-0001",
    "amount": "1499.90",
    "currency": "MXN",
    "description": "Wireless headphones",
    "customer": {
      "customer_id": "cust_123",
      "email": "jane.doe@example.com",
      "full_name": "Jane Doe",
      "ip_address": "201.141.10.25",
      "country": "MX"
    },
    "card": {
      "holder_name": "JANE DOE",
      "bin": "411111",
      "last_four": "1111",
      "brand": "VISA",
      "expiration_month": 12,
      "expiration_year": 2028
    }
  }'
```

Notes:

- Only non-sensitive card data is accepted (BIN and last four digits). Full card numbers and CVV are never stored; unknown fields are rejected with `422`.
- `amount` is returned as a string with two decimals (`"1499.90"`) to avoid floating point errors, and stored in MongoDB as `Decimal128`.
- A unique index on `(merchant_id, order_id)` prevents registering the same order twice.

## Branching

- `main` – stable code.
- `develop` – integration branch; feature branches are created from and merged into `develop`.

## Getting started

Requirements: Python 3.13+ and MongoDB running locally on `localhost:27017`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env            # optional: change MONGO_URI / MONGO_DB

uvicorn api.main:app --reload   # http://localhost:8000/docs
```

Run the tests (integration tests use the `payment_antifraud_test` database and drop it afterwards; they are skipped if MongoDB is not running):

```bash
pytest
```
